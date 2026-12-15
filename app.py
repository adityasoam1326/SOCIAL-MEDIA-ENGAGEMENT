"""SocialPulse — Natural, Beginner-Friendly Sports & Entertainment Dashboard (12 Graphs).

Cleaned Dataset: 1,756 Sports & Entertainment posts (sports, music, gaming, movies).
Layout: 4 clean tabs x 3 basic graphs each = 12 natural, easy-to-explain visuals.

Run with:
    streamlit run app.py
"""

from collections import Counter
from pathlib import Path
import re
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

PROJECT_ROOT = Path(__file__).resolve().parent
PROCESSED_CSV = PROJECT_ROOT / "data" / "processed" / "socialpulse_cleaned.csv"
TEN_POST_SE_CSV = PROJECT_ROOT / "data" / "interim" / "ten_post_verification_sports_ent.csv"
TEN_POST_CSV = PROJECT_ROOT / "data" / "interim" / "ten_post_verification.csv"

st.set_page_config(
    page_title="SocialPulse — Sports & Entertainment Dashboard",
    page_icon="📊",
    layout="wide",
)


@st.cache_data
def load_data():
    df = pd.read_csv(PROCESSED_CSV)
    ten_path = TEN_POST_SE_CSV if TEN_POST_SE_CSV.exists() else TEN_POST_CSV
    ten = pd.read_csv(ten_path)
    return df, ten


df, ten_df = load_data()

# --- Natural Sidebar Filters ---
st.sidebar.title("Dashboard Filters")
selected_topics = st.sidebar.multiselect(
    "Topics (Sports & Entertainment)",
    options=sorted(df["query"].unique()),
    default=sorted(df["query"].unique()),
)
selected_formats = st.sidebar.multiselect(
    "Duration Formats",
    options=sorted(df["duration_format"].unique()),
    default=sorted(df["duration_format"].unique()),
)
exclude_outliers = st.sidebar.checkbox("Exclude Viral Outliers (> 13.9M views)", value=False)

filtered = df[df["query"].isin(selected_topics) & df["duration_format"].isin(selected_formats)].copy()
if exclude_outliers:
    filtered = filtered[filtered["is_viral_outlier_flag"] == 0]

valid = filtered[filtered["is_valid_for_rate_flag"] == 1].copy()

# --- Header & KPI Cards ---
st.title("SocialPulse — Sports & Entertainment Engagement Dashboard")
st.caption("1,756 Cleaned YouTube Posts (Sports, Music, Gaming, Movies) | Python • Oracle SQL • Power BI")

total_posts = len(filtered)
total_views = int(filtered["view_count"].sum())
total_eng = int(filtered["total_engagement"].sum())
weighted_rate = (total_eng / total_views) * 100.0 if total_views > 0 else 0.0
median_rate = float(valid["engagement_rate_pct"].median()) if len(valid) > 0 else 0.0
zero_views = int(filtered["is_zero_view_flag"].sum())

k1, c2, k3, k4, k5 = st.columns(5)
k1.metric("Total Posts", f"{total_posts:,}")
c2.metric("Total Views", f"{total_views/1e9:.2f}B" if total_views >= 1e9 else f"{total_views/1e6:.2f}M")
k3.metric("Total Engagement", f"{total_eng/1e6:.2f}M", help="Likes + Comments")
k4.metric("Median Eng. Rate", f"{median_rate:.2f}%", help=f"Weighted Rate: {weighted_rate:.2f}%")
k5.metric("Zero-View Posts", f"{zero_views}", help="Flagged safely as NULL (no / 0 error)")

st.info("**Documented Engagement Rate Formula:** `Engagement Rate (%) = ((Likes + Comments) / Views) × 100` (Zero-view posts are set to `NULL`).")

tab1, tab2, tab3, tab4 = st.tabs([
    "1. Topic & Audience Overview",
    "2. Content Types & Top Channels",
    "3. Posting Time & Monthly Trends",
    "4. Edge Cases & 10-Post Audit",
])

# ==============================================================================
# TAB 1: TOPIC & AUDIENCE OVERVIEW (GRAPHS 1–3)
# ==============================================================================
with tab1:
    c1, c2 = st.columns(2)
    with c1:
        t_rate = valid.groupby("query", as_index=False).agg(median_rate=("engagement_rate_pct", "median")).sort_values("median_rate", ascending=True)
        st.plotly_chart(
            px.bar(t_rate, x="median_rate", y="query", orientation="h", title="1. Median Engagement Rate (%) by Topic",
                   text=t_rate["median_rate"].map(lambda x: f"{x:.2f}%"), color_discrete_sequence=["#1F4E78"]),
            use_container_width=True,
        )
        st.caption("Insight: Gaming achieves the highest typical interaction rate per view, while Music and Movies rely on high passive views.")
    with c2:
        t_eng = filtered.groupby("query", as_index=False).agg(total_eng=("total_engagement", "sum")).sort_values("total_eng", ascending=True)
        st.plotly_chart(
            px.bar(t_eng, x="total_eng", y="query", orientation="h", title="2. Total Engagement (Likes + Comments) by Topic",
                   text=t_eng["total_eng"].map(lambda x: f"{x/1e6:.1f}M"), color_discrete_sequence=["#16A34A"]),
            use_container_width=True,
        )
        st.caption("Insight: Sports generates the largest total engagement volume across all four verticals.")

    st.plotly_chart(
        px.pie(
            names=["Likes", "Comments"],
            values=[int(filtered["like_count"].sum()), int(filtered["comment_count"].sum())],
            hole=0.55,
            title="3. Audience Engagement Split: Likes vs. Comments",
            color_discrete_sequence=["#1F4E78", "#F18F01"],
        ),
        use_container_width=True,
    )
    st.caption("Insight: Likes account for ~98.7% of all visible audience interactions, while comments represent ~1.3%.")

# ==============================================================================
# TAB 2: CONTENT TYPES & TOP CHANNELS (GRAPHS 4–6)
# ==============================================================================
with tab2:
    c3, c4 = st.columns(2)
    with c3:
        cat_tbl = (
            valid.groupby("category_name", as_index=False)
            .agg(posts=("video_id", "count"), median_rate=("engagement_rate_pct", "median"))
            .query("posts >= 10")
            .sort_values("median_rate", ascending=True)
        )
        st.plotly_chart(
            px.bar(cat_tbl, x="median_rate", y="category_name", orientation="h", title="4. Top Content Categories Ranked (Median Eng. Rate %)",
                   text=cat_tbl["median_rate"].map(lambda x: f"{x:.2f}%"), color_discrete_sequence=["#2E86AB"], hover_data=["posts"]),
            use_container_width=True,
        )
    with c4:
        fmt_tbl = (
            valid[valid["duration_format"] != "Zero/Unavailable (0s)"]
            .groupby("duration_format", as_index=False)
            .agg(posts=("video_id", "count"), median_rate=("engagement_rate_pct", "median"), total_eng=("total_engagement", "sum"))
            .sort_values("median_rate", ascending=True)
        )
        st.plotly_chart(
            px.bar(fmt_tbl, x="median_rate", y="duration_format", orientation="h", title="5. Video Duration Formats Ranked (Median Eng. Rate %)",
                   text=fmt_tbl["median_rate"].map(lambda x: f"{x:.2f}%"), color_discrete_sequence=["#F18F01"], hover_data=["posts", "total_eng"]),
            use_container_width=True,
        )

    ch_tbl = (
        valid.groupby("channel_title", as_index=False)
        .agg(videos=("video_id", "count"), total_eng=("total_engagement", "sum"), median_rate=("engagement_rate_pct", "median"))
        .query("videos >= 2")
        .sort_values("total_eng", ascending=False)
        .head(10)
        .iloc[::-1]
    )
    st.plotly_chart(
        px.bar(ch_tbl, x="total_eng", y="channel_title", orientation="h", title="6. Top 10 Sports & Entertainment Channels (>=2 Videos) by Total Engagement",
               text=ch_tbl["total_eng"].map(lambda x: f"{x/1e6:.1f}M"), color_discrete_sequence=["#1F4E78"], hover_data=["videos", "median_rate"]),
        use_container_width=True,
    )

    st.subheader("Top 10 Most Viewed Viral Videos")
    st.dataframe(
        filtered.nlargest(10, "view_count")[["video_id", "query", "category_name", "channel_title", "duration_format", "view_count", "like_count", "comment_count", "engagement_rate_pct"]],
        use_container_width=True,
    )

# ==============================================================================
# TAB 3: POSTING TIME & MONTHLY TRENDS (GRAPHS 7–9)
# ==============================================================================
with tab3:
    weekdays = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"]
    day_tbl = valid.groupby("weekday_name", as_index=False).agg(posts=("video_id", "count"), median_rate=("engagement_rate_pct", "median"))
    day_tbl["weekday_name"] = pd.Categorical(day_tbl["weekday_name"], categories=weekdays, ordered=True)
    day_tbl = day_tbl.sort_values("weekday_name")

    hour_tbl = valid.groupby("publish_hour", as_index=False).agg(posts=("video_id", "count"), median_rate=("engagement_rate_pct", "median")).sort_values("publish_hour")
    best_day = day_tbl.sort_values("median_rate", ascending=False).iloc[0]
    stable_hr = hour_tbl[hour_tbl["posts"] >= 15] if len(hour_tbl[hour_tbl["posts"] >= 15]) > 0 else hour_tbl
    best_hr = stable_hr.sort_values("median_rate", ascending=False).iloc[0]

    b1, b2 = st.columns(2)
    b1.success(f"**Best Posting Day:** {best_day['weekday_name']} ({best_day['median_rate']:.2f}% median rate, {int(best_day['posts'])} posts)")
    b2.success(f"**Best Posting Hour (UTC):** {int(best_hr['publish_hour']):02d}:00 UTC ({best_hr['median_rate']:.2f}% median rate, {int(best_hr['posts'])} posts)")

    c5, c6 = st.columns(2)
    with c5:
        st.plotly_chart(
            px.bar(day_tbl, x="weekday_name", y="median_rate", title="7. Median Engagement Rate (%) by Day of Week",
                   text=day_tbl["median_rate"].map(lambda x: f"{x:.2f}%"), color_discrete_sequence=["#1F4E78"], hover_data=["posts"]),
            use_container_width=True,
        )
    with c6:
        st.plotly_chart(
            px.line(hour_tbl, x="publish_hour", y="median_rate", markers=True, title="8. Median Engagement Rate (%) by Hour of Day (UTC)",
                    hover_data=["posts"]),
            use_container_width=True,
        )

    m_posts = filtered.groupby("year_month", as_index=False).agg(posts=("video_id", "count"))
    m_rate = valid.groupby("year_month", as_index=False).agg(median_rate=("engagement_rate_pct", "median"))
    m_df = m_posts.merge(m_rate, on="year_month", how="left").query("posts >= 5").sort_values("year_month")
    fig_m = go.Figure()
    fig_m.add_bar(x=m_df["year_month"], y=m_df["posts"], name="Posts", marker_color="#CBD5E1")
    fig_m.add_scatter(x=m_df["year_month"], y=m_df["median_rate"], name="Median Eng. Rate (%)", yaxis="y2", line=dict(color="#C73E1D", width=2.5))
    fig_m.update_layout(
        title="9. Monthly Upload Volume & Median Engagement Rate Trend",
        yaxis=dict(title="Number of Posts"),
        yaxis2=dict(title="Median Eng. Rate (%)", overlaying="y", side="right"),
    )
    st.plotly_chart(fig_m, use_container_width=True)

# ==============================================================================
# TAB 4: EDGE CASES, VIRAL IMPACT & 10-POST AUDIT (GRAPHS 10–12)
# ==============================================================================
with tab4:
    c7, c8 = st.columns(2)
    with c7:
        edge_df = pd.DataFrame([
            {"Edge Case": "Zero Views", "Count": int(filtered["is_zero_view_flag"].sum())},
            {"Edge Case": "Ratio Anomaly (like>view)", "Count": int(filtered["is_ratio_anomaly_flag"].sum())},
            {"Edge Case": "Zero Duration (0s)", "Count": int(filtered["is_zero_duration_flag"].sum())},
            {"Edge Case": "Viral Outliers", "Count": int(filtered["is_viral_outlier_flag"].sum())},
        ])
        st.plotly_chart(
            px.bar(edge_df, x="Edge Case", y="Count", text="Count", title="10. Edge Cases Detected & Safely Flagged",
                   color_discrete_sequence=["#D97706"]),
            use_container_width=True,
        )

    with c8:
        non_viral = valid[valid["is_viral_outlier_flag"] == 0]
        skew_df = pd.DataFrame([
            {"Benchmark": "Mean Views (With Viral)", "Views": float(valid["view_count"].mean()) if len(valid) else 0.0},
            {"Benchmark": "Mean Views (No Viral)", "Views": float(non_viral["view_count"].mean()) if len(non_viral) else 0.0},
            {"Benchmark": "Median Views (Typical)", "Views": float(valid["view_count"].median()) if len(valid) else 0.0},
        ])
        st.plotly_chart(
            px.bar(skew_df, x="Benchmark", y="Views", text=skew_df["Views"].map(lambda x: f"{x/1e6:.2f}M"),
                   title="11. Why Viral Outliers Skew Mean Views", color_discrete_sequence=["#C73E1D"]),
            use_container_width=True,
        )

    tag_counts = Counter(
        t.lower() for txt in filtered["description"].dropna().astype(str) for t in re.findall(r"#([A-Za-z0-9_]+)", txt)
    ).most_common(10)
    if tag_counts:
        tags_df = pd.DataFrame(tag_counts, columns=["Hashtag", "Posts"]).iloc[::-1]
        tags_df["Hashtag"] = "#" + tags_df["Hashtag"]
        st.plotly_chart(
            px.bar(tags_df, x="Posts", y="Hashtag", orientation="h", text="Posts",
                   title="12. Top 10 Hashtags Used in Sports & Entertainment", color_discrete_sequence=["#4B3F72"]),
            use_container_width=True,
        )

    st.subheader("Verify Engagement Rate for 10 Sample Posts")
    st.dataframe(ten_df, use_container_width=True)

    st.subheader("Key Actionable Insights Summary")
    st.markdown(
        f"""
        - **Content Strategy**: Focus interactive calls-to-action on **Gaming** (`2.20%` median rate) and **Sports** (`128.20M` total interactions), and pair **Shorts (`<=60s`)** for rapid reach with longer videos for depth.
        - **Best Posting Schedule**: Test priority releases on **{best_day['weekday_name']}** around **{int(best_hr['publish_hour']):02d}:00 UTC**.
        - **Clean Metric Governance**: Always exclude zero-view records from `/ 0` division and report **Median** alongside Mean so viral outliers do not distort targets.
        """
    )
    st.download_button("Download Cleaned Sports & Entertainment CSV", data=filtered.to_csv(index=False).encode("utf-8"), file_name="socialpulse_cleaned.csv", mime="text/csv")
