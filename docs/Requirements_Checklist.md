# Case-study requirements review

## Deliverables

| Requirement | Location | Result |
| --- | --- | --- |
| DEL-01 STTM | B15_Ruthik_Pharma_STTM_v1.0.xlsx, model_spec.py | Column rules, defaults, keys and derivations |
| DEL-02 LDM/PDM | B15_Ruthik_Pharma_LDM_v1.0.pdf, B15_Ruthik_Pharma_PDM_v1.0.pdf | Logical and physical star diagrams |
| DEL-03 Python | src/, config.ini.example | Modular loaders, cleansing, logging and configuration |
| DEL-04 DDL and seed | ddl/01_create_tables.sql, ddl/02_seed_control_and_defaults.sql | MySQL 8 tables, constraints and defaults |
| DEL-05 SQL testing | tests/validation_dim_checks.sql, tests/validation_fact_checks.sql, B15_Ruthik_Pharma_ETL_TestReport_v1.0.xlsx, validation.json | Seven executed checks |
| DEL-06 Evidence | evidence/ | Watermarks, history, Rx mappings and source reconciliation |
| DEL-07 Repository | README.md, requirements.txt | Local Git-ready project; no remote publication |

## Execution checks

- D-1 compares baseline and post-load counts. Day 1 has eight providers plus the unknown member. Day 2 has ten current providers, two expired versions and one unknown member.
- D-2 groups territory and current status. D-3 checks duplicate active keys.
- D-4 checks HCP-001, HCP-002 and HCP-004. The source and current values are also in cleansing_spot_check.csv.
- D-5 checks mandatory fields, casing and email format.
- F-1 compares net-sales bands, volumes and amounts to independently calculated source totals.
- F-2 checks foreign keys, date attribution and the specified Rx mappings.

## Source and narrative differences

The provided CSV names and values are authoritative for execution. The narrative names HCP-003 as Dr. Vikram Patel, while the CSV names that ID Dr. Rajesh Menon. The territory change remains WEST-T1 to WEST-T2.

The source Rx price and discount are checked against catalog-derived values. RX-1011 supplies a zero discount, while PRD-102 has a 15% rebate. The calculated discount is 337.50. The discrepancy is retained in source_reconciliation.csv.

The source Rx creation timestamp has no target fact column. It is parsed and retained in the reconciliation extract. Date-only Rx values are matched to inclusive calendar dates. This includes the initial HCP version on its first day even when created_date has a time after midnight.

The HCP current-version uniqueness rule uses an invisible generated MySQL column. The control table is operational metadata outside the star relationships.
