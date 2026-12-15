# AI Assistance & Transparency Disclosure — SocialPulse

In accordance with academic integrity guidelines, this document transparently records how AI tools assisted during the development of **SocialPulse** and how every output was reviewed and validated.

## 1. AI Tools Used

| Tool | Role in Project | Scope of Assistance |
| :--- | :--- | :--- |
| **Antigravity (AI Coding & Analytics Assistant)** | Architecture planning, Python module/notebook drafting, Oracle SQL script drafting, DAX/Power BI documentation, unit tests, and PDF report generation | Assisted across Phases 1–8 under user oversight; all code was executed against `data/raw/data.csv` and verified via automated checks. |
| **ChatGPT** | Not used | N/A |

## 2. Phase-by-Phase Assistance & Verification Log

| Date | Phase | AI-Assisted Components | Verification Performed |
| :--- | :---: | :--- | :--- |
| 2026-12-15 | Phase 1 | Directory setup, `docs/` planning files, ER star-schema Mermaid diagram, `README.md` | Verified raw CSV dimensions (`3,951 × 32`), SHA-256 hash match, and raw edge-case counts directly in Python. |
| 2026-12-15 | Phases 2–3 | `src/data_loader.py`, `src/data_cleaning.py`, `src/feature_engineering.py`, notebooks `01`–`02`, `reports/data_quality_report.xlsx` | Executed notebooks end-to-end; verified `3,951` preserved rows, `17` zero-view flags, `15` zero-duration flags, and star-schema CSV exports. |
| 2026-12-15 | Phases 4–5 | Notebooks `03`–`05`, 6 Matplotlib/Seaborn charts, 10-post audit table, Spearman & Mann-Whitney U tests | Executed notebooks end-to-end; inspected actual outputs and `data/interim/ten_post_verification.csv`. |
| 2026-12-15 | Phase 6 | `sql/01_create_tables.sql`–`04_validation_queries.sql`, `src/validation.py` | Ran relational SQL reconciliation (`0` orphan FKs, exact match on `32.57B` views & `471.30M` engagement, `0.0` diff on 10 posts). Oracle XE execution marked pending local DB availability. |
| 2026-12-15 | Phase 7 | `powerbi/SocialPulse_Theme.json`, `powerbi/dax_measures.dax`, `powerbi/dashboard_documentation.md` | Documented exact star-schema relationships and DAX formulas; `.pbix` binary assembly marked pending local Power BI Desktop GUI execution. |
| 2026-12-15 | Phase 8 | `tests/test_cleaning.py`, `tests/test_metrics.py`, `docs/viva_preparation.md`, `reports/final_project_report.pdf`, final docs | Executed `pytest -v` and verified PDF generation from actual charts and tables. |

## 3. External Technical References Consulted

- Official Python `pandas`, `scipy.stats`, `matplotlib`, `seaborn`, `openpyxl`, `reportlab`, and `pytest` API documentation.
- Official Oracle Database SQL Language Reference (`CREATE TABLE`, `CREATE VIEW`, `MEDIAN`, `RANK`, `DENSE_RANK`, `LAG`, `NULLIF`).
- Official Microsoft Power BI / DAX Reference (`DIVIDE`, `CALCULATE`, `RANKX`, star-schema modeling).
- YouTube Data API v3 standard public metric and `categoryId` definitions.
