"""SocialPulse — Sports & Entertainment Engagement Dashboard (18 Interactive Graphs).

Strictly scoped to the problem statement domain: Sports & Entertainment
(topics: sports, music, gaming, movies — 1,756 YouTube posts).
Other raw benchmark topics (news, technology, education, AI) are excluded here
while keeping data/raw/data.csv untouched.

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

st.set_page_config(
    page_title="SocialPulse — Sports & Entertainment Engagement Dashboard",
    page_icon="📊",
    layout="wide",
)


@st.cache_data
def load_sports_entertainment():
    full_df = pd.read_csv(PROCESSED_CSV)
    se_df = full_df[full_df["domain_group"] == "Sports & Entertainment"].copy()
    return se_df


se_df = load_sports_entertainment()

# --- Sidebar Filters (Sports & Entertainment Only) ---
st.sidebar.title("Sports & Entertainment Filters")
selected_topics = st.sidebar.multiselect(
    "Topics (Problem Statement Scope)",
    options=sorted(se_df["query"].unique()),
    default=sorted(se_df["query"].unique()),
)
selected_formats = st.sidebar.multiselect(
    "Video Duration Format",
    options=sorted(se_df["duration_format"].unique()),
    default=sorted(se_df["duration_format"].unique()),
)
exclude_outliers = st.sidebar.checkbox("Exclude Viral Outliers (> 8.93M views)", value=False)

filtered = se_df[
    se_df["query"].isin(selected_topics) & se_df["duration_format"].isin(selected_formats)
].copy()
if exclude_outliers:
    filtered = filtered[filtered["is_viral_outlier_flag"] == 0]

valid = filtered[filtered["is_valid_for_rate_flag"] == 1].copy()

# --- Header ---
st.title("SocialPulse — Sports & Entertainment Engagement Dashboard")
st.caption("Scope: Sports, Music, Gaming & Movies (1,756 YouTube Posts) | Python • Oracle SQL • Power BI")

# --- Top KPI Row ---
total_posts = len(filtered)
total_views = int(filtered["view_count"].sum())
total_eng = int(filtered["total_engagement"].sum())
weighted_rate = (total_eng / total_views) * 100.0 if total_views > 0 else 0.0
median_rate = float(valid["engagement_rate_pct"].median()) if len(valid) > 0 else 0.0
zero_view_cnt = int(filtered["is_zero_view_flag"].sum())

k1, k2, k3, k4, k5 = st.columns(5)
k1.metric("Total Posts", f"{total_posts:,}")
k2.metric("Total Views", f"{total_views/1e9:.2f}B" if total_views >= 1e9 else f"{total_views/1e6:.2f}M")
k3.metric("Total Engagement", f"{total_eng/1e6:.2f}M", help="Likes + Comments")
k4.metric("Median Engagement Rate", f"{median_rate:.2f}%", help="((Likes + Comments) / Views) × 100")
k5.metric("Zero-View Posts Flagged", f"{zero_view_cnt}", help="Excluded safely from /0")

st.info(
    "**Documented Engagement Rate Formula:** `Engagement Rate (%) = ((Likes + Comments) / Views) × 100` — "
    f"Zero-view posts (`Views = 0`) are safely set to `NULL`. Overall Weighted Rate = **{weighted_rate:.2f}%**."
)

tab1, tab2, tab3, tab4 = st.tabs([
    "1. Executive Overview (5 Graphs)",
    "2. Content Types, Channels & Tags (6 Graphs)",
    "3. Best Posting Day & Hour (4 Graphs)",
    "4. 10-Post Audit & Edge Cases (3 Graphs)",
])

# ==============================================================================
# PAGE 1: EXECUTIVE OVERVIEW (5 GRAPHS)
# ==============================================================================
with tab1:
    c1, c2 = st.columns(2)
    with c1:
        t_rate = (
            valid.groupby("query", as_index=False)
            .agg(posts=("video_id", "count"), median_rate=("engagement_rate_pct", "median"))
            .sort_values("median_rate", ascending=True)
        )
        st.plotly_chart(
            px.bar(
                t_rate, x="median_rate", y="query", orientation="h",
                title="1. Median Engagement Rate (%) by Topic",
                text=t_rate["median_rate"].map(lambda x: f"{x:.2f}%"),
                color="query",
                hover_data=["posts"],
            ),
            use_container_width=True,
        )

    with c2:
        t_eng = (
            filtered.groupby("query", as_index=False)
            .agg(total_eng=("total_engagement", "sum"), posts=("video_id", "count"))
            .sort_values("total_eng", ascending=True)
        )
        st.plotly_chart(
            px.bar(
                t_eng, x="total_eng", y="query", orientation="h",
                title="2. Total Engagement (Likes + Comments) by Topic",
                text=t_eng["total_eng"].map(lambda x: f"{x/1e6:.1f}M"),
                color="query",
                hover_data=["posts"],
            ),
            use_container_width=True,
        )

    c3, c4 = st.columns(2)
    with c3:
        t_views = (
            filtered.groupby("query", as_index=False)
            .agg(median_views=("view_count", "median"), total_views=("view_count", "sum"))
            .sort_values("median_views", ascending=True)
        )
        st.plotly_chart(
            px.bar(
                t_views, x="median_views", y="query", orientation="h",
                title="3. Median Views per Post by Topic",
                text=t_views["median_views"].map(lambda x: f"{x/1e6:.2f}M" if x >= 1e6 else f"{x/1e3:.0f}K"),
                color_discrete_sequence=["#2E86AB"],
                hover_data=["total_views"],
            ),
            use_container_width=True,
        )

    with c4:
        st.plotly_chart(
            px.pie(
                names=["Likes", "Comments"],
                values=[int(filtered["like_count"].sum()), int(filtered["comment_count"].sum())],
                hole=0.55,
                title="4. Engagement Split: Likes vs. Comments",
                color_discrete_sequence=["#1F4E78", "#F18F01"],
            ),
            use_container_width=True,
        )

    m_posts = filtered.groupby("year_month", as_index=False).agg(posts=("video_id", "count"))
    m_rate = valid.groupby("year_month", as_index=False).agg(median_rate=("engagement_rate_pct", "median"))
    m_df = m_posts.merge(m_rate, on="year_month", how="left").query("posts >= 5").sort_values("year_month")
    fig_m = go.Figure()
    fig_m.add_bar(x=m_df["year_month"], y=m_df["posts"], name="Posts", marker_color="#CBD5E1")
    fig_m.add_scatter(x=m_df["year_month"], y=m_df["median_rate"], name="Median Eng. Rate (%)", yaxis="y2", line=dict(color="#C73E1D", width=2.5))
    fig_m.update_layout(
        title="5. Monthly Upload Volume & Median Engagement Rate Trend (Months >= 5 Posts)",
        yaxis=dict(title="Posts"),
        yaxis2=dict(title="Median Eng. Rate (%)", overlaying="y", side="right"),
    )
    st.plotly_chart(fig_m, use_container_width=True)

# ==============================================================================
# PAGE 2: CONTENT TYPES, CHANNELS & TAGS (6 GRAPHS)
# ==============================================================================
with tab2:
    c5, c6 = st.columns(2)
    with c5:
        cat_tbl = (
            valid.groupby("category_name", as_index=False)
            .agg(posts=("video_id", "count"), median_rate=("engagement_rate_pct", "median"), median_views=("view_count", "median"))
            .query("posts >= 10")
            .sort_values("median_rate", ascending=True)
        )
        st.plotly_chart(
            px.bar(
                cat_tbl, x="median_rate", y="category_name", orientation="h",
                title="6. Top Content Categories (>=10 Posts) by Engagement Rate",
                text=cat_tbl["median_rate"].map(lambda x: f"{x:.2f}%"),
                color_discrete_sequence=["#16A34A"],
                hover_data=["posts", "median_views"],
            ),
            use_container_width=True,
        )

    with c6:
        fmt_tbl = (
            valid[valid["duration_format"] != "Zero/Unavailable (0s)"]
            .groupby("duration_format", as_index=False)
            .agg(posts=("video_id", "count"), median_rate=("engagement_rate_pct", "median"), total_eng=("total_engagement", "sum"))
            .sort_values("median_rate", ascending=True)
        )
        st.plotly_chart(
            px.bar(
                fmt_tbl, x="median_rate", y="duration_format", orientation="h",
                title="7. Video Duration Formats Ranked by Engagement Rate",
                text=fmt_tbl["median_rate"].map(lambda x: f"{x:.2f}%"),
                color_discrete_sequence=["#F18F01"],
                hover_data=["posts", "total_eng"],
            ),
            use_container_width=True,
        )

    c7, c8 = st.columns(2)
    with c7:
        lc_fmt = (
            filtered[filtered["duration_format"] != "Zero/Unavailable (0s)"]
            .groupby("duration_format", as_index=False)
            .agg(Likes=("like_count", "sum"), Comments=("comment_count", "sum"))
        )
        lc_melt = lc_fmt.melt(id_vars="duration_format", var_name="Metric", value_name="Count")
        st.plotly_chart(
            px.bar(
                lc_melt, x="duration_format", y="Count", color="Metric", barmode="group",
                title="8. Total Likes vs. Comments by Video Duration Format",
                color_discrete_sequence=["#1F4E78", "#F18F01"],
            ),
            use_container_width=True,
        )

    with c8:
        ch_tbl = (
            valid.groupby("channel_title", as_index=False)
            .agg(videos=("video_id", "count"), total_eng=("total_engagement", "sum"), median_rate=("engagement_rate_pct", "median"))
            .query("videos >= 2")
            .sort_values("total_eng", ascending=False)
            .head(10)
            .iloc[::-1]
        )
        st.plotly_chart(
            px.bar(
                ch_tbl, x="total_eng", y="channel_title", orientation="h",
                title="9. Top 10 Channels (>=2 Videos) by Total Engagement",
                text=ch_tbl["total_eng"].map(lambda x: f"{x/1e6:.1f}M"),
                color_discrete_sequence=["#1F4E78"],
                hover_data=["videos", "median_rate"],
            ),
            use_container_width=True,
        )

    c9, c10 = st.columns(2)
    with c9:
        tag_counts = Counter(
            t.lower() for txt in filtered["description"].dropna().astype(str) for t in re.findall(r"#([A-Za-z0-9_]+)", txt)
        ).most_common(12)
        if tag_counts:
            tags_df = pd.DataFrame(tag_counts, columns=["hashtag", "count"]).iloc[::-1]
            tags_df["hashtag"] = "#" + tags_df["hashtag"]
            st.plotly_chart(
                px.bar(
                    tags_df, x="count", y="hashtag", orientation="h",
                    title="10. Top 12 Hashtags in Sports & Entertainment",
                    text="count", color_discrete_sequence=["#4B3F72"],
                ),
                use_container_width=True,
            )

    with c10:
        lang_tbl = filtered["base_language"].value_counts().head(8).reset_index()
        lang_tbl.columns = ["language", "posts"]
        st.plotly_chart(
            px.pie(
                lang_tbl, names="language", values="posts", hole=0.45,
                title="11. Top Languages in Sports & Entertainment Posts",
            ),
            use_container_width=True,
        )

    st.subheader("Top 10 Viral Posts (Sports & Entertainment)")
    st.dataframe(
        filtered.nlargest(10, "view_count")[
            ["video_id", "query", "category_name", "channel_title", "duration_format", "view_count", "like_count", "comment_count", "engagement_rate_pct"]
        ],
        use_container_width=True,
    )

# ==============================================================================
# PAGE 3: BEST POSTING DAY & HOUR (4 GRAPHS)
# ==============================================================================
with tab3:
    weekdays = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"]
    day_tbl = (
        valid.groupby("weekday_name", as_index=False)
        .agg(posts=("video_id", "count"), median_views=("view_count", "median"), median_rate=("engagement_rate_pct", "median"))
    )
    day_tbl["weekday_name"] = pd.Categorical(day_tbl["weekday_name"], categories=weekdays, ordered=True)
    day_tbl = day_tbl.sort_values("weekday_name")

    hour_tbl = (
        valid.groupby("publish_hour", as_index=False)
        .agg(posts=("video_id", "count"), median_views=("view_count", "median"), median_rate=("engagement_rate_pct", "median"))
        .sort_values("publish_hour")
    )

    best_day_row = day_tbl.sort_values("median_rate", ascending=False).iloc[0]
    stable_hours = hour_tbl[hour_tbl["posts"] >= 15] if len(hour_tbl[hour_tbl["posts"] >= 15]) > 0 else hour_tbl
    best_hr_row = stable_hours.sort_values("median_rate", ascending=False).iloc[0]

    b1, b2 = st.columns(2)
    b1.success(f"**Best Posting Day:** {best_day_row['weekday_name']} ({best_day_row['median_rate']:.2f}% median rate, {int(best_day_row['posts'])} posts)")
    b2.success(f"**Best Posting Hour (UTC):** {int(best_hr_row['publish_hour']):02d}:00 UTC ({best_hr_row['median_rate']:.2f}% median rate, {int(best_hr_row['posts'])} posts)")

    c11, c12 = st.columns(2)
    with c11:
        st.plotly_chart(
            px.bar(
                day_tbl, x="weekday_name", y="median_rate",
                title="12. Median Engagement Rate (%) by Day of Week",
                text=day_tbl["median_rate"].map(lambda x: f"{x:.2f}%"),
                color_discrete_sequence=["#1F4E78"],
                hover_data=["posts", "median_views"],
            ),
            use_container_width=True,
        )
    with c12:
        st.plotly_chart(
            px.bar(
                day_tbl, x="weekday_name", y="posts",
                title="13. Post Upload Volume by Day of Week",
                text="posts", color_discrete_sequence=["#2E86AB"],
            ),
            use_container_width=True,
        )

    st.plotly_chart(
        px.line(
            hour_tbl, x="publish_hour", y="median_rate", markers=True,
            title="14. Median Engagement Rate (%) by Hour of Day (UTC)",
            hover_data=["posts", "median_views"],
        ),
        use_container_width=True,
    )

    heat = (
        valid.pivot_table(index="weekday_name", columns="publish_hour", values="engagement_rate_pct", aggfunc="median")
        .reindex(index=weekdays, columns=list(range(24)))
    )
    st.plotly_chart(
        px.imshow(
            heat,
            title="15. Day of Week × Hour (UTC) Engagement Rate Heatmap",
            labels=dict(x="Publish Hour (UTC)", y="Weekday", color="Median Rate (%)"),
            color_continuous_scale="YlGnBu",
            aspect="auto",
        ),
        use_container_width=True,
    )

# ==============================================================================
# PAGE 4: 10-POST AUDIT & EDGE CASES (3 GRAPHS + TABLES)
# ==============================================================================
with tab4:
    c13, c14, c15 = st.columns(3)
    with c13:
        edge_chart_df = pd.DataFrame([
            {"Edge Case": "Zero Views", "Count": int(filtered["is_zero_view_flag"].sum())},
            {"Edge Case": "Ratio Anomaly (like>view)", "Count": int(filtered["is_ratio_anomaly_flag"].sum())},
            {"Edge Case": "Zero Duration (0s)", "Count": int(filtered["is_zero_duration_flag"].sum())},
            {"Edge Case": "Viral Outliers (>8.93M)", "Count": int(filtered["is_viral_outlier_flag"].sum())},
        ])
        st.plotly_chart(
            px.bar(
                edge_chart_df, x="Edge Case", y="Count", text="Count",
                title="16. Edge Cases Detected & Flagged",
                color="Edge Case",
            ),
            use_container_width=True,
        )

    with c14:
        all_mean = float(valid["view_count"].mean()) if len(valid) > 0 else 0.0
        non_viral_valid = valid[valid["is_viral_outlier_flag"] == 0]
        no_out_mean = float(non_viral_valid["view_count"].mean()) if len(non_viral_valid) > 0 else 0.0
        med_v = float(valid["view_count"].median()) if len(valid) > 0 else 0.0
        skew_df = pd.DataFrame([
            {"Metric": "Mean Views (With Viral)", "Views": all_mean},
            {"Metric": "Mean Views (No Viral)", "Views": no_out_mean},
            {"Metric": "Median Views (Typical)", "Views": med_v},
        ])
        st.plotly_chart(
            px.bar(
                skew_df, x="Metric", y="Views", text=skew_df["Views"].map(lambda x: f"{x/1e6:.2f}M"),
                title="17. Why Viral Outliers Skew Averages",
                color_discrete_sequence=["#C73E1D"],
            ),
            use_container_width=True,
        )

    with c15:
        tier_df = filtered["engagement_tier"].value_counts().reset_index()
        tier_df.columns = ["Tier", "Posts"]
        st.plotly_chart(
            px.bar(
                tier_df, x="Tier", y="Posts", text="Posts",
                title="18. Posts by Engagement Rate Tier",
                color="Tier",
            ),
            use_container_width=True,
        )

    st.subheader("Verify Engagement Rate for 10 Sample Sports & Entertainment Posts")
    st.caption("Formula checked on 10 diverse Sports, Music, Gaming & Movies posts (including 1 zero-view edge case): `((Likes + Comments) / Views) × 100`")
    ten_se = pd.concat([
        se_df[se_df["query"] == "sports"].sort_values("view_count", ascending=False).iloc[[0, 25]],
        se_df[se_df["query"] == "music"].sort_values("view_count", ascending=False).iloc[[0, 25]],
        se_df[se_df["query"] == "gaming"].sort_values("view_count", ascending=False).iloc[[0, 25]],
        se_df[se_df["query"] == "movies"].sort_values("view_count", ascending=False).iloc[[0, 10]],
        se_df[se_df["is_valid_for_rate_flag"] == 1].nlargest(1, "engagement_rate_pct"),
        se_df[se_df["is_zero_view_flag"] == 1].iloc[[0]],
    ], ignore_index=True)[
        ["video_id", "query", "category_name", "channel_title", "view_count", "like_count", "comment_count", "total_engagement", "engagement_rate_pct", "is_zero_view_flag"]
    ]
    ten_se["engagement_rate_pct"] = ten_se["engagement_rate_pct"].round(6)
    st.dataframe(ten_se, use_container_width=True)

    st.download_button(
        "Download Filtered Sports & Entertainment CSV",
        data=filtered.to_csv(index=False).encode("utf-8"),
        file_name="socialpulse_sports_entertainment.csv",
        mime="text/csv",
    )
