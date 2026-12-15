# Methodology — SocialPulse

## 1. Analytical Workflow (Phases 1–8)

1. **Phase 1 — Research & Planning**: Verify real-world dataset provenance, align business questions with HCL assignment criteria, define zero-denominator-safe KPIs, and design the star schema.
2. **Phase 2 — Data Understanding**: Load `data/raw/data.csv` read-only and profile dimensions, column types, missingness, duplicate keys, distributions, and edge cases (`view_count == 0`, `duration_seconds == 0`, `like_count > view_count`, viral outliers).
3. **Phase 3 — Data Cleaning & Quality Audit**: Apply transparent, reversible cleaning functions in `src/data_cleaning.py`. Preserve raw records, standardize text/language/date formats, flag edge cases instead of silently deleting them, and output `reports/data_quality_report.xlsx` with exact before/after row counts.
4. **Phase 4 — Exploratory Data Analysis (EDA)**: Compute descriptive statistics (both mean and median/IQR due to skewness), answer RQ1–RQ4, verify engagement rates on **10 manually audited sample posts**, and export charts to `reports/charts/`.
5. **Phase 5 — Advanced Analysis**: Run correlation analysis (Spearman/Pearson with skewness justification), outlier sensitivity checks (with vs. without top viral posts), content segmentation, and rank top content types/topics.
6. **Phase 6 — Oracle SQL Implementation**: Build Oracle DDL (`01_create_tables.sql`), data load scripts (`02_load_data.sql`), analytical views and queries covering Basic → Intermediate → Advanced SQL (`03_analysis_queries.sql`), and reconciliation checks (`04_validation_queries.sql`).
7. **Phase 7 — Power BI Dashboard**: Load the star-schema tables into Power BI Desktop, verify relationships (`1:*` single direction), create documented DAX measures, and design 4 interactive pages with slicers and drill-down (`Executive Overview`, `Topic & Domain Performance`, `Content Intelligence`, `Trend & Timing Analysis`).
8. **Phase 8 — Validation, Reporting & Integrity Audit**: Run automated `pytest` tests (`tests/test_cleaning.py`, `tests/test_metrics.py`), reconcile Python vs. SQL vs. Power BI totals, assemble `reports/final_project_report.pdf`, prepare `docs/viva_preparation.md`, and complete the originality audit.

## 2. Handling Assignment Edge Cases

| Edge Case | Identified Count (Raw) | Planned Handling Strategy |
| :--- | :---: | :--- |
| **Zero Views (`view_count == 0`)** | 17 | Keep in dataset with `is_zero_view_flag = 1`; set `engagement_rate_pct = NULL` so division by zero never occurs; analyze separately in data quality report. |
| **Zero-Duration / Unavailable Posts** | 15 (`duration_seconds == 0`) | Inspect titles/descriptions in Phase 2/3 (e.g., livestreams, premieres, removed/unavailable content); flag via `is_zero_duration_flag = 1` rather than silent deletion. |
| **Ratio Anomalies (`like_count > view_count`)** | 17 | Inspect overlap with zero-view rows; flag via `is_ratio_anomaly_flag = 1` and exclude from post-level engagement-rate averages. |
| **Viral Outlier Posts** | TBD in Phase 3 (max `1,006,397,969` views) | Flag using IQR / top-percentile rule (`is_viral_outlier_flag = 1`); report all key KPIs **both with and without viral outliers** and prefer **median** alongside mean. |

## 3. Analytical Integrity Rules

- **No Causal Claims**: Observational social media data reveals *associations* (correlation), not cause-and-effect.
- **No Unverified Claims**: Only report tool outputs, SQL results, and screenshots actually generated and observed.
- **10-Post Verification Rule**: Select 10 diverse posts (normal, high-engagement, viral, zero-view) and verify their engagement rate by hand, in Python, in Oracle SQL, and in Power BI.
