"""End-to-end Sports & Entertainment cleaning, report export & 10-post audit pipeline.

Reads untouched data/raw/data.csv (3,951 rows), filters to the assignment
domain Sports & Entertainment (1,756 rows: sports, music, gaming, movies),
exports cleaned & star-schema CSVs, exports ten_post_verification.csv, and
builds two Excel reports + a clean Insights Summary Markdown report:
  - reports/data_quality_report.xlsx
  - reports/insights_summary.xlsx
  - reports/insights_summary.md
"""

from pathlib import Path
import sys
import pandas as pd

PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from src.data_loader import load_raw_data
from src.data_cleaning import clean_social_data, build_star_schema_tables
from src.feature_engineering import add_engagement_kpis, compute_group_kpis
from src.validation import TEN_POST_IDS


def run_all() -> dict:
    raw_df = load_raw_data(PROJECT_ROOT / "data" / "raw" / "data.csv")
    cleaned_df, audit = clean_social_data(raw_df, domain_scope="sports_entertainment")
    cleaned_df = add_engagement_kpis(cleaned_df)

    processed_dir = PROJECT_ROOT / "data" / "processed"
    interim_dir = PROJECT_ROOT / "data" / "interim"
    reports_dir = PROJECT_ROOT / "reports"
    processed_dir.mkdir(parents=True, exist_ok=True)
    interim_dir.mkdir(parents=True, exist_ok=True)
    reports_dir.mkdir(parents=True, exist_ok=True)

    # 1. Export cleaned CSV + Star Schema CSVs
    cleaned_df.to_csv(processed_dir / "socialpulse_cleaned.csv", index=False)
    star_tables = build_star_schema_tables(cleaned_df)
    for name, tbl in star_tables.items():
        tbl.to_csv(processed_dir / f"{name}.csv", index=False)

    # 2. Prepare 10-post Sports & Entertainment verification table
    ten_df = cleaned_df[cleaned_df["video_id"].isin(TEN_POST_IDS)].sort_values("view_count", ascending=False)
    audit_10 = ten_df[[
        "video_id", "query", "category_name", "channel_title", "view_count",
        "like_count", "comment_count", "total_engagement", "engagement_rate_pct", "is_zero_view_flag"
    ]].copy()
    audit_10["manual_formula_check"] = audit_10.apply(
        lambda r: round(((r["like_count"] + r["comment_count"]) / r["view_count"]) * 100.0, 6) if r["view_count"] > 0 else None,
        axis=1,
    )
    audit_10["engagement_rate_rounded_6"] = audit_10["engagement_rate_pct"].round(6)
    try:
        audit_10.to_csv(interim_dir / "ten_post_verification.csv", index=False)
    except PermissionError:
        audit_10.to_csv(interim_dir / "ten_post_verification_sports_ent.csv", index=False)
        print("Warning: ten_post_verification.csv is locked (open in Excel); wrote ten_post_verification_sports_ent.csv instead.")

    # 3. Data Quality Excel Report
    zv = cleaned_df[cleaned_df["is_zero_view_flag"] == 1]
    zd = cleaned_df[cleaned_df["is_zero_duration_flag"] == 1]
    audit_df = pd.DataFrame([{"metric": k, "value": v} for k, v in audit.items()])
    schema_df = pd.DataFrame({
        "column": cleaned_df.columns,
        "dtype": [str(cleaned_df[c].dtype) for c in cleaned_df.columns],
        "null_count": [int(cleaned_df[c].isna().sum()) for c in cleaned_df.columns],
        "unique_count": [int(cleaned_df[c].nunique(dropna=True)) for c in cleaned_df.columns],
    })
    top25_viral = cleaned_df.nlargest(25, "view_count")[
        ["video_id", "query", "category_name", "channel_title", "view_count", "like_count", "comment_count", "engagement_rate_pct"]
    ]
    with pd.ExcelWriter(reports_dir / "data_quality_report.xlsx", engine="openpyxl") as writer:
        audit_df.to_excel(writer, sheet_name="Cleaning_Audit", index=False)
        schema_df.to_excel(writer, sheet_name="Cleaned_Schema_Profile", index=False)
        zv[["video_id", "query", "category_name", "title", "view_count", "like_count", "comment_count", "duration_seconds"]].to_excel(
            writer, sheet_name="Zero_View_Anomalies", index=False
        )
        zd[["video_id", "query", "category_name", "title", "view_count", "like_count", "duration_seconds"]].to_excel(
            writer, sheet_name="Zero_Duration_Posts", index=False
        )
        top25_viral.to_excel(writer, sheet_name="Top25_Viral_Outliers", index=False)

    # 4. Insights Summary Excel & Markdown Reports
    valid = cleaned_df[cleaned_df["is_valid_for_rate_flag"] == 1].copy()
    topic_kpis = compute_group_kpis(cleaned_df, "query").sort_values("median_post_eng_rate_pct", ascending=False)
    cat_kpis = compute_group_kpis(cleaned_df, "category_name").sort_values("median_post_eng_rate_pct", ascending=False)
    fmt_kpis = compute_group_kpis(cleaned_df, "duration_format").sort_values("median_post_eng_rate_pct", ascending=False)

    weekdays = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"]
    day_kpis = compute_group_kpis(cleaned_df, "weekday_name")
    day_kpis["weekday_name"] = pd.Categorical(day_kpis["weekday_name"], categories=weekdays, ordered=True)
    day_kpis = day_kpis.sort_values("median_post_eng_rate_pct", ascending=False)

    hour_kpis = compute_group_kpis(cleaned_df, "publish_hour").sort_values("median_post_eng_rate_pct", ascending=False)

    kpi_overview = pd.DataFrame([
        {"Metric": "Raw Dataset Rows", "Value": audit["raw_rows"]},
        {"Metric": "Non-Domain Rows Excluded (News/Tech/Edu/AI)", "Value": audit["non_domain_rows_excluded"]},
        {"Metric": "Sports & Entertainment Cleaned Posts", "Value": audit["cleaned_rows"]},
        {"Metric": "Valid-Rate Posts (Views > 0)", "Value": audit["valid_for_rate_rows"]},
        {"Metric": "Total Views", "Value": int(cleaned_df["view_count"].sum())},
        {"Metric": "Total Engagement (Likes + Comments)", "Value": int(cleaned_df["total_engagement"].sum())},
        {"Metric": "Weighted Engagement Rate (%)", "Value": round((cleaned_df["total_engagement"].sum() / cleaned_df["view_count"].sum()) * 100, 4)},
        {"Metric": "Median Post Engagement Rate (%)", "Value": round(float(valid["engagement_rate_pct"].median()), 4)},
        {"Metric": "Best Topic (Median Rate)", "Value": str(topic_kpis.iloc[0]["query"])},
        {"Metric": "Best Duration Format (Median Rate)", "Value": str(fmt_kpis[fmt_kpis["duration_format"] != "Zero/Unavailable (0s)"].iloc[0]["duration_format"])},
        {"Metric": "Best Posting Day (Median Rate)", "Value": str(day_kpis.iloc[0]["weekday_name"])},
        {"Metric": "Best Posting Hour UTC (>=15 posts)", "Value": f"{int(hour_kpis[hour_kpis['valid_rate_posts'] >= 15].iloc[0]['publish_hour']):02d}:00 UTC"},
    ])

    with pd.ExcelWriter(reports_dir / "insights_summary.xlsx", engine="openpyxl") as writer:
        kpi_overview.to_excel(writer, sheet_name="Executive_KPIs", index=False)
        topic_kpis.to_excel(writer, sheet_name="Topic_Ranking", index=False)
        cat_kpis.to_excel(writer, sheet_name="Category_Ranking", index=False)
        fmt_kpis.to_excel(writer, sheet_name="Format_Ranking", index=False)
        day_kpis.to_excel(writer, sheet_name="Day_of_Week_Ranking", index=False)
        hour_kpis.to_excel(writer, sheet_name="Hour_UTC_Ranking", index=False)
        audit_10.to_excel(writer, sheet_name="10_Post_Verification", index=False)

    best_day = day_kpis.iloc[0]
    best_hr = hour_kpis[hour_kpis["valid_rate_posts"] >= 15].iloc[0]
    best_cat = cat_kpis[cat_kpis["total_posts"] >= 10].iloc[0]
    best_fmt = fmt_kpis[fmt_kpis["duration_format"] != "Zero/Unavailable (0s)"].iloc[0]

    md_text = f"""# SocialPulse — Insights Summary Report (Sports & Entertainment)

## 1. Dataset Scope & Cleaning Summary
- **Raw Dataset**: `3,951` YouTube posts (`data/raw/data.csv`, preserved unchanged).
- **Domain Cleaning**: Filtered to **Sports & Entertainment** (`sports`, `music`, `gaming`, `movies`), excluding `2,195` non-domain rows (`news`, `technology`, `education`, `AI`) -> **`1,756` clean Sports & Entertainment posts** (`1,742` valid-rate posts).
- **Edge Cases Flagged**: `{audit['zero_view_flagged']}` zero-view posts (rate set to `NULL`), `{audit['ratio_anomaly_flagged']}` ratio anomalies (`like > view`), `{audit['zero_duration_flagged']}` zero-duration livestreams, and `{audit['viral_outlier_iqr_flagged']}` viral IQR outliers.

## 2. Documented KPI Formula
- `Total Engagement = Likes + Comments`
- `Engagement Rate (%) = ((Likes + Comments) / Views) * 100` (with `NULL` when `Views = 0`)
- **Total Views**: `{int(cleaned_df['view_count'].sum()):,}`
- **Total Engagement**: `{int(cleaned_df['total_engagement'].sum()):,}`
- **Weighted Engagement Rate**: `{round((cleaned_df['total_engagement'].sum() / cleaned_df['view_count'].sum()) * 100, 4)}%`
- **Median Post Engagement Rate**: `{round(float(valid['engagement_rate_pct'].median()), 4)}%`

## 3. Key Findings (Rubric Criteria)
1. **Top Topics**: **`{topic_kpis.iloc[0]['query']}`** leads median engagement rate (**{topic_kpis.iloc[0]['median_post_eng_rate_pct']:.2f}%**), while **`sports`** leads total engagement volume (**{int(topic_kpis.loc[topic_kpis['query']=='sports', 'total_engagement'].iloc[0]):,}** interactions).
2. **Top Content Category (>=10 posts)**: **`{best_cat['category_name']}`** (**{best_cat['median_post_eng_rate_pct']:.2f}%** median engagement rate).
3. **Top Video Duration Format**: **`{best_fmt['duration_format']}`** leads median engagement rate (**{best_fmt['median_post_eng_rate_pct']:.2f}%**), while `Shorts (<=60s)` drives the largest total engagement volume.
4. **Best Posting Day**: **`{best_day['weekday_name']}`** (**{best_day['median_post_eng_rate_pct']:.2f}%** median rate, `n={int(best_day['valid_rate_posts'])}`).
5. **Best Posting Hour (UTC, >=15 posts)**: **`{int(best_hr['publish_hour']):02d}:00 UTC`** (**{best_hr['median_post_eng_rate_pct']:.2f}%** median rate, `n={int(best_hr['valid_rate_posts'])}`).

## 4. Exported Reports
- `reports/data_quality_report.xlsx` (5 worksheets)
- `reports/insights_summary.xlsx` (7 worksheets)
- `data/interim/ten_post_verification.csv` (10 audited Sports & Entertainment posts)
"""
    (reports_dir / "insights_summary.md").write_text(md_text, encoding="utf-8")
    return audit


if __name__ == "__main__":
    res = run_all()
    for k, v in res.items():
        print(f"{k}: {v}")
