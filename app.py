"""All-in-One Interactive Streamlit Dashboard Report for SocialPulse.

Run with:
    streamlit run app.py
"""

from collections import Counter
from pathlib import Path
import re
import numpy as np
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

PROJECT_ROOT = Path(__file__).resolve().parent
PROCESSED_CSV = PROJECT_ROOT / "data" / "processed" / "socialpulse_cleaned.csv"
TEN_POST_CSV = PROJECT_ROOT / "data" / "interim" / "ten_post_verification.csv"

st.set_page_config(
    page_title="SocialPulse — All-in-One Engagement Dashboard Report",
    page_icon="📊",
    layout="wide",
)


@st.cache_data
def load_data():
    df = pd.read_csv(PROCESSED_CSV)
    ten = pd.read_csv(TEN_POST_CSV)
    return df, ten


df, ten_df = load_data()

# --- Sidebar Filters ---
st.sidebar.title("SocialPulse Filters")
domain_choice = st.sidebar.selectbox(
    "Domain Group",
    ["All Topics", "Sports & Entertainment", "Benchmark Topics"],
)
selected_topics = st.sidebar.multiselect(
    "Topic Queries",
    options=sorted(df["query"].unique()),
    default=sorted(df["query"].unique()),
)
selected_formats = st.sidebar.multiselect(
    "Duration Format",
    options=sorted(df["duration_format"].unique()),
    default=sorted(df["duration_format"].unique()),
)
exclude_outliers = st.sidebar.checkbox("Exclude Viral IQR Outliers (> 8.93M views)", value=False)
exclude_edge_cases = st.sidebar.checkbox("Exclude Zero-View & 0s Duration Edge Cases", value=False)

filtered = df[df["query"].isin(selected_topics) & df["duration_format"].isin(selected_formats)].copy()
if domain_choice != "All Topics":
    filtered = filtered[filtered["domain_group"] == domain_choice]
if exclude_outliers:
    filtered = filtered[filtered["is_viral_outlier_flag"] == 0]
if exclude_edge_cases:
    filtered = filtered[(filtered["is_zero_view_flag"] == 0) & (filtered["is_zero_duration_flag"] == 0)]

valid = filtered[filtered["is_valid_for_rate_flag"] == 1].copy()

# --- Header ---
st.title("SocialPulse — All-in-One Engagement & Content Intelligence Dashboard")
st.caption("HCL Data Analytics Project | Sports & Entertainment Focus | Python (Pandas, Plotly, Streamlit) • Oracle SQL • Power BI")

# --- Top KPI Row ---
total_posts = len(filtered)
total_views = int(filtered["view_count"].sum())
total_eng = int(filtered["total_engagement"].sum())
weighted_rate = (total_eng / total_views) * 100.0 if total_views > 0 else 0.0
median_rate = float(valid["engagement_rate_pct"].median()) if len(valid) > 0 else 0.0
median_views = float(filtered["view_count"].median()) if total_posts > 0 else 0.0

c1, c2, c3, c4, c5, c6 = st.columns(6)
c1.metric("Total Posts", f"{total_posts:,}")
c2.metric("Total Views", f"{total_views/1e9:.2f}B" if total_views >= 1e9 else f"{total_views/1e6:.2f}M")
c3.metric("Total Engagement", f"{total_eng/1e6:.2f}M")
c4.metric("Weighted Eng. Rate", f"{weighted_rate:.2f}%")
c5.metric("Median Post Rate", f"{median_rate:.2f}%")
c6.metric("Median Views", f"{median_views:,.0f}")

tab1, tab2, tab3, tab4, tab5 = st.tabs([
    "1. Executive Overview",
    "2. Sports & Ent. vs Benchmark",
    "3. Content Intelligence & 10-Post Audit",
    "4. Timing Heatmap & Data Quality",
    "5. SQL, DAX & Full Report",
])

with tab1:
    col_a, col_b = st.columns(2)
    with col_a:
        t_stats = (
            valid.groupby(["query", "domain_group"], as_index=False)
            .agg(median_rate=("engagement_rate_pct", "median"), posts=("video_id", "count"))
            .sort_values("median_rate", ascending=True)
        )
        fig_t = px.bar(
            t_stats, x="median_rate", y="query", color="domain_group", orientation="h",
            title="Median Post Engagement Rate (%) by Topic",
            labels={"median_rate": "Median Engagement Rate (%)", "query": "Topic"},
            color_discrete_map={"Sports & Entertainment": "#1F4E78", "Benchmark Topics": "#94A3B8"},
            hover_data=["posts"],
        )
        st.plotly_chart(fig_t, use_container_width=True)

    with col_b:
        m_stats = (
            filtered.groupby("year_month", as_index=False)
            .agg(posts=("video_id", "count"), total_eng=("total_engagement", "sum"))
        )
        m_val = valid.groupby("year_month", as_index=False).agg(median_rate=("engagement_rate_pct", "median"))
        m_all = m_stats.merge(m_val, on="year_month", how="left").query("posts >= 5").sort_values("year_month")
        fig_m = go.Figure()
        fig_m.add_bar(x=m_all["year_month"], y=m_all["posts"], name="Posts", marker_color="#CBD5E1")
        fig_m.add_scatter(x=m_all["year_month"], y=m_all["median_rate"], name="Median Rate (%)", yaxis="y2", line=dict(color="#C73E1D", width=2.5))
        fig_m.update_layout(
            title="Monthly Upload Volume & Median Engagement Rate",
            yaxis=dict(title="Posts"),
            yaxis2=dict(title="Median Rate (%)", overlaying="y", side="right"),
        )
        st.plotly_chart(fig_m, use_container_width=True)

    col_c, col_d = st.columns(2)
    with col_c:
        fig_pie = px.pie(
            names=["Likes", "Comments"],
            values=[int(filtered["like_count"].sum()), int(filtered["comment_count"].sum())],
            hole=0.55,
            title="Engagement Composition (Likes vs. Comments)",
            color_discrete_sequence=["#1F4E78", "#F18F01"],
        )
        st.plotly_chart(fig_pie, use_container_width=True)
    with col_d:
        tree_df = (
            filtered.groupby(["domain_group", "query", "duration_format"], as_index=False)
            .agg(total_eng=("total_engagement", "sum"), posts=("video_id", "count"))
        )
        fig_tree = px.treemap(
            tree_df, path=["domain_group", "query", "duration_format"], values="total_eng",
            title="Interactive Engagement Treemap (Click to Drill Down)",
            hover_data=["posts"],
            color="domain_group",
            color_discrete_map={"Sports & Entertainment": "#1F4E78", "Benchmark Topics": "#64748B"},
        )
        st.plotly_chart(fig_tree, use_container_width=True)

with tab2:
    col1, col2 = st.columns(2)
    with col1:
        mv_stats = (
            filtered.groupby(["query", "domain_group"], as_index=False)
            .agg(median_views=("view_count", "median"), total_eng=("total_engagement", "sum"))
            .sort_values("median_views", ascending=True)
        )
        fig_mv = px.bar(
            mv_stats, x="median_views", y="query", color="domain_group", orientation="h",
            title="Median Views per Video by Topic",
            color_discrete_map={"Sports & Entertainment": "#1F4E78", "Benchmark Topics": "#94A3B8"},
        )
        st.plotly_chart(fig_mv, use_container_width=True)

    with col2:
        ch_stats = (
            valid.groupby("channel_title", as_index=False)
            .agg(videos=("video_id", "count"), total_eng=("total_engagement", "sum"), median_rate=("engagement_rate_pct", "median"))
            .query("videos >= 2")
            .sort_values("total_eng", ascending=False)
            .head(10)
            .iloc[::-1]
        )
        fig_ch = px.bar(
            ch_stats, x="total_eng", y="channel_title", orientation="h",
            title="Top 10 Channels (>=2 Videos) by Total Engagement",
            hover_data=["videos", "median_rate"],
            color_discrete_sequence=["#2E86AB"],
        )
        st.plotly_chart(fig_ch, use_container_width=True)

    st.subheader("Views vs. Engagement Rate (Interactive Scatter — Log Scale)")
    if len(valid) > 0:
        scatter_sample = valid.sample(min(len(valid), 1200), random_state=42)
        fig_sc = px.scatter(
            scatter_sample, x="view_count", y="engagement_rate_pct",
            color="domain_group", size="total_engagement",
            hover_data=["video_id", "query", "channel_title", "duration_format"],
            log_x=True,
            title="Log Views vs. Engagement Rate (%) (Sample up to 1,200 Valid Posts)",
            color_discrete_map={"Sports & Entertainment": "#1F4E78", "Benchmark Topics": "#F18F01"},
        )
        st.plotly_chart(fig_sc, use_container_width=True)

    st.subheader("Top 3 Videos per Topic (DENSE_RANK Output)")
    ranked = filtered.copy()
    ranked["rank_in_topic"] = ranked.groupby("query")["view_count"].rank(method="dense", ascending=False).astype(int)
    top3_tbl = (
        ranked[ranked["rank_in_topic"] <= 3]
        .sort_values(["query", "rank_in_topic"])
        [["query", "rank_in_topic", "video_id", "channel_title", "view_count", "total_engagement", "engagement_rate_pct"]]
    )
    st.dataframe(top3_tbl, use_container_width=True)

with tab3:
    col_e, col_f = st.columns(2)
    with col_e:
        cat_stats = (
            valid.groupby("category_name", as_index=False)
            .agg(posts=("video_id", "count"), median_rate=("engagement_rate_pct", "median"))
            .query("posts >= 10")
            .sort_values("median_rate", ascending=True)
            .tail(10)
        )
        fig_cat = px.bar(
            cat_stats, x="median_rate", y="category_name", orientation="h",
            title="Top Content Categories (>=10 Posts) by Median Eng. Rate (%)",
            color_discrete_sequence=["#16A34A"],
            hover_data=["posts"],
        )
        st.plotly_chart(fig_cat, use_container_width=True)

    with col_f:
        fmt_stats = (
            valid[valid["duration_format"] != "Zero/Unavailable (0s)"]
            .groupby("duration_format", as_index=False)
            .agg(posts=("video_id", "count"), median_rate=("engagement_rate_pct", "median"), total_eng=("total_engagement", "sum"))
            .sort_values("median_rate", ascending=True)
        )
        fig_fmt = px.bar(
            fmt_stats, x="median_rate", y="duration_format", orientation="h",
            title="Duration Formats by Median Engagement Rate (%)",
            hover_data=["posts", "total_eng"],
            color_discrete_sequence=["#F18F01"],
        )
        st.plotly_chart(fig_fmt, use_container_width=True)

    st.subheader("Top 12 Hashtags in Filtered Descriptions")
    tag_counts = Counter(
        t.lower() for text in filtered["description"].dropna().astype(str) for t in re.findall(r"#([A-Za-z0-9_]+)", text)
    ).most_common(12)
    if tag_counts:
        tags_df = pd.DataFrame(tag_counts, columns=["hashtag", "count"]).iloc[::-1]
        tags_df["hashtag"] = "#" + tags_df["hashtag"]
        st.plotly_chart(px.bar(tags_df, x="count", y="hashtag", orientation="h", color_discrete_sequence=["#4B3F72"]), use_container_width=True)

    st.subheader("Mandatory 10-Post Engagement Rate Verification Audit")
    st.dataframe(ten_df, use_container_width=True)

with tab4:
    weekdays = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"]
    heat = (
        valid.pivot_table(index="weekday_name", columns="publish_hour", values="engagement_rate_pct", aggfunc="median")
        .reindex(index=weekdays, columns=list(range(24)))
    )
    fig_h = px.imshow(
        heat,
        labels=dict(x="Publish Hour (UTC)", y="Weekday", color="Median Eng. Rate (%)"),
        title="Publishing Day x UTC Hour Heatmap (Median Engagement Rate %)",
        color_continuous_scale="YlGnBu",
        aspect="auto",
    )
    st.plotly_chart(fig_h, use_container_width=True)

    col_w1, col_w2 = st.columns(2)
    with col_w1:
        day_df = valid.groupby("weekday_name", as_index=False).agg(posts=("video_id", "count"), median_rate=("engagement_rate_pct", "median"))
        day_df["weekday_name"] = pd.Categorical(day_df["weekday_name"], categories=weekdays, ordered=True)
        day_df = day_df.sort_values("weekday_name")
        st.plotly_chart(px.bar(day_df, x="weekday_name", y="median_rate", title="Best Posting Day (Median Eng. Rate %)", hover_data=["posts"]), use_container_width=True)
    with col_w2:
        hr_df = valid.groupby("publish_hour", as_index=False).agg(posts=("video_id", "count"), median_rate=("engagement_rate_pct", "median")).sort_values("publish_hour")
        st.plotly_chart(px.line(hr_df, x="publish_hour", y="median_rate", markers=True, title="Best Posting Hour UTC (Median Eng. Rate %)", hover_data=["posts"]), use_container_width=True)

    st.subheader("Edge-Case Audit Summary")
    audit_tbl = pd.DataFrame([
        {"Check": "Zero-View Posts (view_count == 0)", "Count": int(filtered["is_zero_view_flag"].sum()), "Handling": "Rate safely set to NULL/NaN"},
        {"Check": "Ratio Anomalies (like > view)", "Count": int(filtered["is_ratio_anomaly_flag"].sum()), "Handling": "Flagged (100% overlap with zero-view rows)"},
        {"Check": "Zero-Duration Posts (duration == 0s)", "Count": int(filtered["is_zero_duration_flag"].sum()), "Handling": "Flagged as livestreams / 24-7 radios"},
        {"Check": "Viral IQR Outliers (> 8.93M views)", "Count": int(filtered["is_viral_outlier_flag"].sum()), "Handling": "Flagged; toggle in sidebar"},
    ])
    st.table(audit_tbl)
    st.download_button(
        "Download Filtered Cleaned CSV",
        data=filtered.to_csv(index=False).encode("utf-8"),
        file_name="socialpulse_filtered.csv",
        mime="text/csv",
    )

with tab5:
    st.subheader("Executive Insights & Actionable Recommendations")
    st.markdown(
        """
        - **Viral Outlier Effect**: `612` IQR viral outliers (`> 8.93M` views) inflate Mean Views by **6.8x** (`1.22M` → `8.28M`), proving why **Median Views** (`640,542.5`) is the primary benchmark.
        - **Sports & Entertainment vs. Benchmark**: Sports & Entertainment achieves **2.77x higher median views** (`1,066,756` vs. `378,273`) and higher weighted engagement (`1.5455%` vs. `1.3303%`), led by **gaming** (`2.20%` median rate) and **sports** (`128.20M` total interactions).
        - **Format Strategy**: Pair **Shorts (`<=60s`)** for volume (`81.68%` of all engagement) with **Standard (`5–20 min`)** uploads for top per-view median rate (`1.47%`).
        - **Best Publishing Window (UTC)**: **Thursday** (`1.3604%`) and **22:00 UTC** (`2.1178%`, `n=122`). *(Observational association only — not causal proof.)*
        """
    )
    st.subheader("Oracle SQL Scripts & Power BI DAX Measures")
    sql_choice = st.selectbox("Select Script to View", ["sql/01_create_tables.sql", "sql/03_analysis_queries.sql", "sql/04_validation_queries.sql", "powerbi/dax_measures.dax"])
    st.code((PROJECT_ROOT / sql_choice).read_text(encoding="utf-8"), language="sql" if sql_choice.endswith(".sql") else "text")

    st.subheader("Cleaned Dataset Preview (Top 25 Rows)")
    st.dataframe(filtered[["video_id", "query", "category_name", "channel_title", "full_date", "duration_format", "view_count", "like_count", "comment_count", "engagement_rate_pct", "is_viral_outlier_flag"]].head(25), use_container_width=True)
