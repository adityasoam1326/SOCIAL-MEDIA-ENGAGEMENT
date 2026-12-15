"""SocialPulse — Simple, Beginner-Friendly 4-Page Engagement Dashboard.

Strictly aligned with the HCL Social Media Engagement Analysis rubric:
1. Executive Overview & Engagement Rate Formula
2. Top Content Types & Formats Ranked
3. Best Posting Day & Hour Analysis
4. 10-Post Verification & Edge-Case Data Quality Audit

Run with:
    streamlit run app.py
"""

from pathlib import Path
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

PROJECT_ROOT = Path(__file__).resolve().parent
PROCESSED_CSV = PROJECT_ROOT / "data" / "processed" / "socialpulse_cleaned.csv"
TEN_POST_CSV = PROJECT_ROOT / "data" / "interim" / "ten_post_verification.csv"

st.set_page_config(
    page_title="SocialPulse — Social Media Engagement Dashboard",
    page_icon="📊",
    layout="wide",
)


@st.cache_data
def load_data():
    df = pd.read_csv(PROCESSED_CSV)
    ten = pd.read_csv(TEN_POST_CSV)
    return df, ten


df, ten_df = load_data()

# --- Simple Sidebar Filters ---
st.sidebar.title("Dashboard Filters")
scope = st.sidebar.radio(
    "Topic Scope",
    ["Sports & Entertainment (1,756)", "All Topics (3,951)"],
    index=0,
)

base_df = df[df["domain_group"] == "Sports & Entertainment"].copy() if scope.startswith("Sports") else df.copy()

selected_topics = st.sidebar.multiselect(
    "Filter by Topic",
    options=sorted(base_df["query"].unique()),
    default=sorted(base_df["query"].unique()),
)
exclude_outliers = st.sidebar.checkbox("Exclude Viral Outliers (> 8.93M views)", value=False)

filtered = base_df[base_df["query"].isin(selected_topics)].copy()
if exclude_outliers:
    filtered = filtered[filtered["is_viral_outlier_flag"] == 0]

valid = filtered[filtered["is_valid_for_rate_flag"] == 1].copy()

# --- Header ---
st.title("SocialPulse — Social Media Engagement Dashboard")
st.caption("Domain: Sports & Entertainment (YouTube Dataset) | Python • Oracle SQL • Power BI")

# --- Top KPI Cards ---
total_posts = len(filtered)
total_views = int(filtered["view_count"].sum())
total_eng = int(filtered["total_engagement"].sum())
weighted_rate = (total_eng / total_views) * 100.0 if total_views > 0 else 0.0
median_rate = float(valid["engagement_rate_pct"].median()) if len(valid) > 0 else 0.0
zero_view_cnt = int(filtered["is_zero_view_flag"].sum())

k1, k2, k3, k4, k5 = st.columns(5)
k1.metric("Total Posts", f"{total_posts:,}")
k2.metric("Total Views", f"{total_views/1e9:.2f}B" if total_views >= 1e9 else f"{total_views/1e6:.2f}M")
k3.metric("Total Engagement", f"{total_eng/1e6:.2f}M", help="Total Likes + Total Comments")
k4.metric("Median Engagement Rate", f"{median_rate:.2f}%", help="(Likes + Comments) / Views × 100")
k5.metric("Zero-View Edge Cases", f"{zero_view_cnt}", help="Safely excluded from rate division")

st.info(
    "**Documented Engagement Rate Formula:** `Engagement Rate (%) = ((Likes + Comments) / Views) × 100`  "
    "— Zero-view posts (`Views = 0`) are safely assigned `NULL` so division by zero never occurs. "
    f"Overall Weighted Rate = **{weighted_rate:.2f}%**."
)

# --- 4 Clear Dashboard Pages ---
tab1, tab2, tab3, tab4 = st.tabs([
    "1. Executive Overview",
    "2. Top Content Types Ranked",
    "3. Best Posting Day & Hour",
    "4. 10-Post Audit & Edge Cases",
])

# PAGE 1: EXECUTIVE OVERVIEW
with tab1:
    c1, c2 = st.columns(2)
    with c1:
        topic_tbl = (
            valid.groupby("query", as_index=False)
            .agg(
                posts=("video_id", "count"),
                median_views=("view_count", "median"),
                total_engagement=("total_engagement", "sum"),
                median_eng_rate=("engagement_rate_pct", "median"),
            )
            .sort_values("median_eng_rate", ascending=True)
        )
        fig_topic = px.bar(
            topic_tbl, x="median_eng_rate", y="query", orientation="h",
            title="Topics Ranked by Median Engagement Rate (%)",
            labels={"median_eng_rate": "Median Engagement Rate (%)", "query": "Topic"},
            text=topic_tbl["median_eng_rate"].map(lambda x: f"{x:.2f}%"),
            color_discrete_sequence=["#1F4E78"],
            hover_data=["posts", "median_views", "total_engagement"],
        )
        st.plotly_chart(fig_topic, use_container_width=True)

    with c2:
        fig_pie = px.pie(
            names=["Likes", "Comments"],
            values=[int(filtered["like_count"].sum()), int(filtered["comment_count"].sum())],
            hole=0.55,
            title="Engagement Split: Likes vs. Comments",
            color_discrete_sequence=["#1F4E78", "#F18F01"],
        )
        st.plotly_chart(fig_pie, use_container_width=True)

    m_posts = filtered.groupby("year_month", as_index=False).agg(posts=("video_id", "count"))
    m_rate = valid.groupby("year_month", as_index=False).agg(median_rate=("engagement_rate_pct", "median"))
    m_df = m_posts.merge(m_rate, on="year_month", how="left").query("posts >= 5").sort_values("year_month")
    fig_m = go.Figure()
    fig_m.add_bar(x=m_df["year_month"], y=m_df["posts"], name="Posts", marker_color="#CBD5E1")
    fig_m.add_scatter(x=m_df["year_month"], y=m_df["median_rate"], name="Median Eng. Rate (%)", yaxis="y2", line=dict(color="#C73E1D", width=2.5))
    fig_m.update_layout(
        title="Monthly Posts & Median Engagement Rate Trend",
        yaxis=dict(title="Posts"),
        yaxis2=dict(title="Median Rate (%)", overlaying="y", side="right"),
    )
    st.plotly_chart(fig_m, use_container_width=True)

# PAGE 2: TOP CONTENT TYPES RANKED
with tab2:
    c3, c4 = st.columns(2)
    with c3:
        cat_tbl = (
            valid.groupby("category_name", as_index=False)
            .agg(
                posts=("video_id", "count"),
                median_views=("view_count", "median"),
                total_engagement=("total_engagement", "sum"),
                median_eng_rate=("engagement_rate_pct", "median"),
            )
            .query("posts >= 10")
            .sort_values("median_eng_rate", ascending=True)
        )
        fig_cat = px.bar(
            cat_tbl, x="median_eng_rate", y="category_name", orientation="h",
            title="Top Content Categories (>= 10 Posts) Ranked by Engagement Rate",
            labels={"median_eng_rate": "Median Eng. Rate (%)", "category_name": "Category"},
            text=cat_tbl["median_eng_rate"].map(lambda x: f"{x:.2f}%"),
            color_discrete_sequence=["#16A34A"],
            hover_data=["posts", "median_views"],
        )
        st.plotly_chart(fig_cat, use_container_width=True)

    with c4:
        fmt_tbl = (
            valid[valid["duration_format"] != "Zero/Unavailable (0s)"]
            .groupby("duration_format", as_index=False)
            .agg(
                posts=("video_id", "count"),
                median_views=("view_count", "median"),
                total_engagement=("total_engagement", "sum"),
                median_eng_rate=("engagement_rate_pct", "median"),
            )
            .sort_values("median_eng_rate", ascending=True)
        )
        fig_fmt = px.bar(
            fmt_tbl, x="median_eng_rate", y="duration_format", orientation="h",
            title="Video Duration Formats Ranked by Engagement Rate",
            labels={"median_eng_rate": "Median Eng. Rate (%)", "duration_format": "Duration Format"},
            text=fmt_tbl["median_eng_rate"].map(lambda x: f"{x:.2f}%"),
            color_discrete_sequence=["#F18F01"],
            hover_data=["posts", "total_engagement"],
        )
        st.plotly_chart(fig_fmt, use_container_width=True)

    st.subheader("Top 10 Viral Posts (Outlier Check)")
    top10 = filtered.nlargest(10, "view_count")[
        ["video_id", "query", "category_name", "channel_title", "duration_format", "view_count", "like_count", "comment_count", "engagement_rate_pct"]
    ]
    st.dataframe(top10, use_container_width=True)

# PAGE 3: BEST POSTING DAY & HOUR
with tab3:
    weekdays = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"]
    day_tbl = (
        valid.groupby("weekday_name", as_index=False)
        .agg(posts=("video_id", "count"), median_views=("view_count", "median"), median_eng_rate=("engagement_rate_pct", "median"))
    )
    day_tbl["weekday_name"] = pd.Categorical(day_tbl["weekday_name"], categories=weekdays, ordered=True)
    day_tbl = day_tbl.sort_values("weekday_name")

    hour_tbl = (
        valid.groupby("publish_hour", as_index=False)
        .agg(posts=("video_id", "count"), median_views=("view_count", "median"), median_eng_rate=("engagement_rate_pct", "median"))
        .sort_values("publish_hour")
    )

    best_day_row = day_tbl.sort_values("median_eng_rate", ascending=False).iloc[0]
    stable_hours = hour_tbl[hour_tbl["posts"] >= 15] if len(hour_tbl[hour_tbl["posts"] >= 15]) > 0 else hour_tbl
    best_hr_row = stable_hours.sort_values("median_eng_rate", ascending=False).iloc[0]

    b1, b2 = st.columns(2)
    b1.success(f"**Best Posting Day (Median Eng. Rate):** {best_day_row['weekday_name']} ({best_day_row['median_eng_rate']:.2f}%, {int(best_day_row['posts'])} posts)")
    b2.success(f"**Best Posting Hour (UTC):** {int(best_hr_row['publish_hour']):02d}:00 UTC ({best_hr_row['median_eng_rate']:.2f}%, {int(best_hr_row['posts'])} posts)")

    c5, c6 = st.columns(2)
    with c5:
        fig_day = px.bar(
            day_tbl, x="weekday_name", y="median_eng_rate",
            title="Median Engagement Rate (%) by Day of Week",
            labels={"weekday_name": "Day of Week", "median_eng_rate": "Median Eng. Rate (%)"},
            color_discrete_sequence=["#1F4E78"],
            hover_data=["posts", "median_views"],
        )
        st.plotly_chart(fig_day, use_container_width=True)
    with c6:
        fig_hr = px.line(
            hour_tbl, x="publish_hour", y="median_eng_rate", markers=True,
            title="Median Engagement Rate (%) by Hour of Day (UTC)",
            labels={"publish_hour": "Publish Hour (UTC)", "median_eng_rate": "Median Eng. Rate (%)"},
            hover_data=["posts", "median_views"],
        )
        st.plotly_chart(fig_hr, use_container_width=True)

    heat = (
        valid.pivot_table(index="weekday_name", columns="publish_hour", values="engagement_rate_pct", aggfunc="median")
        .reindex(index=weekdays, columns=list(range(24)))
    )
    fig_heat = px.imshow(
        heat,
        title="Day of Week × Hour (UTC) Engagement Rate Heatmap",
        labels=dict(x="Publish Hour (UTC)", y="Weekday", color="Median Rate (%)"),
        color_continuous_scale="YlGnBu",
        aspect="auto",
    )
    st.plotly_chart(fig_heat, use_container_width=True)

# PAGE 4: 10-POST AUDIT & EDGE CASES
with tab4:
    st.subheader("1. Edge Cases Handled (Data Quality Summary)")
    edge_tbl = pd.DataFrame([
        {
            "Edge Case": "Zero-View Posts (view_count = 0)",
            "Count in Selection": int(filtered["is_zero_view_flag"].sum()),
            "How Handled": "Flagged (`is_zero_view_flag = 1`); Engagement Rate set to NULL/NaN so division by zero never happens.",
        },
        {
            "Edge Case": "Zero-Duration / Live / Unavailable Posts (duration = 0s)",
            "Count in Selection": int(filtered["is_zero_duration_flag"].sum()),
            "How Handled": "Flagged (`is_zero_duration_flag = 1`); kept separately from Shorts/Standard/Long-Form.",
        },
        {
            "Edge Case": "Ratio Anomalies (like_count > view_count)",
            "Count in Selection": int(filtered["is_ratio_anomaly_flag"].sum()),
            "How Handled": "Flagged (`is_ratio_anomaly_flag = 1`); excluded from average engagement rate calculations.",
        },
        {
            "Edge Case": "Viral Outlier Posts (views > 8,925,727)",
            "Count in Selection": int(filtered["is_viral_outlier_flag"].sum()),
            "How Handled": "Flagged (`is_viral_outlier_flag = 1`); use sidebar checkbox to view metrics with or without viral outliers.",
        },
    ])
    st.table(edge_tbl)

    st.subheader("2. Verify Engagement Rate for 10 Sample Posts")
    st.caption("Checked manually, in Python, and in SQL: `((Likes + Comments) / Views) × 100`")
    st.dataframe(
        ten_df[["video_id", "query", "category_name", "channel_title", "view_count", "like_count", "comment_count", "total_engagement", "engagement_rate_rounded_6", "is_zero_view_flag"]],
        use_container_width=True,
    )

    st.subheader("3. Simple Key Insights Summary")
    st.markdown(
        """
        - **Top Content Types**: Among Sports & Entertainment topics, **Gaming** has the highest median engagement rate (**2.20%**), while **Sports** generates the highest total interactions (**128.20M**). By video format, **Standard (5–20 min)** videos achieve the highest median engagement rate (**1.47%**), while **Shorts (<=60s)** drive the largest total engagement volume (**81.68%** of all interactions).
        - **Best Posting Time**: Across the full dataset, **Thursday** (**1.36%** median rate) and **22:00 UTC** (**2.12%** median rate) achieve the strongest typical engagement rates.
        - **Why Cleaning & Medians Matter**: Excluding the `612` viral outliers drops Mean Views by **6.8×**, showing why Median is safer than Mean for everyday reporting, and flagging the `17` zero-view posts prevents formula errors.
        """
    )

    st.download_button(
        "Download Cleaned & Flagged CSV",
        data=filtered.to_csv(index=False).encode("utf-8"),
        file_name="socialpulse_cleaned_selection.csv",
        mime="text/csv",
    )
