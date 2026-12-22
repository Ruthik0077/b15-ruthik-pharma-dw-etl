# ============================================================
# SCRIPT NAME        : cleansing.py
#
# OBJECTIVE          : Clean and validate source attributes and monetary values.
#
# INPUT              : Source CSV records
#
# OUTPUT             : Normalized records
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
# 1. Read required CSV columns.
#
# 2. Normalize whitespace and case.
#
# 3. Apply defaults and validate email and timestamps.
#
# 4. Round monetary values to two decimals.
#
# END
# ============================================================


"""Deterministic normalization of synthetic CRM and catalog feeds."""
import re
from datetime import datetime
from decimal import Decimal, ROUND_HALF_UP
import pandas as pd

EMAIL = re.compile(r"^[^\s@]+@[^\s@.]+(?:\.[^\s@.]+)+$")
NULLS = {"", "null", "none", "nan"}
STAMP = "%Y-%m-%d %H:%M:%S"

# ============================================================
# STEP 1: TEXT
# ============================================================

def text(value):
    value = re.sub(r"\s+", " ", str(value or "")).strip()
    return "" if value.casefold() in NULLS else value

# ============================================================
# STEP 2: STAMP
# ============================================================

def stamp(value):
    return datetime.strptime(text(value), STAMP).strftime(STAMP)

# ============================================================
# STEP 3: READ CSV
# ============================================================

def read_csv(path, required):
    frame = pd.read_csv(path, dtype=str, keep_default_na=False)
    missing = set(required) - set(frame.columns)
    if missing:
        raise ValueError(f"{path.name}: missing columns {sorted(missing)}")
    return frame.to_dict("records")

# ============================================================
# STEP 4: HCP
# ============================================================

def hcp(row):
    ident = text(row["hcp_id"]).upper()
    if not ident or ident == "UNKNOWN":
        raise ValueError("Missing or reserved HCP identifier")
    email = text(row["email"]).lower()
    return dict(hcp_id=ident, npi=text(row["npi"]).upper() or "UNKNOWN",
        full_name=text(row["full_name"]).rstrip(".,;:").title() or "Unknown",
        specialty=text(row["specialty"]).upper() or "GENERAL PRACTICE",
        clinic_city=text(row["clinic_city"]).title() or "Unknown",
        territory_code=text(row["territory_code"]).upper() or "UNASSIGNED",
        tier=text(row["tier"]).title() or "Standard",
        email=email if EMAIL.fullmatch(email) and len(email)<=100 else "not_provided@unknown.com",
        created_date=stamp(row["created_date"]), modified_date=stamp(row["modified_date"]))

# ============================================================
# STEP 5: MONEY
# ============================================================

def money(value):
    return Decimal(str(value)).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
