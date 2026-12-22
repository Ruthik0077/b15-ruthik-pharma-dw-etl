# ============================================================
# SCRIPT NAME        : etl_dim_hcp.py
#
# OBJECTIVE          : Load HCP baseline and incremental SCD Type 2 versions.
#
# INPUT              : src_hcp_master_day1.csv and src_hcp_master_day2.csv
#
# OUTPUT             : Dim_HCP and control_table
#
# LOG OUTPUT         : logs/<script>_YYYYMMDD_HHMMSS_microseconds.log
# CREATED BY         : Ruthik
# CREATED DATE       : 2026-12-21
# MODIFIED BY        : Ruthik
# ============================================================

# ============================================================
# PSEUDOCODE
# ============================================================
#
# START
#
# 1. Stage raw HCP records and cleanse attributes.
#
# 2. Deduplicate by latest modification timestamp.
#
# 3. Load the baseline or filter the incremental feed by watermark.
#
# 4. Expire changed versions and insert new versions.
#
# 5. Advance the watermark in the same transaction.
#
# END
# ============================================================


"""Watermark-driven HCP ingestion with inclusive, second-resolution SCD2 windows."""
from datetime import datetime, timedelta
import logging
from cleansing import hcp, read_csv, STAMP
from db_connector import transaction

LOG = logging.getLogger(__name__)
OPEN_END = "9999-12-31 23:59:59"
FIELDS = ("hcp_id","npi","full_name","specialty","clinic_city","territory_code",
          "tier","email","created_date","modified_date")
TRACKED = ("territory_code","tier","specialty","clinic_city")

# ============================================================
# STEP 1: STAGE
# ============================================================

def stage(db, path):
    raw = read_csv(path, FIELDS)
    db.execute("DROP TEMPORARY TABLE IF EXISTS hcp_raw")
    db.execute("CREATE TEMPORARY TABLE hcp_raw (" + ",".join(f"{c} TEXT" for c in FIELDS) + ", seq INTEGER)")
    db.executemany("INSERT INTO hcp_raw VALUES (" + ",".join("?" for _ in range(11)) + ")",
                   [tuple(r[c] for c in FIELDS)+(i,) for i,r in enumerate(raw)])
    rows = [hcp(r) for r in db.execute("SELECT * FROM hcp_raw ORDER BY seq")]
    db.execute("DROP TEMPORARY TABLE IF EXISTS hcp_stage")
    db.execute("CREATE TEMPORARY TABLE hcp_stage (" + ",".join(f"{c} TEXT" for c in FIELDS) + ", seq INTEGER)")
    db.executemany("INSERT INTO hcp_stage VALUES (" + ",".join("?" for _ in range(11)) + ")",
                   [tuple(r[c] for c in FIELDS)+(i,) for i,r in enumerate(rows)])
    # Last input row breaks exact timestamp ties deterministically.
    selected = [dict(r) for r in db.execute("""
      SELECT * FROM (
        SELECT *, ROW_NUMBER() OVER (PARTITION BY hcp_id ORDER BY modified_date DESC, seq DESC) AS rn
        FROM hcp_stage
      ) AS ranked WHERE rn=1 ORDER BY hcp_id
    """)]
    LOG.info("    %s raw rows staged, %s cleansed, 0 rejected", len(raw), len(rows))
    chosen = {r['seq'] for r in selected}
    for i, row in enumerate(rows):
        if i not in chosen:
            LOG.warning("    %s: SKIPPED duplicate (row %s, modified %s)", row['hcp_id'], i+1, row['modified_date'])
    return selected

# ============================================================
# STEP 2: INSERT VERSION
# ============================================================

def insert_version(db, row, start):
    cols = FIELDS + ("eff_start_date","eff_end_date","is_current")
    db.execute("INSERT INTO Dim_HCP (" + ",".join(cols) + ") VALUES (" + ",".join("?" for _ in cols) + ")",
               tuple(row[c] for c in FIELDS)+(start,OPEN_END,1))

# ============================================================
# STEP 3: LOAD
# ============================================================

def load(db, path, baseline=False, effective_at=None):
    if not baseline and not effective_at:
        raise ValueError("An explicit realignment effective timestamp is required")
    if effective_at:
        datetime.strptime(effective_at, STAMP)
    with transaction(db):
        watermark = db.execute("SELECT * FROM control_table WHERE table_id='Dim_HCP'").fetchone()
        LOG.info("    Watermark before: created %s, modified %s", watermark['max_created_date'], watermark['max_modified_date'])
        if baseline and watermark["max_created_date"] != "1900-01-01 00:00:00":
            LOG.info("Baseline already loaded; skipped")
            return {"inserted":0,"versioned":0,"updated":0,"skipped":0}
        rows = stage(db, path)
        counts = dict(inserted=0,versioned=0,updated=0,skipped=0)
        if baseline and rows:
            cols = FIELDS + ("eff_start_date","eff_end_date","is_current")
            db.executemany("INSERT INTO Dim_HCP (" + ",".join(cols) + ") VALUES (" +
                           ",".join("?" for _ in cols) + ")",
                           [tuple(r[c] for c in FIELDS)+(r["created_date"],OPEN_END,1)
                            for r in rows])
            counts["inserted"] = len(rows)
            for row in rows:
                LOG.info("    %s: NEW -> valid from %s", row['hcp_id'], row['created_date'])
        for row in ([] if baseline else rows):
            if not baseline and not (row["created_date"] > watermark["max_created_date"] or
                                     row["modified_date"] > watermark["max_modified_date"]):
                counts["skipped"] += 1
                LOG.info("    %s: SKIPPED -> at or below watermark", row['hcp_id'])
                continue
            current = db.execute("SELECT * FROM Dim_HCP WHERE hcp_id=? AND is_current=1",
                                 (row["hcp_id"],)).fetchone()
            if current is None:
                insert_version(db, row, row["created_date"] if baseline else effective_at)
                counts["inserted"] += 1
                LOG.info("    %s: NEW -> valid from %s", row['hcp_id'], effective_at)
            elif any(current[c] != row[c] for c in TRACKED):
                if baseline or effective_at <= current["eff_start_date"]:
                    raise ValueError("Invalid SCD2 effective boundary")
                end = (datetime.strptime(effective_at, STAMP)-timedelta(seconds=1)).strftime(STAMP)
                db.execute("UPDATE Dim_HCP SET eff_end_date=?,is_current=0 WHERE hcp_sk=?",
                           (end,current["hcp_sk"]))
                insert_version(db,row,effective_at)
                counts["versioned"] += 1
                changes = ", ".join(f"{c} {current[c]} -> {row[c]}" for c in TRACKED if current[c] != row[c])
                LOG.info("    %s: CHANGED -> %s", row['hcp_id'], changes)
            else:
                db.execute("UPDATE Dim_HCP SET npi=?,full_name=?,email=?,modified_date=? WHERE hcp_sk=?",
                           (row["npi"],row["full_name"],row["email"],row["modified_date"],current["hcp_sk"]))
                counts["updated"] += 1
        if rows:
            cd = max(watermark["max_created_date"], max(r["created_date"] for r in rows))
            md = max(watermark["max_modified_date"], max(r["modified_date"] for r in rows))
            db.execute("UPDATE control_table SET max_created_date=?,max_modified_date=? WHERE table_id='Dim_HCP'", (cd,md))
            LOG.info("    Watermark after: created %s, modified %s", cd, md)
    LOG.info("    COMMIT: %s inserted, %s versioned, %s updated, %s skipped in Dim_HCP", counts['inserted'], counts['versioned'], counts['updated'], counts['skipped'])
    LOG.info("HCP load %s: %s", path.name, counts)
    return counts
