"""Reusable visual chart suite for SocialPulse.

Generates high-DPI Matplotlib/Seaborn figures (including a visual Star-Schema
ER diagram, topic/format rankings, day-hour heatmap, engagement tier shares,
top channels, hashtags, and correlation heatmap) directly from processed data.
"""

from collections import Counter
from pathlib import Path
import re
import matplotlib.patches as mpatches
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import seaborn as sns

PROJECT_ROOT = Path(__file__).resolve().parents[1]
PROCESSED_CSV = PROJECT_ROOT / "data" / "processed" / "socialpulse_cleaned.csv"
CHARTS_DIR = PROJECT_ROOT / "reports" / "charts"


def draw_star_schema_diagram(out_dir: Path = CHARTS_DIR) -> Path:
    """Render a clean visual Star-Schema ER diagram to reports/charts/00_star_schema_diagram.png."""
    fig, ax = plt.subplots(figsize=(12, 7))
    ax.set_xlim(0, 12)
    ax.set_ylim(0, 7.5)
    ax.axis("off")

    def box(x, y, w, h, title, lines, header_color="#1F4E78", fill_color="#F8FAFC"):
        rect = mpatches.FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0.08", linewidth=1.4, edgecolor=header_color, facecolor=fill_color)
        ax.add_patch(rect)
        hdr = mpatches.FancyBboxPatch((x, y + h - 0.45), w, 0.45, boxstyle="round,pad=0.08", linewidth=1.2, edgecolor=header_color, facecolor=header_color)
        ax.add_patch(hdr)
        ax.text(x + w / 2, y + h - 0.22, title, ha="center", va="center", color="white", fontsize=10, fontweight="bold")
        ax.text(x + 0.14, y + h - 0.62, "\n".join(lines), ha="left", va="top", color="#0F172A", fontsize=8.4, linespacing=1.35)

    # Central Fact Table
    box(
        4.1, 1.85, 3.8, 3.7,
        "FACT_VIDEO_POSTS (3,951 rows)",
        [
            "PK  video_id (VARCHAR2)",
            "FK  channel_id, topic_id, category_id, date_key",
            "---",
            "view_count, like_count, comment_count",
            "total_engagement, engagement_rate_pct",
            "duration_format, duration_seconds, tags_count",
            "publish_hour, title_sentiment, trending_score",
            "is_zero_view_flag, is_zero_duration_flag",
            "is_ratio_anomaly_flag, is_viral_outlier_flag",
        ],
        header_color="#0F172A",
        fill_color="#EFF6FF",
    )

    # Four Dimensions
    box(0.4, 4.9, 3.0, 1.8, "DIM_CHANNEL (2,474)", ["PK  channel_id", "UQ  channel_title"])
    box(8.6, 4.9, 3.0, 1.8, "DIM_TOPIC (8)", ["PK  topic_id", "UQ  query_name", "domain_group (Sports & Ent.)"])
    box(0.4, 0.7, 3.0, 1.9, "DIM_CATEGORY (16)", ["PK  category_id", "category_name"])
    box(8.6, 0.5, 3.0, 2.3, "DIM_DATE (758)", ["PK  date_key (YYYYMMDD)", "full_date, publish_year", "publish_month, year_month", "weekday_name, is_weekend"])

    # Relationship arrows (*:1)
    arrow_kw = dict(arrowstyle="-|>", lw=1.6, color="#2E86AB")
    ax.annotate("", xy=(3.48, 5.7), xytext=(4.05, 4.7), arrowprops=arrow_kw)
    ax.annotate("", xy=(8.52, 5.7), xytext=(7.95, 4.7), arrowprops=arrow_kw)
    ax.annotate("", xy=(3.48, 1.7), xytext=(4.05, 2.7), arrowprops=arrow_kw)
    ax.annotate("", xy=(8.52, 1.7), xytext=(7.95, 2.7), arrowprops=arrow_kw)

    ax.text(6.0, 7.15, "SocialPulse Star-Schema Architecture (Oracle SQL & Power BI)", ha="center", va="center", fontsize=13, fontweight="bold", color="#1F4E78")
    out_path = out_dir / "00_star_schema_diagram.png"
    plt.tight_layout()
    plt.savefig(out_path, dpi=150)
    plt.close()
    return out_path


def generate_all_charts(csv_path: Path = PROCESSED_CSV, out_dir: Path = CHARTS_DIR) -> list[Path]:
    """Generate and save all 9 visual PNG charts for SocialPulse."""
    out_dir.mkdir(parents=True, exist_ok=True)
    sns.set_theme(style="whitegrid", palette="colorblind")
    df = pd.read_csv(csv_path)
    valid = df[df["is_valid_for_rate_flag"] == 1].copy()
    generated: list[Path] = []

    # 00: Star-schema diagram
    generated.append(draw_star_schema_diagram(out_dir))

    # 07: Engagement Tiers & Top 10 Channels
    fig, axes = plt.subplots(1, 2, figsize=(14, 5.5))
    tier_order = ["Very High (>5%)", "High (2-5%)", "Moderate (0.5-2%)", "Low (<0.5%)", "Undefined (Zero Views)"]
    tier_ct = (pd.crosstab(df["domain_group"], df["engagement_tier"], normalize="index") * 100).reindex(columns=tier_order, fill_value=0)
    tier_ct.plot(kind="barh", stacked=True, ax=axes[0], colormap="viridis")
    axes[0].set_title("Engagement Tier Composition (%) by Domain")
    axes[0].set_xlabel("Share of Posts (%)")
    axes[0].set_ylabel("")
    axes[0].legend(loc="lower center", bbox_to_anchor=(0.5, -0.28), ncol=2, fontsize=8)

    top_ch = (
        valid.groupby("channel_title", as_index=False)
        .agg(videos=("video_id", "count"), total_eng=("total_engagement", "sum"))
        .query("videos >= 3")
        .sort_values("total_eng", ascending=False)
        .head(10)
        .iloc[::-1]
    )
    bars = axes[1].barh(top_ch["channel_title"], top_ch["total_eng"] / 1e6, color="#1F4E78")
    axes[1].set_title("Top 10 Channels (n >= 3 Videos) by Total Engagement (Millions)")
    axes[1].set_xlabel("Total Likes + Comments (Millions)")
    for bar in bars:
        w = bar.get_width()
        axes[1].text(w + 0.3, bar.get_y() + bar.get_height() / 2, f"{w:.1f}M", va="center", fontsize=8)

    plt.tight_layout()
    p7 = out_dir / "07_engagement_tiers_and_top_channels.png"
    plt.savefig(p7, dpi=150, bbox_inches="tight")
    plt.close()
    generated.append(p7)

    # 08: Top Hashtags & Weekday Volume vs Median Rate
    fig, axes = plt.subplots(1, 2, figsize=(14, 5.2))
    se_descs = df.loc[df["domain_group"] == "Sports & Entertainment", "description"].dropna().astype(str)
    tag_counts = Counter(t.lower() for text in se_descs for t in re.findall(r"#([A-Za-z0-9_]+)", text)).most_common(12)
    tags_df = pd.DataFrame(tag_counts, columns=["hashtag", "count"]).iloc[::-1]
    axes[0].barh(["#" + h for h in tags_df["hashtag"]], tags_df["count"], color="#4B3F72")
    axes[0].set_title("Top 12 Hashtags in Sports & Entertainment")
    axes[0].set_xlabel("Post Count")

    weekdays = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"]
    day_stats = (
        valid.groupby("weekday_name", as_index=False)
        .agg(posts=("video_id", "count"), med_rate=("engagement_rate_pct", "median"))
    )
    day_stats["weekday_name"] = pd.Categorical(day_stats["weekday_name"], categories=weekdays, ordered=True)
    day_stats = day_stats.sort_values("weekday_name")

    ax_bar = axes[1]
    ax_bar.bar(day_stats["weekday_name"], day_stats["posts"], color="#CBD5E1", label="Valid Post Volume")
    ax_bar.set_ylabel("Number of Posts", color="#475569")
    ax_bar.tick_params(axis="x", rotation=25)
    ax_line = ax_bar.twinx()
    ax_line.plot(day_stats["weekday_name"], day_stats["med_rate"], color="#C73E1D", marker="o", linewidth=2.3, label="Median Eng. Rate (%)")
    ax_line.set_ylabel("Median Engagement Rate (%)", color="#C73E1D")
    ax_bar.set_title("Weekday Upload Volume vs. Median Engagement Rate")

    plt.tight_layout()
    p8 = out_dir / "08_hashtags_and_weekday_volume.png"
    plt.savefig(p8, dpi=150)
    plt.close()
    generated.append(p8)

    return generated


if __name__ == "__main__":
    paths = generate_all_charts()
    for p in paths:
        print("Generated chart:", p)
