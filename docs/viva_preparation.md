# Beginner Viva Preparation & Demo Video Guide — SocialPulse

Use this guide to confidently explain every part of **SocialPulse** during your HCL Data Analytics evaluation or viva, and to record your demo video.

---

## Part 1: Likely Viva Questions & Simple Answers

### Q1. What business problem does SocialPulse solve?
**Answer:** Content teams often judge social media posts only by raw view counts. That can mislead decisions because mega-viral videos pull averages way up, while zero-view or zero-duration records can break engagement formulas. SocialPulse cleans those edge cases transparently, verifies a standard engagement rate across Python, Oracle SQL, and Power BI, and identifies which topics, formats, days, and hours perform best—especially in **Sports & Entertainment**.

### Q2. Why did you keep zero-view and viral outlier rows instead of deleting them?
**Answer:** Deleting rows silently hides real behavior. Instead, we added flag columns (`is_zero_view_flag`, `is_zero_duration_flag`, `is_ratio_anomaly_flag`, `is_viral_outlier_flag`).
- For the `17` zero-view rows (`view_count == 0`), we return `NULL`/`NaN` for engagement rate instead of dividing by zero.
- For the `612` viral IQR outliers (`view_count > 8,925,727.38`), flagging lets us compare **Mean Views with outliers (`8.28M`) vs. without outliers (`1.22M`)**, proving why **Median (`640.5K`)** is much more trustworthy.

### Q3. How do you define Engagement Rate, and why are there two versions?
**Answer:** Since our YouTube dataset has public views, likes, and comments (no private `reach` or `impressions`), we define:
- **Post Engagement Rate (%)** = `((like_count + comment_count) / view_count) * 100`
- **Weighted Group Engagement Rate (%)** = `SUM(like_count + comment_count) / SUM(view_count) * 100` (`1.4469%` overall)
- **Median Post Engagement Rate (%)** = middle value across valid posts (`1.3042%` overall)
Weighted rate reflects total traffic volume (heavily influenced by big viral videos), while median post rate reflects a typical upload.

### Q4. What did you discover about Sports & Entertainment vs. other topics?
**Answer:** Sports & Entertainment (`1,756` videos) generates **2.77× higher median views** (`1,066,756` vs. `378,273` on valid-rate posts) and a higher **weighted engagement rate** (`1.5455%` vs. `1.3303%`), led by **`gaming` (`2.2029%` median rate)** and **`sports` (`128.20M` total engagement)**. Meanwhile, **`music`** and **`movies`** get huge views (`4.04M` and `1.07M` medians) with lower interaction rates (`0.83%` and `0.77%`), because viewers often watch/listen passively.

### Q5. What are the best content formats, posting day, and posting hour?
**Answer:**
- **Top Duration Formats**: `Standard (5–20 min)` has the highest **median post engagement rate (`1.47%`)**, while `Shorts (<=60s)` drives **`81.68%` of total engagement (`384.95M` interactions)** and the highest median views (`1.24M`).
- **Best Posting Day**: `Thursday` (`1.360%` median rate, `n=501`), closely followed by `Tuesday` (`1.358%`).
- **Best Posting Hour**: `22:00 UTC` (`2.118%` median rate among hours with `>=30` posts, `n=122`).

### Q6. Why did you use Spearman correlation and Mann-Whitney U instead of Pearson correlation and t-test?
**Answer:** Views and engagement rates are strongly skewed with extreme viral outliers (`1 billion+` views). Spearman correlation uses ranks rather than raw values, and Mann-Whitney U compares distributions without assuming a normal bell curve.

### Q7. Why normalize into a Star Schema (`DIM_*` and `FACT_*`) for Oracle SQL and Power BI?
**Answer:** A Star Schema avoids repeating long text names (like channel titles or category labels) in every row, enforces Primary/Foreign Key integrity in Oracle SQL, and makes Power BI slicers and drill-downs fast and reliable.

### Q8. What is the difference between `RANK()`, `DENSE_RANK()`, and `LAG()` in your Oracle SQL script?
**Answer:**
- `RANK()` skips numbers after ties (1, 1, 3), while `DENSE_RANK()` does not skip (1, 1, 2).
- `LAG()` looks at the previous row's value—we used it to calculate **Month-over-Month engagement change** without a slow self-join.
- `NULLIF(SUM(view_count), 0)` safely turns `0` into `NULL` so Oracle never throws `ORA-01476: divisor is equal to zero`.

### Q9. Can you claim that posting on Thursday at 22:00 UTC *causes* higher engagement?
**Answer:** **No.** This is observational data, not a randomized experiment. Timing differences can reflect creator schedules, audience time zones, or topic mixes—so we report associations and test recommendations carefully, never causal claims.

---

## Part 2: 2–3 Minute Demo Video Walkthrough Script

1. **0:00–0:25 — Problem & Architecture**: Show `README.md` and the Star Schema diagram in `docs/project_architecture.md`. Explain the Sports & Entertainment focus and raw dataset (`3,951` YouTube videos).
2. **0:25–1:00 — Python Cleaning & Edge Cases**: Open `02_data_cleaning.ipynb` and `reports/data_quality_report.xlsx`. Highlight the `17` zero-view rows, `15` zero-duration livestreams, and `612` viral outliers, explaining why flagging beats blind deletion.
3. **1:00–1:40 — EDA, Insights & 10-Post Audit**: Show `reports/charts/` (`01_topic_engagement_comparison.png`, `02_content_category_format_ranking.png`, `03_posting_day_hour_heatmap.png`) and `data/interim/ten_post_verification.csv`.
4. **1:40–2:15 — Oracle SQL & Automated Validation**: Show `sql/01_create_tables.sql`, `sql/03_analysis_queries.sql` (CTEs, `RANK`, `LAG`, `NULLIF`), and run `pytest` (`tests/test_cleaning.py`, `tests/test_metrics.py`) showing 100% pass and exact Python-vs-SQL match.
5. **2:15–3:00 — Power BI Dashboard**: Walk through the 4 pages in `SocialPulse.pbix` (once assembled in Power BI Desktop), demonstrating domain slicers, drill-down (`Domain -> Topic`), and the 10-post verification table.
