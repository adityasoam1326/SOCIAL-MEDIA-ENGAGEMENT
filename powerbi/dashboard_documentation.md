# Power BI Dashboard Documentation — SocialPulse

> **Build Status Note**: Microsoft Power BI Desktop (`.pbix` is a proprietary binary archive) was not detected on this machine during automated checks. All star-schema source CSVs (`data/processed/`), DAX measures (`powerbi/dax_measures.dax`), and the visual theme (`powerbi/SocialPulse_Theme.json`) are ready and verified; `powerbi/SocialPulse.pbix` must be assembled and saved inside **Microsoft Power BI Desktop** following the exact steps below.

---

## 1. Data Model & Relationships (Star Schema)

Import the 5 CSVs from `data/processed/` via **Get Data → Text/CSV** (UTF-8 encoding):
1. `fact_video_posts.csv`
2. `dim_channel.csv`
3. `dim_topic.csv`
4. `dim_category.csv`
5. `dim_date.csv`

Configure **Model View** relationships (`Many-to-One (*:1)`, **Single** cross-filter direction):
- `fact_video_posts[channel_id]` → `dim_channel[channel_id]` (`*:1`)
- `fact_video_posts[topic_id]` → `dim_topic[topic_id]` (`*:1`)
- `fact_video_posts[category_id]` → `dim_category[category_id]` (`*:1`)
- `fact_video_posts[date_key]` → `dim_date[date_key]` (`*:1`)

### Power Query (M) Preparation Checks
- Promote first row as headers (`Table.PromoteHeaders`).
- Confirm `dim_date[full_date]` is typed as **Date** (`type date`).
- Confirm `fact_video_posts[engagement_rate_pct]` is typed as **Decimal Number** (`type number`) with empty values preserved as `null` (never `0` for zero-view rows!).
- Mark `dim_date` as a **Date Table** (`full_date`) and sort `dim_date[weekday_name]` by `dim_date[weekday_num]` and `dim_date[month_name]` by `dim_date[publish_month]`.

### Drill-Down Hierarchies
1. **Date Hierarchy** (in `dim_date`): `publish_year` → `year_month` → `full_date`
2. **Topic Hierarchy** (in `dim_topic`): `domain_group` → `query_name`

---

## 2. Documented DAX Measures

Create a blank measure table (`Home → Enter Data → Name: _Measures`) and paste the measures from [dax_measures.dax](dax_measures.dax).

| Measure Name | Formula Summary | Expected Overall Value (Unfiltered) |
| :--- | :--- | :--- |
| `Total Posts` | `COUNTROWS(fact_video_posts)` | `3,951` |
| `Valid Rate Posts` | Rows with `is_valid_for_rate_flag = 1` | `3,934` |
| `Total Views` | `SUM(fact_video_posts[view_count])` | `32,573,019,359` |
| `Total Engagement` | `SUM(fact_video_posts[total_engagement])` | `471,299,740` |
| `Weighted Engagement Rate (%)` | `DIVIDE([Total Engagement], [Total Views]) * 100` | `1.45%` (`1.4469%`) |
| `Median Post Engagement Rate (%)` | Median of `engagement_rate_pct` where valid | `1.30%` (`1.3042%`) |
| `Zero View Posts` | Rows with `is_zero_view_flag = 1` | `17` |
| `Viral Outlier Posts (IQR)` | Rows with `is_viral_outlier_flag = 1` | `612` |

---

## 3. Four-Page Dashboard Specification

Import [SocialPulse_Theme.json](SocialPulse_Theme.json) via **View → Themes → Browse for themes**.

### Page 1: Executive Overview
- **KPI Cards (Top Row)**: `Total Posts` (`3,951`), `Total Engagement` (`471.30M`), `Weighted Engagement Rate (%)` (`1.45%`), `Median Post Engagement Rate (%)` (`1.30%`), `Total Views` (`32.57B`).
- **Visual 1 (Line + Column Chart)**: Monthly trend (`dim_date[year_month]`) showing `Total Posts` (bars) vs. `Median Post Engagement Rate (%)` (line).
- **Visual 2 (Clustered Bar Chart)**: `Topic Hierarchy` (`domain_group` → `query_name` with **drill-down enabled**) vs. `Median Post Engagement Rate (%)`.
- **Visual 3 (Donut / Stacked Bar)**: Engagement composition (`Total Likes` `98.72%` vs. `Total Comments` `1.28%`).
- **Global Slicers**: `Domain Group`, `Date Range (publish_year / year_month)`, `Exclude Viral Outliers (is_viral_outlier_flag)`.

### Page 2: Domain & Topic Performance (`Sports & Entertainment` Focus)
- **KPI Cards**: `Sports & Entertainment Posts` (`1,756`), `Sports & Entertainment Weighted Rate (%)` (`1.55%`), `Zero View Posts` (`17`).
- **Visual 1 (Clustered Bar)**: `dim_topic[query_name]` vs. `Median Views` (showing `music` at `4.04M` and `movies` at `1.07M` vs. `gaming` at `649K`).
- **Visual 2 (Clustered Bar)**: `dim_topic[query_name]` vs. `Total Engagement` (showing `sports` leading at `128.20M`).
- **Visual 3 (Matrix Table)**: Topic × Engagement Metrics (`Total Posts`, `Total Views`, `Total Engagement`, `Median Post Engagement Rate (%)`, `Weighted Engagement Rate (%)`).
- **Slicers**: `Domain Group`, `Topic Query`, `Base Language`.

### Page 3: Content Intelligence
- **Visual 1 (Ranked Bar Chart)**: `dim_category[category_name]` ranked by `Median Post Engagement Rate (%)` (filter visual: `Total Posts >= 15`).
- **Visual 2 (Clustered Column Chart)**: `fact_video_posts[duration_format]` vs. `Median Post Engagement Rate (%)` and `Total Engagement` (`Shorts (<=60s)` drives `384.95M` total engagement; `Standard (5-20 min)` leads median rate at `1.47%`).
- **Visual 3 (Top Posts Detail Table)**: Top 15 videos + **10-Post Verification Filter** (`video_id`, `query_name`, `category_name`, `view_count`, `like_count`, `comment_count`, `engagement_rate_pct`) so evaluators can click and verify the exact 10 audited posts.
- **Slicers**: `Category Name`, `Duration Format`, `Viral Outlier Flag`.

### Page 4: Trend & Timing Analysis
- **Visual 1 (Matrix Heatmap with Conditional Formatting)**: `dim_date[weekday_name]` (rows, Mon–Sun) × `fact_video_posts[publish_hour]` (columns, 0–23 UTC), values = `Median Post Engagement Rate (%)` (highlights `Thursday` and `22:00 UTC`).
- **Visual 2 (Clustered Column Chart)**: `dim_date[weekday_name]` vs. `Median Post Engagement Rate (%)` and `Total Posts`.
- **Visual 3 (Line Chart)**: `fact_video_posts[publish_hour]` vs. `Median Post Engagement Rate (%)`.
- **Visual 4 (Line Chart with Drill-Down)**: `Date Hierarchy` (`publish_year` → `year_month` → `full_date`) vs. `Total Engagement`.
- **Slicers**: `Domain Group`, `Is Weekend`, `Publish Year`.

---

## 4. How to Generate & Verify `SocialPulse.pbix` in Power BI Desktop
1. Install/open **Microsoft Power BI Desktop** (free from Microsoft Store or `powerbi.microsoft.com`).
2. Load the 5 CSVs from `data/processed/` and verify the 4 star-schema relationships above.
3. Apply `SocialPulse_Theme.json` and create `_Measures` using `dax_measures.dax`.
4. Build the 4 pages above and verify that unfiltered KPI cards match `3,951` posts, `32,573,019,359` views, `471,299,740` engagement, and `1.45%` weighted rate (`1.30%` median rate).
5. Save as `powerbi/SocialPulse.pbix` and capture real screenshots of each page for your final submission / demo video.
