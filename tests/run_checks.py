# ============================================================
# SCRIPT NAME        : run_checks.py
#
# OBJECTIVE          : Execute D-1 through D-5 and F-1 through F-2 SQL checks.
#
# INPUT              : MySQL tables and source CSVs
#
# OUTPUT             : evidence/validation.json and logs/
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
# 1. Connect to MySQL.
#
# 2. Calculate independent source financial totals.
#
# 3. Execute each SQL query and compare with expectations.
#
# 4. Write actual results, timestamps and statuses.
#
# 5. Display the validation result and log path.
#
# END
# ============================================================


"""Execute the seven SQL checks and record actual results and evaluation."""
import argparse
import csv
import json
import logging
import sys
from datetime import datetime, timezone
from decimal import Decimal, ROUND_HALF_UP
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"src"))
from db_connector import connect
from logging_setup import configure_logging

# ============================================================
# STEP 1: ROUNDED
# ============================================================

def rounded(n):
    return n.quantize(Decimal(".01"),rounding=ROUND_HALF_UP)

# ============================================================
# STEP 2: SOURCE BANDS
# ============================================================

def source_bands(data):
    with (data/"src_product_master.csv").open(encoding="utf8") as f:
        products={r["product_id"].strip().upper():r for r in csv.DictReader(f)}
    result={}
    with (data/"src_rx_sales.csv").open(encoding="utf8") as f:
        for r in csv.DictReader(f):
            p=products[r["product_id"].strip().upper()]
            qty,nrx=int(r["trx_qty"]),int(r["nrx_qty"])
            gross=rounded(Decimal(qty)*Decimal(p["unit_price"]))
            discount=rounded(gross*Decimal(p["rebate_pct"] or "0")/100)
            net=gross-discount
            band="<1K" if net<1000 else "1K-3K" if net<=3000 else ">3K"
            acc=result.setdefault(band,[0,0,0,Decimal(0),Decimal(0),Decimal(0)])
            for i,v in enumerate((1,qty,nrx,gross,discount,net)): acc[i]+=v
    return {k:tuple(v) for k,v in result.items()}

# ============================================================
# STEP 3: RUN
# ============================================================

def run(db_path,data,output):
    db=connect(db_path)
    results=[]
    expected_d2={("EAST-T1",1):1,("NORTH-T1",1):1,
      ("SOUTH-T1",1):1,("SOUTH-T2",1):2,("SOUTH-T3",1):1,("UNASSIGNED",1):1,
      ("WEST-T1",1):1,("WEST-T2",1):2,("SOUTH-T1",0):1,("WEST-T1",0):1}
    expected_d4=[
      ("HCP-001","Dr. Anil Sharma","CARDIOLOGY","Chennai","SOUTH-T3","Platinum","anil.sharma@hospital.com"),
      ("HCP-002","Dr. Priya Nair","ONCOLOGY","Bengaluru","SOUTH-T2","Standard","not_provided@unknown.com"),
      ("HCP-004","Dr. Kavita Iyer","PULMONOLOGY","Hyderabad","UNASSIGNED","Bronze","kavita.iyer@clinic.in")]
    expected_f1=source_bands(data)
    descriptions={
      "D1":"9 baseline rows; 13 final HCP rows: 10 active, 2 expired, 1 unknown; 5 products",
      "D2":"Exact territory/status distribution for the supplied source files",
      "D3":"No duplicate active provider IDs",
      "D4":"Three expected cleansed current provider records",
      "D5":"No mandatory-field or format violations",
      "F1":"Band totals match independent CSV-derived calculations",
      "F2":"No orphan FKs or invalid date matches; specified Rx mappings correct"}
    try:
        for name in descriptions:
            group="dim" if name.startswith("D") else "fact"
            bundle=(ROOT/"tests"/("validation_"+group+"_checks.sql")).read_text(encoding="utf8")
            sql=bundle.split("-- BEGIN "+name+"\n",1)[1].split("-- END "+name,1)[0].strip()
            cur=db.execute(sql)
            columns=[c[0] for c in cur.description]
            rows=[tuple(r) for r in cur.fetchall()]
            if name=="D1": passed=rows==[(13,10,2,1,5,9)]
            elif name=="D2": passed={(r[0],r[1]):r[2] for r in rows}==expected_d2
            elif name=="D4": passed=rows==expected_d4
            elif name=="F1":
                actual={r[0]:tuple(Decimal(str(v)) for v in r[1:]) for r in rows}
                passed=actual==expected_f1
            else: passed=not rows
            results.append(dict(test=name,objective=descriptions[name],status="PASS" if passed else "FAIL",
              timestamp_utc=datetime.now(timezone.utc).isoformat(),sql=sql,columns=columns,
              actual=rows,expected=(str(expected_f1) if name=="F1" else
              str(expected_d2) if name=="D2" else str(expected_d4) if name=="D4" else
              "(13, 10, 2, 1, 5, 9)" if name=="D1" else "0 violation rows")))
            logging.info("%s %s: %s",name,results[-1]["status"],descriptions[name])
    finally:
        db.close()
    output.parent.mkdir(parents=True,exist_ok=True)
    output.write_text(json.dumps(results,indent=2,default=str),encoding="utf8")
    return all(r["status"]=="PASS" for r in results)

if __name__=="__main__":
    log_file=configure_logging("run_checks")
    p=argparse.ArgumentParser()
    p.add_argument("--db",default=None,help="MySQL database name")
    p.add_argument("--data",type=Path,default=ROOT/"data")
    p.add_argument("--output",type=Path,default=ROOT/"evidence"/"validation.json")
    args=p.parse_args()
    ok=run(args.db,args.data,args.output)
    print("Validation PASS" if ok else "Validation FAIL")
    print("Log file:",log_file)
    sys.exit(0 if ok else 1)
