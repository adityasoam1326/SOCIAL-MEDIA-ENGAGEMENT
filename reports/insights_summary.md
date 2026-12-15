# SocialPulse — Insights Summary Report (Sports & Entertainment)

## 1. Dataset Scope & Cleaning Summary
- **Raw Dataset**: `3,951` YouTube posts (`data/raw/data.csv`, preserved unchanged).
- **Domain Cleaning**: Filtered to **Sports & Entertainment** (`sports`, `music`, `gaming`, `movies`), excluding `2,195` non-domain rows (`news`, `technology`, `education`, `AI`) -> **`1,756` clean Sports & Entertainment posts** (`1,742` valid-rate posts).
- **Edge Cases Flagged**: `14` zero-view posts (rate set to `NULL`), `14` ratio anomalies (`like > view`), `6` zero-duration livestreams, and `267` viral IQR outliers.

## 2. Documented KPI Formula
- `Total Engagement = Likes + Comments`
- `Engagement Rate (%) = ((Likes + Comments) / Views) * 100` (with `NULL` when `Views = 0`)
- **Total Views**: `17,646,202,546`
- **Total Engagement**: `272,721,751`
- **Weighted Engagement Rate**: `1.5455%`
- **Median Post Engagement Rate**: `1.2378%`

## 3. Key Findings (Rubric Criteria)
1. **Top Topics**: **`gaming`** leads median engagement rate (**2.20%**), while **`sports`** leads total engagement volume (**128,197,340** interactions).
2. **Top Content Category (>=10 posts)**: **`Science & Technology`** (**3.15%** median engagement rate).
3. **Top Video Duration Format**: **`Shorts (<=60s)`** leads median engagement rate (**1.40%**), while `Shorts (<=60s)` drives the largest total engagement volume.
4. **Best Posting Day**: **`Saturday`** (**1.32%** median rate, `n=351`).
5. **Best Posting Hour (UTC, >=15 posts)**: **`16:00 UTC`** (**1.61%** median rate, `n=88`).

## 4. Exported Reports
- `reports/data_quality_report.xlsx` (5 worksheets)
- `reports/insights_summary.xlsx` (7 worksheets)
- `data/interim/ten_post_verification.csv` (10 audited Sports & Entertainment posts)
