# ============================================================
# SCRIPT NAME        : etl_dim_product.py
#
# OBJECTIVE          : Load the current product catalog as a Type 1 dimension.
#
# INPUT              : src_product_master.csv
#
# OUTPUT             : Dim_Product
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
# 1. Read product records.
#
# 2. Validate IDs, prices, rebates and dates.
#
# 3. Upsert the catalog in a transaction.
#
# END
# ============================================================


"""Load the current product catalog using SCD Type 1."""
from datetime import date
from decimal import Decimal
import logging
from cleansing import read_csv, text, money
from db_connector import transaction

FIELDS = ("product_id","brand_name","therapeutic_area","unit_price","rebate_pct","launch_date")
LOG = logging.getLogger(__name__)

# ============================================================
# STEP 1: LOAD
# ============================================================

def load(db, path):
    records = read_csv(path, FIELDS)
    seen = set()
    with transaction(db):
        for r in records:
            key = text(r["product_id"]).upper()
            if not key or key in seen:
                raise ValueError(f"Missing or duplicate product ID: {key}")
            seen.add(key)
            price = money(r["unit_price"])
            rebate = money(text(r["rebate_pct"]) or "0")
            if not text(r["rebate_pct"]):
                LOG.info("    %s: rebate_pct missing, set to 0.00", key)
            if price<=0 or not Decimal(0)<=rebate<=Decimal(100):
                raise ValueError(f"Invalid price or rebate for {key}")
            launch = date.fromisoformat(text(r["launch_date"]))
            brand, area = text(r["brand_name"]).title(), text(r["therapeutic_area"]).upper()
            if not brand or not area:
                raise ValueError(f"Missing product attributes for {key}")
            db.execute("""INSERT INTO Dim_Product
              (product_id,brand_name,therapeutic_area,unit_price,rebate_pct,launch_date,launch_year)
              VALUES (?,?,?,?,?,?,?) ON DUPLICATE KEY UPDATE
              brand_name=VALUES(brand_name), therapeutic_area=VALUES(therapeutic_area),
              unit_price=VALUES(unit_price), rebate_pct=VALUES(rebate_pct),
              launch_date=VALUES(launch_date), launch_year=VALUES(launch_year)""",
              (key,brand,area,str(price),str(rebate),launch.isoformat(),launch.year))
    LOG.info("    COMMIT: %s products processed in Dim_Product", len(records))
    return len(records)
