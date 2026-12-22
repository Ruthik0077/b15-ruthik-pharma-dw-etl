# ============================================================
# SCRIPT NAME        : test_pipeline.py
#
# OBJECTIVE          : Test cleansing, SCD2 repeat loads and transaction rollback.
#
# INPUT              : Source CSVs and temporary MySQL databases
#
# OUTPUT             : Unit test results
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
# 1. Create an isolated test database.
#
# 2. Test defaults and repeat-load behavior.
#
# 3. Test rollback on invalid product data.
#
# 4. Remove the temporary test database.
#
# END
# ============================================================


"""Integration tests using a uniquely named temporary MySQL database."""
import sys
import unittest
import uuid
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"src"))
from db_connector import connect, initialize
from cleansing import hcp
import etl_dim_hcp
import etl_dim_product
import etl_fact_sales

# ============================================================
# STEP 1: PIPELINETESTS
# ============================================================

class PipelineTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        from logging_setup import configure_logging
        configure_logging("integration_tests")
    def setUp(self):
        self.name="pharma_test_"+uuid.uuid4().hex
        self.db=connect(self.name,create=True)
        initialize(self.db)
        self.data=ROOT/"data"
    def tearDown(self):
        try:
            # Only the unique database created by this test is removed.
            self.db.execute(f"DROP DATABASE `{self.name}`")
        finally:
            self.db.close()
    def test_cleansing_defaults(self):
        row=dict(hcp_id=" hcp-100 ",npi="",full_name=" DR.  PRIYA NAIR. ",
          specialty="",clinic_city="",territory_code="",tier="",email="bad",
          created_date="2026-12-01 00:00:00",modified_date="2026-12-01 00:00:00")
        clean=hcp(row)
        self.assertEqual(clean["full_name"],"Dr. Priya Nair")
        self.assertEqual(clean["email"],"not_provided@unknown.com")
        self.assertEqual(clean["territory_code"],"UNASSIGNED")
    def test_versions_and_repeat_load(self):
        base=etl_dim_hcp.load(self.db,self.data/"src_hcp_master_day1.csv",baseline=True)
        self.assertEqual(base["inserted"],8)
        args=(self.db,self.data/"src_hcp_master_day2.csv")
        delta=etl_dim_hcp.load(*args,effective_at="2026-12-06 00:00:00")
        self.assertEqual((delta["inserted"],delta["versioned"]),(2,2))
        again=etl_dim_hcp.load(*args,effective_at="2026-12-06 00:00:00")
        self.assertEqual((again["inserted"],again["versioned"]),(0,0))
        self.assertEqual(self.db.execute("SELECT COUNT(*) FROM Dim_HCP").fetchone()[0],13)
        etl_dim_product.load(self.db,self.data/"src_product_master.csv")
        etl_fact_sales.load(self.db,self.data/"src_rx_sales.csv")
        etl_fact_sales.load(self.db,self.data/"src_rx_sales.csv")
        rows=self.db.execute("""SELECT f.rx_id,h.territory_code,f.hcp_sk
          FROM Fact_Rx_Sales f JOIN Dim_HCP h ON h.hcp_sk=f.hcp_sk
          WHERE f.rx_id IN ('RX-1001','RX-1009','RX-1011') ORDER BY f.rx_id""").fetchall()
        self.assertEqual([(r[0],r[1]) for r in rows],
                         [("RX-1001","SOUTH-T1"),("RX-1009","SOUTH-T3"),("RX-1011","UNASSIGNED")])
        self.assertEqual(rows[-1][2],-1)
        self.assertEqual(self.db.execute("SELECT COUNT(*) FROM Fact_Rx_Sales").fetchone()[0],11)
    def test_failed_product_load_rolls_back(self):
        import tempfile
        with tempfile.TemporaryDirectory() as tmp:
            bad=Path(tmp)/"bad.csv"
            bad.write_text("product_id,brand_name,therapeutic_area,unit_price,rebate_pct,launch_date\n"
                           "P1,Brand,AREA,10,0,2020-01-01\nP2,Brand,AREA,-1,0,2020-01-01\n",encoding="utf8")
            with self.assertRaises(ValueError):
                etl_dim_product.load(self.db,bad)
        self.assertEqual(self.db.execute("SELECT COUNT(*) FROM Dim_Product").fetchone()[0],0)

if __name__=="__main__":
    unittest.main()
