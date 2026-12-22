# Batch 15 Commercial Pharma Case Study

HCP Territory Realignment & Rx Revenue Attribution

## Deliverables

| Deliverable | Location |
|---|---|
| DEL-01 STTM | `docs/B15_Ruthik_Pharma_STTM_v1.0.xlsx` |
| DEL-02 LDM and PDM | `docs/B15_Ruthik_Pharma_LDM_PDM_v1.1.png`, plus individual PDF diagrams |
| DEL-03 Python | `src/` |
| DEL-04 DDL and seed | `ddl/01_create_tables.sql`, then `ddl/02_seed_control_and_defaults.sql` |
| DEL-05 ETL test report | `docs/B15_Ruthik_Pharma_ETL_TestReport_v1.0.xlsx` and PDF copy |
| DEL-05 SQL queries | `tests/validation_dim_checks.sql`, `tests/validation_fact_checks.sql` |
| DEL-06 Evidence | `evidence/B15_Ruthik_Evidence_*.png` and underlying CSV extracts |
| DEL-07 Repository | `b15-ruthik-pharma-dw-etl` (local Git history in `repository.bundle`) |

## Run locally

Install Python 3.10+ and MySQL 8.0.23+. Open this folder in VS Code. Enter your MySQL username and password in `config.ini` and save it. Keep credentials private. The account needs permission to create the project database and tables.

In the project terminal, run these commands in order.

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe src/run_pipeline.py
.\.venv\Scripts\python.exe tests/run_checks.py
.\.venv\Scripts\python.exe -m unittest discover -s tests -p "test_*.py"
```

The pipeline creates the schema and seeds defaults automatically. The automated tests create and remove separate test databases. View tables in MySQL Workbench under `commercial_pharma_case`. Use a new database name for a clean replay. Logs are saved in `logs/`.

## Processing

The Day 1 HCP baseline is cleaned and deduplicated. Day 2 uses timestamps and SCD Type 2 to preserve territory history from December 6, 2026. Products use Type 1. Each Rx is linked to the HCP version valid on its date and to its product. Unknown HCPs use key -1. Revenue is calculated from quantity, catalog price and rebate.

The recorded run loaded 13 HCP rows, 5 products and 11 facts. All seven SQL checks passed. Evidence images reproduce the recorded MySQL results in a Workbench-style grid. They are reconstructed views, not screenshots of the Workbench application. The source reconciliation records the RX-1011 discount difference. See `docs/Requirements_Checklist.md` for assumptions.

Pipeline and validation logs use timestamp, level and message columns separated by vertical bars. The pipeline logs each step, file checks, HCP changes, watermark values and the execution summary.

## GitHub

The repository has not been published. To create a checkout from the included bundle, run `git clone repository.bundle b15-ruthik-pharma-dw-etl`. Copy `config.ini.example` to `config.ini` in the checkout. Keep the GitHub repository name lowercase and hyphenated as shown.

