# ============================================================
# SCRIPT NAME        : etl_fact_sales.py
#
# OBJECTIVE          : Load prescription transactions and calculate attributed revenue.
#
# INPUT              : src_rx_sales.csv, Dim_HCP and Dim_Product
#
# OUTPUT             : Fact_Rx_Sales and source reconciliation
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
# 1. Validate and stage Rx records.
#
# 2. Join to the date-effective HCP and product dimensions.
#
# 3. Calculate gross, discount, net and NRx percentage.
#
# 4. Upsert facts and write source reconciliation.
#
# END
# ============================================================


"""Load prescription transactions with date-effective dimension lookups."""
import csv
import logging
from datetime import date
from decimal import Decimal
from cleansing import read_csv, text, money, stamp
from db_connector import transaction

LOG = logging.getLogger(__name__)
FIELDS = ("rx_id","rx_date","hcp_id","product_id","trx_qty","nrx_qty",
          "unit_price","discount_amt","created_date")

# ============================================================
# STEP 1: LOAD
# ============================================================

def load(db, path, reconciliation_path=None):
    records = read_csv(path, FIELDS)
    staged = []
    seen = set()
    # Validate source records before staging.
    for r in records:
        rx = text(r["rx_id"]).upper()
        if not rx or rx in seen:
            raise ValueError(f"Missing or duplicate Rx ID: {rx}")
        seen.add(rx)
        day = date.fromisoformat(text(r["rx_date"])).isoformat()
        trx, nrx = int(r["trx_qty"]), int(r["nrx_qty"])
        if trx <= 0 or nrx <= 0 or nrx > trx:
            raise ValueError(f"Invalid prescription quantities for {rx}")
        staged.append((rx,day,text(r["hcp_id"]).upper(),text(r["product_id"]).upper(),
                       trx,nrx,str(money(r["unit_price"])),str(money(r["discount_amt"])),
                       stamp(r["created_date"])))
    LOG.info("    %s sale(s) staged", len(staged))
    reconciliation = []
    with transaction(db):
        db.execute("DROP TEMPORARY TABLE IF EXISTS rx_stage")
        db.execute("""CREATE TEMPORARY TABLE rx_stage (
          rx_id VARCHAR(20) PRIMARY KEY, rx_date DATE, hcp_id VARCHAR(20),
          product_id VARCHAR(20), trx_qty INT, nrx_qty INT, source_unit_price DECIMAL(10,2),
          source_discount_amt DECIMAL(12,2), source_created_date DATETIME)""")
        db.executemany("INSERT INTO rx_stage VALUES (?,?,?,?,?,?,?,?,?)", staged)
        # The feed has date precision. Compare calendar dates so the first
        # day of a version is included even when created later that day.
        rows = db.execute("""SELECT s.*, COALESCE(h.hcp_sk,-1) AS hcp_sk,
          p.product_sk,p.unit_price,p.rebate_pct
          FROM rx_stage s
          LEFT JOIN Dim_HCP h ON h.hcp_id=s.hcp_id
            AND s.rx_date BETWEEN DATE(h.eff_start_date) AND DATE(h.eff_end_date)
          LEFT JOIN Dim_Product p ON p.product_id=s.product_id
          ORDER BY s.rx_id""").fetchall()
        matched = set()
        for r in rows:
            rx = r["rx_id"]
            if rx in matched:
                raise ValueError(f"Overlapping HCP versions on Rx date for {rx}")
            matched.add(rx)
            if r["product_sk"] is None:
                raise ValueError(f"Unknown product for {rx}")
            if r["hcp_sk"] == -1:
                LOG.warning("    %s: provider %s has no valid HCP version, hcp_sk = -1", rx, r['hcp_id'])
            gross = money(Decimal(r["trx_qty"]) * r["unit_price"])
            discount = money(gross * r["rebate_pct"] / 100)
            net = money(gross - discount)
            pct = money(Decimal(r["nrx_qty"]) * 100 / r["trx_qty"])
            db.execute("""INSERT INTO Fact_Rx_Sales VALUES (?,?,?,?,?,?,?,?,?,?)
              ON DUPLICATE KEY UPDATE rx_date=VALUES(rx_date),hcp_sk=VALUES(hcp_sk),
              product_sk=VALUES(product_sk),trx_qty=VALUES(trx_qty),nrx_qty=VALUES(nrx_qty),
              gross_sales_amt=VALUES(gross_sales_amt),discount_amt=VALUES(discount_amt),
              net_sales_amt=VALUES(net_sales_amt),nrx_pct=VALUES(nrx_pct)""",
              (rx,r["rx_date"],r["hcp_sk"],r["product_sk"],r["trx_qty"],r["nrx_qty"],
               str(gross),str(discount),str(net),str(pct)))
            reconciliation.append((rx,r["source_unit_price"],r["unit_price"],
              r["source_discount_amt"],discount,
              "MATCH" if r["source_unit_price"]==r["unit_price"] and
              r["source_discount_amt"]==discount else "CATALOG_RULE_APPLIED",
              r["source_created_date"]))
    if reconciliation_path:
        reconciliation_path.parent.mkdir(parents=True,exist_ok=True)
        with reconciliation_path.open("w",newline="",encoding="utf8") as f:
            writer=csv.writer(f)
            writer.writerow(["rx_id","source_unit_price","catalog_unit_price",
                             "source_discount_amt","calculated_discount_amt",
                             "status","source_created_date"])
            writer.writerows(reconciliation)
    LOG.info("    COMMIT: %s Rx transactions; %s source amount discrepancies",
             len(staged),sum(r[5]!="MATCH" for r in reconciliation))
    return len(staged)
