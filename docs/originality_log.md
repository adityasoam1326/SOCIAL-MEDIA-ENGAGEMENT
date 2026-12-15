# Originality & Academic Integrity Log — SocialPulse

This log tracks independent design decisions, dataset provenance checks, third-party references, and pre-submission originality audits for the HCL Data Analytics assignment.

## 1. Originality Commitments

- All project code (`src/`, `tests/`), SQL schemas/queries (`sql/`), DAX measures (`powerbi/`), charts (`reports/charts/`), notebooks (`notebooks/`), and report prose (`reports/final_project_report.pdf`) were developed specifically for **SocialPulse** from actual execution outputs.
- No existing student project, GitHub repository, notebook, or Power BI layout was cloned or paraphrased.
- Standard technical terminology, library APIs (`pandas`, `scipy`, `reportlab`, `pytest`), and standard KPI formulas (`(likes + comments) / views * 100`) are used openly without attempting to manipulate similarity metrics.

## 2. Independent Design Decisions Log

| Date | Phase | Decision | Rationale |
| :--- | :---: | :--- | :--- |
| 2026-12-15 | Phase 1 | Selected user-provided real YouTube dataset (`data.csv`, 3,951 rows) over synthetic multi-platform Kaggle CSVs | Avoids presenting synthetic data as real-world behavior while directly matching `Sports & Entertainment` + YouTube rubric requirements. |
| 2026-12-15 | Phase 3 | Flag edge cases (`is_zero_view_flag`, `is_zero_duration_flag`, `is_ratio_anomaly_flag`, `is_viral_outlier_flag`) instead of blind deletion | Preserves raw auditability (`17` zero-view, `15` zero-duration, `612` IQR outliers) and enables transparent toggling in SQL/Power BI. |
| 2026-12-15 | Phase 4 | Extracted `#hashtags` directly from `description` via regex and reported both weighted and median engagement rates | Prevents misinterpretation of passive high-view categories (`music`/`movies`) vs. interactive communities (`gaming`/`sports`). |
| 2026-12-15 | Phase 5 | Used Spearman rank correlation and Mann-Whitney U non-parametric test | Appropriate for heavily skewed view distributions (`0` to `1.006B`). |

## 3. Dataset Provenance & Licensing Checklist

- [x] Raw dataset SHA-256 checksum recorded (`56C938BC9C69A368929C320F54E3D32EC06B916945C0B74ABDB57719929ABC8E`).
- [x] Raw file preserved untouched in `data/raw/data.csv`.
- [ ] External source URL, author, and license confirmed by user and updated in `docs/dataset_sources.md`.

## 4. Phase 8 Pre-Submission Similarity & Integrity Audit

- [x] **Code review**: All modules (`src/data_loader.py`, `src/data_cleaning.py`, `src/feature_engineering.py`, `src/validation.py`) and tests (`tests/`) authored independently and verified via `pytest`.
- [x] **Report & metric verification**: Every chart (`reports/charts/01..06.png`) and table in `reports/final_project_report.pdf` matches executed notebook outputs and relational SQL reconciliation (`10` audited posts verified with `0.0` rate difference).
- [x] **Tooling honesty verified**: Live Oracle XE execution and `.pbix` binary saving in Power BI Desktop are explicitly marked as pending local GUI/DB execution rather than fabricated.
- [x] **AI disclosure verified**: [docs/ai_assistance.md](ai_assistance.md) records all AI-assisted files and verification steps.
