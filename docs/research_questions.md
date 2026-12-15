# Problem Statement, Research Questions & KPI Dictionary

## 1. Business Problem Statement

Organizations, creators, and media teams publish video content across Sports, Entertainment, and broader topic verticals on YouTube, yet audience engagement varies dramatically across content categories, video lengths, languages, and publishing schedules. Raw view counts alone can mislead decision-makers because high-view videos may have low audience interaction, while zero-view records, unavailable/zero-duration streams, and extreme viral outliers can distort averages if not cleaned carefully.

**SocialPulse** provides an end-to-end, reproducible analytics pipeline (Python → Oracle SQL → Power BI) to clean raw post data transparently, define consistent engagement KPIs, evaluate Sports & Entertainment performance against broader topics, and deliver evidence-based publishing recommendations.

## 2. Project Objectives & Scope

- **Primary Domain Focus**: **Sports & Entertainment** (`sports`, `music`, `gaming`, `movies` — 1,756 videos), benchmarked against the full 3,951-video dataset (`news`, `technology`, `education`, `AI`).
- **Intended Users**: Content strategists, social media managers, and HCL academic evaluators reviewing analytical rigor and beginner-friendly explainability.
- **Core Assignment Criteria Covered**:
  1. Clean edge cases (`view_count == 0`, zero-duration/unavailable posts, extreme viral outliers) without blind deletion.
  2. Document and verify engagement-rate formulas across **10 sample posts** in Python, Oracle SQL, and Power BI.
  3. Identify the **best publishing day and hour** (based on median/trimmed engagement and volume caveats).
  4. **Rank top content types** (by YouTube `category_id`, `query` topic, and derived video duration format such as Shorts ≤60s, Short-form, Standard, Long-form).

## 3. Research Questions

1. **RQ1 (Overall & Edge-Case Impact)**: What is the overall volume and distribution of views, likes, comments, and engagement rates, and how do zero-view posts and viral outliers affect mean vs. median KPIs?
2. **RQ2 (Sports & Entertainment vs. Benchmark Topics)**: How do Sports & Entertainment topics (`sports`, `music`, `gaming`, `movies`) perform compared to other topics (`news`, `technology`, `education`, `AI`) across views and engagement rate?
3. **RQ3 (Content Format & Category Ranking)**: Which YouTube categories (`category_id`) and video duration formats (e.g., Shorts ≤60s vs. medium vs. long-form) achieve the highest engagement rates and total interactions?
4. **RQ4 (Publishing Timing)**: Which days of the week and UTC hours are associated with higher engagement rates and view performance, and how much does upload volume vary by time?
5. **RQ5 (Content Characteristics)**: What relationships exist between title characteristics (length, sentiment, emojis, punctuation, uppercase ratio), tag count, and engagement metrics? *(Observational correlation only — no causal claims.)*

---

## 4. Documented KPI Dictionary

Because `data.csv` contains YouTube public metrics (`view_count`, `like_count`, `comment_count`) and does **not** contain `reach`, `impressions`, `shares`, or `clicks`, every KPI below uses verifiable columns and handles zero denominators safely.

| KPI Name | Formula | Numerator | Denominator | Units | Aggregation Method | Missing / Zero Handling | Interpretation |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| **Total Posts** | `COUNT(DISTINCT video_id)` | Count of valid unique videos | N/A | Posts (count) | `COUNT` | Exclude invalid/unusable records only if flagged in cleaning | Total volume of analyzed videos |
| **Total Engagement (Interactions)** | `like_count + comment_count` | Sum of likes and comments | N/A | Interactions (count) | `SUM` at post or group level | Treat verified missing/negative counts as invalid; keep valid 0s | Total visible audience actions (excluding views) |
| **Post Engagement Rate (%)** | `CASE WHEN view_count > 0 THEN ((like_count + comment_count) / view_count) * 100 ELSE NULL END` | `like_count + comment_count` | `view_count` | Percentage (`%`) | Mean, Median, or P90 across posts with `view_count > 0` | Return `NULL` / `NaN` when `view_count == 0` (never divide by 0); flag anomalies where `like_count > view_count` | Share of views that generated an active like or comment |
| **Weighted (Overall) Engagement Rate (%)** | `SUM(like_count + comment_count) / NULLIF(SUM(view_count), 0) * 100` | Group total interactions | Group total views | Percentage (`%`) | Ratio of sums (used in SQL `GROUP BY` & Power BI totals) | Safe zero check (`NULLIF` / `DIVIDE`) | Overall engagement rate weighted by traffic volume (differs from unweighted average of post rates) |
| **Like-to-View Ratio (%)** | `(like_count / NULLIF(view_count, 0)) * 100` | `like_count` | `view_count` | Percentage (`%`) | Post-level or weighted ratio | `NULL` if `view_count == 0` | Audience appreciation rate per view |
| **Comment-to-View Ratio (%)** | `(comment_count / NULLIF(view_count, 0)) * 100` | `comment_count` | `view_count` | Percentage (`%`) | Post-level or weighted ratio | `NULL` if `view_count == 0` | Discussion/conversation intensity per view |
| **Average Views per Post** | `SUM(view_count) / COUNT(*)` | Total views | Post count | Views | `AVG` (always report alongside `MEDIAN`) | Compare with median because viral outliers heavily skew mean | Typical view volume per upload |
| **Viral Outlier Flag** | `view_count > Q3 + 1.5 * IQR` (or top 1% / P99 threshold, finalized in Phase 3) | N/A | N/A | Boolean (`0`/`1`) | Row-level classification | Computed on valid positive-view records | Separates extreme viral hits from typical channel performance |

> **Important Metric Distinction**: **Unweighted Mean Post Engagement Rate** (average of individual post percentages) and **Weighted Group Engagement Rate** (sum of interactions ÷ sum of views) answer different questions and must **never** be compared as equivalent. Both will be documented and reconciled explicitly across Python, Oracle SQL, and Power BI.
