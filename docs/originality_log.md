# Originality & Academic Integrity Log — SocialPulse

This log tracks independent design decisions, dataset provenance checks, third-party references, and pre-submission originality audits for the HCL Data Analytics assignment.

## 1. Originality Commitments

- All project code, SQL schemas, DAX measures, charts, and report prose are written specifically for `SocialPulse` based on our actual dataset inspection and outputs.
- No existing student project, GitHub repository, notebook, or Power BI layout is cloned or paraphrased.
- Common library syntax (`pandas`, `matplotlib`, `Oracle SQL`, `DAX`) and standard industry formulas (`(likes + comments) / views * 100`) are used cleanly and documented with clear explanations.

## 2. Independent Design Decisions Log

| Date | Phase | Decision | Rationale |
| :--- | :---: | :--- | :--- |
| 2026-12-15 | Phase 1 | Selected user-provided real YouTube dataset (`data.csv`, 3,951 rows) over synthetic multi-platform Kaggle CSVs | Avoids presenting synthetic data as real-world behavior while directly matching `Sports & Entertainment` + YouTube rubric requirements. |
| 2026-12-15 | Phase 1 | Flag edge cases (`is_zero_view_flag`, `is_zero_duration_flag`, `is_ratio_anomaly_flag`, `is_viral_outlier_flag`) instead of blind row deletion | Preserves raw auditability and lets stakeholders toggle edge cases in SQL/Power BI. |
| 2026-12-15 | Phase 1 | Scoped engagement rate to `(like_count + comment_count) / view_count * 100` | Dataset contains public YouTube metrics (`views`, `likes`, `comments`), not `reach`, `impressions`, or `shares`. |

## 3. Dataset Provenance & Licensing Checklist

- [x] Raw dataset SHA-256 checksum recorded (`56C938BC9C69A368929C320F54E3D32EC06B916945C0B74ABDB57719929ABC8E`).
- [x] Raw file preserved untouched in `data/raw/data.csv`.
- [ ] Exact external source URL, author, and license confirmed by user and recorded in `docs/dataset_sources.md`.

## 4. Pre-Submission Similarity & Integrity Audit (To Be Completed in Phase 8)

- [ ] Code review: all functions in `src/` and queries in `sql/` written independently and tested.
- [ ] Report review: all numbers, charts, and conclusions verified against actual notebook/SQL/Power BI outputs.
- [ ] References verified: all external docs (Pandas, Oracle, Power BI/DAX, dataset source) accurately cited.
- [ ] Dashboard originality verified: layout and visual hierarchy designed specifically for `SocialPulse`.
- [ ] AI disclosure (`docs/ai_assistance.md`) up to date.
