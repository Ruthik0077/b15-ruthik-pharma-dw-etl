# ============================================================
# SCRIPT NAME        : model_spec.py
#
# OBJECTIVE          : Define the column mappings and model metadata used in the documents.
#
# INPUT              : MySQL schema and case-study rules
#
# OUTPUT             : Model metadata for PDF generation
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
# 1. Define table grains and columns.
#
# 2. Record key types, source attributes and transformations.
#
# END
# ============================================================


"""Shared column-level mapping and model metadata for documentation."""
# Columns: name, type, key/constraint, source, transformation
MODELS = {
 "Dim_HCP": ("One row per HCP version", [
 ("hcp_sk","INTEGER","PK, SK","System","Auto-increment; reserve -1 for UNKNOWN."),
 ("hcp_id","VARCHAR(20)","NK","hcp_id","Trim and uppercase. Deduplicate by latest modified_date, then last input position."),
 ("npi","VARCHAR(15)","","npi","Trim and uppercase; default UNKNOWN."),
 ("full_name","VARCHAR(100)","","full_name","Collapse whitespace, remove trailing punctuation and title-case. Default Unknown."),
 ("specialty","VARCHAR(50)","","specialty","Collapse whitespace, uppercase; default GENERAL PRACTICE."),
 ("clinic_city","VARCHAR(50)","","clinic_city","Collapse whitespace and title-case; default Unknown."),
 ("territory_code","VARCHAR(20)","","territory_code","Trim and uppercase; default UNASSIGNED."),
 ("tier","VARCHAR(20)","","tier","Trim and title-case; default Standard."),
 ("email","VARCHAR(100)","","email","Trim and lowercase. Validate ^[^\\s@]+@[^\\s@.]+(?:\\.[^\\s@.]+)+$; invalid or over 100 characters defaults to not_provided@unknown.com."),
 ("eff_start_date","DATETIME","","Derived","Baseline uses created_date. Day 2 new and changed versions start at 2026-12-06 00:00:00."),
 ("eff_end_date","DATETIME","","Derived","Active = 9999-12-31 23:59:59. Close prior version one second before the new start."),
 ("is_current","BOOLEAN","","Derived","1 on insertion; 0 when superseded."),
 ("created_date","DATETIME","","created_date","Parse YYYY-MM-DD HH:MM:SS from source."),
 ("modified_date","DATETIME","","modified_date","Parse source timestamp. Retain on historical version; update current on Type 1 changes.")]),
 "Dim_Product": ("One row per product", [
 ("product_sk","INTEGER","PK, SK","System","Auto-increment surrogate key."),
 ("product_id","VARCHAR(20)","NK, UNIQUE","product_id","Trim and uppercase; reject missing or duplicate IDs."),
 ("brand_name","VARCHAR(100)","","brand_name","Collapse whitespace and title-case."),
 ("therapeutic_area","VARCHAR(50)","","therapeutic_area","Collapse whitespace and uppercase."),
 ("unit_price","DECIMAL(10,2)","","unit_price","Round to two decimals; require a positive value."),
 ("rebate_pct","DECIMAL(5,2)","","rebate_pct","Default blank or NULL to 0.00; require 0 to 100."),
 ("launch_date","DATE","","launch_date","Parse ISO calendar date."),
 ("launch_year","INTEGER","","launch_date","Extract four-digit year from launch_date.")]),
 "Fact_Rx_Sales": ("One row per prescription transaction", [
 ("rx_id","VARCHAR(20)","PK, NK","rx_id","Trim and uppercase; reject duplicates."),
 ("rx_date","DATE","","rx_date","Parse ISO date."),
 ("hcp_sk","INTEGER","FK","hcp_id, rx_date","Match HCP ID and inclusive calendar dates of the validity window. Unmatched = -1. Reject overlapping date matches."),
 ("product_sk","INTEGER","FK","product_id","Lookup normalized product ID; reject unknown product."),
 ("trx_qty","INTEGER","","trx_qty","Parse positive integer."),
 ("nrx_qty","INTEGER","","nrx_qty","Parse positive integer no greater than trx_qty."),
 ("gross_sales_amt","DECIMAL(12,2)","","trx_qty, unit_price","Round trx_qty × unit_price to 2 decimals."),
 ("discount_amt","DECIMAL(12,2)","","gross_sales_amt, rebate_pct","Round gross_sales_amt × rebate_pct / 100 to 2 decimals."),
 ("net_sales_amt","DECIMAL(12,2)","","Derived","gross_sales_amt minus discount_amt."),
 ("nrx_pct","DECIMAL(5,2)","","nrx_qty, trx_qty","Round 100 × nrx_qty / trx_qty to 2 decimals. Reject zero trx_qty.")]),
 "control_table": ("One row per target table", [
 ("table_id","VARCHAR(50)","PK","System","Seed Dim_HCP."),
 ("max_created_date","DATETIME","","created_date","Seed 1900-01-01 00:00:00. Advance to maximum processed source creation timestamp."),
 ("max_modified_date","DATETIME","","modified_date","Seed 1900-01-01 00:00:00. Advance to maximum processed source modification timestamp.")])
}
