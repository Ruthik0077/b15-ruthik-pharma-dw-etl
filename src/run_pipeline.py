# ============================================================
# SCRIPT NAME        : run_pipeline.py
#
# OBJECTIVE          : Run the complete Commercial Pharma ETL case study.
#
# INPUT              : config.ini and four CSV files in data/
#
# OUTPUT             : MySQL tables and evidence extracts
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
# 1. Create timestamped logging.
#
# 2. Initialize MySQL tables and seed records.
#
# 3. Load Day 1 HCPs and capture the starting watermark.
#
# 4. Apply Day 2 changes and capture HCP history.
#
# 5. Load products and Rx facts.
#
# 6. Write mapping, cleansing and run evidence.
#
# 7. Display the final status and log path.
#
# END
# ============================================================


"""Run the reproducible case study and export database-derived audit snapshots."""
import argparse
import csv
import json
import logging
from datetime import datetime, timezone
from pathlib import Path
from db_connector import ROOT, connect, initialize
from logging_setup import configure_logging
from cleansing import read_csv, text
import etl_dim_hcp
import etl_dim_product
import etl_fact_sales

LOG = logging.getLogger(__name__)


def validate_files(data):
    specs = [("src_hcp_master_day1.csv", etl_dim_hcp.FIELDS),
             ("src_hcp_master_day2.csv", etl_dim_hcp.FIELDS),
             ("src_product_master.csv", etl_dim_product.FIELDS),
             ("src_rx_sales.csv", etl_fact_sales.FIELDS)]
    counts = {}
    for name, required in specs:
        path = data / name
        LOG.info("    %s", name)
        if not path.is_file():
            raise FileNotFoundError(path)
        LOG.info("        File exists: OK")
        size = path.stat().st_size
        if not size:
            raise ValueError(f"Empty file: {name}")
        LOG.info("        File size: %s bytes: OK", size)
        with path.open(encoding="utf-8-sig", newline="") as f:
            reader = csv.DictReader(f)
            if not set(required).issubset(reader.fieldnames or []):
                raise ValueError(f"Missing columns in {name}")
            LOG.info("        Header has all %s required columns: OK", len(required))
            count = sum(1 for _ in reader)
        if not count:
            raise ValueError(f"No data rows in {name}")
        LOG.info("        File contains data rows: OK (%s rows)", count)
        counts[name] = count
    return counts


def step_start(number, title):
    LOG.info("step_%s: %s started", number, title)


def step_done(number):
    LOG.info("step_%s completed successfully", number)

# ============================================================
# STEP 1: SNAPSHOT
# ============================================================

def snapshot(db, folder, name, sql):
    folder.mkdir(parents=True, exist_ok=True)
    cur = db.execute(sql)
    with (folder / (name+".csv")).open("w",newline="",encoding="utf8") as f:
        writer = csv.writer(f)
        writer.writerow([c[0] for c in cur.description])
        writer.writerows(cur.fetchall())

# ============================================================
# STEP 2: CLEANSING SPOT CHECK
# ============================================================

def cleansing_spot_check(db, data, evidence):
    source = read_csv(data/"src_hcp_master_day1.csv", ("hcp_id","modified_date"))
    selected = {}
    for row in source:
        key = text(row["hcp_id"]).upper()
        if key not in selected or row["modified_date"] >= selected[key]["modified_date"]:
            selected[key] = row
    with (evidence/"cleansing_spot_check.csv").open("w",newline="",encoding="utf8") as f:
        writer = csv.writer(f)
        writer.writerow(["hcp_id","field","day1_source","current_target","note"])
        for key in ("HCP-001","HCP-002","HCP-004"):
            target = db.execute("SELECT * FROM Dim_HCP WHERE hcp_id=? AND is_current=1",(key,)).fetchone()
            for field in ("full_name","specialty","clinic_city","territory_code","tier","email"):
                note = "Day 2 realignment and cleansing" if key=="HCP-001" and field in ("territory_code","tier") else "Cleansed current value"
                writer.writerow([key,field,selected[key][field],target[field],note])

# ============================================================
# STEP 3: RUN
# ============================================================

def run(db_path, data, evidence):
    # ========================================================
    # STEP 1: CONNECT AND INITIALIZE THE SCHEMA
    # ========================================================
    step_start(1, "Read configuration and connect")
    db = connect(db_path,create=True)
    step_done(1)
    try:
        step_start(2, "Create and seed the database")
        initialize(db)
        LOG.info("    01_create_tables.sql and 02_seed_control_and_defaults.sql executed")
        step_done(2)
        step_start(3, "File-level validation")
        file_counts = validate_files(data)
        step_done(3)
        # ========================================================
        # STEP 2: LOAD DAY 1 AND CAPTURE THE WATERMARK
        # ========================================================
        step_start(4, "Day 1 baseline load of Dim_HCP")
        baseline = etl_dim_hcp.load(db, data/"src_hcp_master_day1.csv", baseline=True)
        step_done(4)
        watermark=db.execute("SELECT max_modified_date FROM control_table WHERE table_id='Dim_HCP'").fetchone()[0]
        first_event_run=watermark < "2026-12-06 00:00:00"
        if first_event_run:
            snapshot(db,evidence,"control_before_day2","SELECT * FROM control_table ORDER BY table_id")
        # ========================================================
        # STEP 3: APPLY THE DAY 2 REALIGNMENT
        # ========================================================
        step_start(5, "Day 2 incremental load of Dim_HCP")
        delta = etl_dim_hcp.load(db,data/"src_hcp_master_day2.csv",effective_at="2026-12-06 00:00:00")
        step_done(5)
        if first_event_run:
            snapshot(db,evidence,"control_after_day2","SELECT * FROM control_table ORDER BY table_id")
        snapshot(db,evidence,"hcp_history","""SELECT * FROM Dim_HCP
          WHERE hcp_id IN ('HCP-001','HCP-003') ORDER BY hcp_id,eff_start_date""")
        cleansing_spot_check(db,data,evidence)
        # ========================================================
        # STEP 4: LOAD PRODUCTS AND PRESCRIPTION FACTS
        # ========================================================
        step_start(6, "Dim_Product load (SCD Type 1)")
        products = etl_dim_product.load(db,data/"src_product_master.csv")
        step_done(6)
        step_start(7, "Fact_Rx_Sales load")
        facts = etl_fact_sales.load(db,data/"src_rx_sales.csv",evidence/"source_reconciliation.csv")
        step_done(7)
        step_start(8, "Verification")
        snapshot(db,evidence,"fact_mapping","""SELECT f.*,h.hcp_id,h.territory_code,h.tier,
          h.eff_start_date,h.eff_end_date,p.product_id,p.unit_price,p.rebate_pct
          FROM Fact_Rx_Sales f JOIN Dim_HCP h ON f.hcp_sk=h.hcp_sk
          JOIN Dim_Product p ON f.product_sk=p.product_sk
          WHERE f.rx_id IN ('RX-1001','RX-1009','RX-1011') ORDER BY f.rx_id""")
        summary = dict(executed_at_utc=datetime.now(timezone.utc).isoformat(),
                       baseline=baseline,day2=delta,products=products,facts=facts)
        summary_file="run_summary.json" if first_event_run else "rerun_summary.json"
        (evidence/summary_file).write_text(json.dumps(summary,indent=2),encoding="utf8")
        hcp_counts = db.execute("SELECT COUNT(*), SUM(is_current=1 AND hcp_sk<>-1), SUM(is_current=0) FROM Dim_HCP").fetchone()
        unknown = db.execute("SELECT COUNT(*) FROM Fact_Rx_Sales WHERE hcp_sk=-1").fetchone()[0]
        LOG.info("    Dim_HCP: %s rows, %s active, %s expired, 1 default member", *hcp_counts)
        LOG.info("    Dim_Product rows: %s", db.execute("SELECT COUNT(*) FROM Dim_Product").fetchone()[0])
        LOG.info("    Fact_Rx_Sales rows: %s", db.execute("SELECT COUNT(*) FROM Fact_Rx_Sales").fetchone()[0])
        LOG.info("    Sales with unknown provider: %s", unknown)
        step_done(8)
        LOG.info("==================================================")
        LOG.info("ETL PIPELINE EXECUTION SUMMARY")
        LOG.info("    Source files validated: %s", len(file_counts))
        LOG.info("    Source rows found: %s", sum(file_counts.values()))
        LOG.info("    HCP new providers: %s", baseline['inserted'] + delta['inserted'])
        LOG.info("    HCP versions expired / added: %s / %s", delta['versioned'], delta['versioned'])
        LOG.info("    Products processed: %s", products)
        LOG.info("    Sales processed: %s", facts)
        LOG.info("    Status: SUCCESS")
        LOG.info("Pipeline complete %s",summary)
    finally:
        db.close()
        LOG.info("    MySQL connection closed")

if __name__ == "__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("--db",default=None,help="MySQL database name")
    parser.add_argument("--data",type=Path,default=ROOT/"data")
    parser.add_argument("--evidence",type=Path,default=ROOT/"evidence")
    args=parser.parse_args()
    log_file=configure_logging("run_pipeline")
    LOG.info("run_pipeline.py started at %s", datetime.now().strftime("%d/%m/%Y %H:%M:%S"))
    print("="*70)
    print("                 COMMERCIAL PHARMA ETL")
    print("="*70)
    try:
        run(args.db,args.data,args.evidence)
        print("Pipeline completed successfully.")
    except Exception:
        logging.exception("Pipeline failed")
        raise
    finally:
        LOG.info("run_pipeline.py finished at %s", datetime.now().strftime("%d/%m/%Y %H:%M:%S"))
        LOG.info("Log file: %s", log_file)
        print("Log file:",log_file)
