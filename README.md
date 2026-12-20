# Batch-Nov-2026-12
# Store Performance Analytics & KPI Reporting (`RET-CP-06`)

- **Document ID:** RET-CP-06-PS
- **Capstone Project:** RET-CP-06
- **Domain / Sub-domain:** Retail / Store Operations
- **Process Area:** Store & Workforce Management
- **Tech Stack:** Python, Flask, MySQL, HTML/CSS/JS

## Problem Statement
Store performance is reviewed in monthly spreadsheets that arrive late, with each region using its own definitions. Managers cannot see daily performance against target or compare stores fairly.

## Impact & Root Causes
Slow and inconsistent reporting delays corrective action and weakens accountability due to:
- KPI definitions differing by region
- Reports built manually from multiple sources
- No daily performance view for store managers

## Objectives & Success Measures
- **Governed KPIs:** Publish one set of store KPIs with agreed definitions (100% governed).
- **Daily Visibility:** Give store managers daily performance against target before trading begins (by **9:00 AM** each trading day).
- **Fair Comparison:** Compare stores fairly across formats and sizes.
- **Reporting Efficiency:** Measurable reduction in reporting time against baseline.

## Repository Structure (TDD Section 20)
```text
store-kpi/
├── catalogue/    # KPI definitions and versions (F-01, F-07)
├── pipeline/     # load.py, completeness.py (F-02, R-03)
├── metrics/      # compute.py (F-03), status.py (F-04, R-02)
├── comparison/   # fair.py (F-05)
├── api/          # Flask REST API endpoints
├── web/          # Dashboards (F-06)
├── tests/        # Test suite T-01 to T-08
└── scripts/      # make_synthetic.py (30 stores, 400 days, seed 42)

#To run the CLI file 
#python -m pytest -v

To run sprint 2:
python run_api.py
python -m pytest tests/acceptancetest_t01_t02.py tests/acceptancetest_t03_t04.py tests/acceptancetest_t05_t06.py tests/acceptancetest_t07_t08.py tests/acceptancetest_t09_t10.py -v
