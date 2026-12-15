"""SocialPulse — Basic, Beginner-Friendly Dashboard (7 Graphs).

Cleaned dataset: Sports & Entertainment (1,756 posts: sports, music, gaming, movies).
Includes 7 basic, easy-to-explain graphs, KPI cards, 10-post verification, and insights.

Run with:
    streamlit run app.py
"""

from pathlib import Path
import pandas as pd
import plotly.express as px
import streamlit as st

PROJECT_ROOT = Path(__file__).resolve().parent
PROCESSED_CSV = PROJECT_ROOT / "data" / "processed" / "socialpulse_cleaned.csv"
TEN_POST_CSV = PROJECT_ROOT / "data" / "interim" / "ten_post_verification.csv"

st.set_page_config(
    page_title="SocialPulse — Basic Sports & Entertainment Dashboard",
    page_icon="📊",
    layout="wide",
)


@st.cache_data
def load_data():
    return pd.read_csv(PROCESSED_CSV), pd.read_csv(TEN_POST_CSV)


df, ten_df = load_data()

# --- Basic Sidebar Filters ---
st.sidebar.title("Filters")
selected_topics = st.sidebar.multiselect(
    "Topic (Sports & Entertainment)",
    options=sorted(df["query"].unique()),
    default=sorted(df["query"].unique()),
)
exclude_outliers = st.sidebar.checkbox("Exclude Viral Outliers", value=False)

filtered = df[df["query"].isin(selected_topics)].copy()
if exclude_outliers:
    filtered = filtered[filtered["is_viral_outlier_flag"] == 0]

valid = filtered[filtered["is_valid_for_rate_flag"] == 1].copy()

# --- Title & KPI Cards ---
st.title("SocialPulse — Sports & Entertainment Engagement Dashboard")
st.caption("1,756 Cleaned Posts (Sports, Music, Gaming, Movies) | Python • Oracle SQL • Power BI")

total_posts = len(filtered)
total_views = int(filtered["view_count"].sum())
total_eng = int(filtered["total_engagement"].sum())
weighted_rate = (total_eng / total_views) * 100.0 if total_views > 0 else 0.0
median_rate = float(valid["engagement_rate_pct"].median()) if len(valid) > 0 else 0.0
zero_views = int(filtered["is_zero_view_flag"].sum())

c1, c2, c3, c4, c5 = st.columns(5)
c1.metric("Total Posts", f"{total_posts:,}")
c2.metric("Total Views", f"{total_views/1e9:.2f}B" if total_views >= 1e9 else f"{total_views/1e6:.2f}M")
c3.metric("Total Engagement", f"{total_eng/1e6:.2f}M", help="Likes + Comments")
c4.metric("Median Eng. Rate", f"{median_rate:.2f}%", help=f"Weighted: {weighted_rate:.2f}%")
c5.metric("Zero-View Posts", f"{zero_views}", help="Excluded safely from /0")

st.info("**Formula:** `Engagement Rate (%) = ((Likes + Comments) / Views) × 100` (Zero-view posts are set to NULL).")

tab1, tab2, tab3 = st.tabs([
    "1. Overview & Content Types (4 Graphs)",
    "2. Best Posting Day & Hour (2 Graphs)",
    "3. Edge Cases, 10-Post Audit & Insights (1 Graph)",
])

# TAB 1: 4 BASIC GRAPHS (Topics & Content Types)
with tab1:
    col1, col2 = st.columns(2)
    with col1:
        t_rate = valid.groupby("query", as_index=False).agg(median_rate=("engagement_rate_pct", "median")).sort_values("median_rate", ascending=True)
        st.plotly_chart(
            px.bar(t_rate, x="median_rate", y="query", orientation="h", title="1. Median Engagement Rate (%) by Topic",
                   text=t_rate["median_rate"].map(lambda x: f"{x:.2f}%"), color_discrete_sequence=["#1F4E78"]),
            use_container_width=True,
        )
    with col2:
        t_eng = filtered.groupby("query", as_index=False).agg(total_eng=("total_engagement", "sum")).sort_values("total_eng", ascending=True)
        st.plotly_chart(
            px.bar(t_eng, x="total_eng", y="query", orientation="h", title="2. Total Engagement (Likes + Comments) by Topic",
                   text=t_eng["total_eng"].map(lambda x: f"{x/1e6:.1f}M"), color_discrete_sequence=["#16A34A"]),
            use_container_width=True,
        )

    col3, col4 = st.columns(2)
    with col3:
        cat_tbl = (
            valid.groupby("category_name", as_index=False)
            .agg(posts=("video_id", "count"), median_rate=("engagement_rate_pct", "median"))
            .query("posts >= 10")
            .sort_values("median_rate", ascending=True)
        )
        st.plotly_chart(
            px.bar(cat_tbl, x="median_rate", y="category_name", orientation="h", title="3. Top Content Categories Ranked (Median Eng. Rate %)",
                   text=cat_tbl["median_rate"].map(lambda x: f"{x:.2f}%"), color_discrete_sequence=["#2E86AB"], hover_data=["posts"]),
            use_container_width=True,
        )
    with col4:
        fmt_tbl = (
            valid[valid["duration_format"] != "Zero/Unavailable (0s)"]
            .groupby("duration_format", as_index=False)
            .agg(posts=("video_id", "count"), median_rate=("engagement_rate_pct", "median"))
            .sort_values("median_rate", ascending=True)
        )
        st.plotly_chart(
            px.bar(fmt_tbl, x="median_rate", y="duration_format", orientation="h", title="4. Video Duration Formats Ranked (Median Eng. Rate %)",
                   text=fmt_tbl["median_rate"].map(lambda x: f"{x:.2f}%"), color_discrete_sequence=["#F18F01"], hover_data=["posts"]),
            use_container_width=True,
        )

# TAB 2: 2 BASIC GRAPHS (Best Day & Best Hour)
with tab2:
    weekdays = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"]
    day_tbl = valid.groupby("weekday_name", as_index=False).agg(posts=("video_id", "count"), median_rate=("engagement_rate_pct", "median"))
    day_tbl["weekday_name"] = pd.Categorical(day_tbl["weekday_name"], categories=weekdays, ordered=True)
    day_tbl = day_tbl.sort_values("weekday_name")

    hour_tbl = valid.groupby("publish_hour", as_index=False).agg(posts=("video_id", "count"), median_rate=("engagement_rate_pct", "median")).sort_values("publish_hour")
    best_day = day_tbl.sort_values("median_rate", ascending=False).iloc[0]
    stable_hr = hour_tbl[hour_tbl["posts"] >= 15] if len(hour_tbl[hour_tbl["posts"] >= 15]) > 0 else hour_tbl
    best_hr = stable_hr.sort_values("median_rate", ascending=False).iloc[0]

    b1, b2 = st.columns(2)
    b1.success(f"**Best Posting Day:** {best_day['weekday_name']} ({best_day['median_rate']:.2f}% median rate)")
    b2.success(f"**Best Posting Hour (UTC):** {int(best_hr['publish_hour']):02d}:00 UTC ({best_hr['median_rate']:.2f}% median rate)")

    col5, col6 = st.columns(2)
    with col5:
        st.plotly_chart(
            px.bar(day_tbl, x="weekday_name", y="median_rate", title="5. Median Engagement Rate (%) by Day of Week",
                   text=day_tbl["median_rate"].map(lambda x: f"{x:.2f}%"), color_discrete_sequence=["#1F4E78"], hover_data=["posts"]),
            use_container_width=True,
        )
    with col6:
        st.plotly_chart(
            px.line(hour_tbl, x="publish_hour", y="median_rate", markers=True, title="6. Median Engagement Rate (%) by Hour of Day (UTC)",
                    hover_data=["posts"]),
            use_container_width=True,
        )

# TAB 3: 1 BASIC GRAPH (Edge Cases) + 10-POST AUDIT + INSIGHTS
with tab3:
    edge_df = pd.DataFrame([
        {"Edge Case": "Zero Views", "Count": int(filtered["is_zero_view_flag"].sum())},
        {"Edge Case": "Ratio Anomaly (like>view)", "Count": int(filtered["is_ratio_anomaly_flag"].sum())},
        {"Edge Case": "Zero Duration (0s)", "Count": int(filtered["is_zero_duration_flag"].sum())},
        {"Edge Case": "Viral Outliers", "Count": int(filtered["is_viral_outlier_flag"].sum())},
    ])
    st.plotly_chart(
        px.bar(edge_df, x="Edge Case", y="Count", text="Count", title="7. Edge Cases Detected & Safely Flagged", color="Edge Case"),
        use_container_width=True,
    )

    st.subheader("Verify Engagement Rate for 10 Sample Posts")
    st.dataframe(ten_df, use_container_width=True)

    st.subheader("Key Insights Summary")
    st.markdown(
        f"""
        - **Top Topics**: **Gaming** leads median engagement rate, while **Sports** leads total interactions.
        - **Best Posting Time**: **{best_day['weekday_name']}** and **{int(best_hr['publish_hour']):02d}:00 UTC** show the highest typical engagement rates.
        - **Edge Cases Protected**: All **{zero_views}** zero-view posts are flagged with `NULL` engagement rate instead of crashing on `/ 0`, and viral outliers can be toggled cleanly.
        """
    )
    st.download_button("Download Cleaned Sports & Entertainment CSV", data=filtered.to_csv(index=False).encode("utf-8"), file_name="socialpulse_cleaned.csv", mime="text/csv")
