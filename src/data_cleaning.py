"""Data cleaning and star-schema preparation utilities for SocialPulse.

All cleaning functions preserve raw data integrity by flagging anomalies
(zero views, zero duration, ratio anomalies, viral outliers) rather than
blindly deleting rows.
"""

from typing import Dict, Tuple
import numpy as np
import pandas as pd

YOUTUBE_CATEGORY_MAP: Dict[int, str] = {
    1: "Film & Animation",
    2: "Autos & Vehicles",
    10: "Music",
    15: "Pets & Animals",
    17: "Sports",
    19: "Travel & Events",
    20: "Gaming",
    22: "People & Blogs",
    23: "Comedy",
    24: "Entertainment",
    25: "News & Politics",
    26: "Howto & Style",
    27: "Education",
    28: "Science & Technology",
    29: "Nonprofits & Activism",
    30: "Movies",
}

SPORTS_ENTERTAINMENT_QUERIES = {"sports", "music", "gaming", "movies"}


def classify_duration_format(seconds: int | float) -> str:
    """Bucket video duration (seconds) into interpretable YouTube content formats."""
    if pd.isna(seconds) or seconds <= 0:
        return "Zero/Unavailable (0s)"
    if seconds <= 60:
        return "Shorts (<=60s)"
    if seconds <= 300:
        return "Short-Form (1-5 min)"
    if seconds <= 1200:
        return "Standard (5-20 min)"
    return "Long-Form (>20 min)"


def clean_social_data(
    raw_df: pd.DataFrame, domain_scope: str = "sports_entertainment"
) -> Tuple[pd.DataFrame, Dict[str, object]]:
    """Clean raw YouTube engagement data and return (cleaned_df, audit_metrics).

    Parameters
    ----------
    raw_df : pd.DataFrame
        Untouched DataFrame loaded from ``data/raw/data.csv``.
    domain_scope : str
        ``"sports_entertainment"`` (default) filters to Sports & Entertainment
        topics (sports, music, gaming, movies) per project requirements;
        ``"all"`` retains all 8 raw topics.

    Returns
    -------
    tuple[pd.DataFrame, dict]
        Cleaned DataFrame with standardized columns and edge-case flags, plus
        a dictionary recording exact before/after transformation counts.
    """
    df = raw_df.copy()
    audit: Dict[str, object] = {
        "raw_rows": int(len(df)),
        "raw_columns": int(df.shape[1]),
    }

    # 1. Deduplicate by video_id if any duplicates exist (keeping first occurrence)
    dup_count = int(df["video_id"].duplicated().sum())
    if dup_count > 0:
        df = df.drop_duplicates(subset=["video_id"], keep="first").reset_index(drop=True)
    audit["duplicate_video_ids_removed"] = dup_count

    # 2. Standardize query topic and apply problem-statement domain filter
    df["query"] = (
        df["query"]
        .astype(str)
        .str.strip()
        .apply(lambda q: "AI" if q.lower() == "ai" else q.lower())
    )
    df["domain_group"] = np.where(
        df["query"].isin(SPORTS_ENTERTAINMENT_QUERIES),
        "Sports & Entertainment",
        "Benchmark Topics",
    )
    if domain_scope == "sports_entertainment":
        before_scope = len(df)
        df = df[df["domain_group"] == "Sports & Entertainment"].reset_index(drop=True)
        audit["non_domain_rows_excluded"] = int(before_scope - len(df))
    else:
        audit["non_domain_rows_excluded"] = 0

    # 3. Clean text columns and preserve description missingness indicator
    df["has_description"] = (
        df["description"].notna() & (df["description"].astype(str).str.strip() != "")
    ).astype(int)
    audit["missing_descriptions_filled"] = int((df["has_description"] == 0).sum())
    df["description"] = df["description"].fillna("").astype(str).str.strip()

    for col in ["video_id", "title", "channel_title", "default_language"]:
        df[col] = df[col].astype(str).str.strip()

    # Normalize regional language tags (e.g., en-US -> en) while keeping original
    df["base_language"] = df["default_language"].str.split("-").str[0].str.lower()

    # Map YouTube numeric category_id to readable category_name
    df["category_id"] = pd.to_numeric(df["category_id"], errors="coerce").astype("Int64")
    df["category_name"] = df["category_id"].map(
        lambda cid: YOUTUBE_CATEGORY_MAP.get(int(cid), f"Other ({cid})")
        if pd.notna(cid)
        else "Unknown"
    )

    # 3. Parse published_at timestamp (UTC) and verify date/time parts
    df["published_at_utc"] = pd.to_datetime(df["published_at"], utc=True, errors="coerce")
    audit["invalid_timestamps"] = int(df["published_at_utc"].isna().sum())

    df["full_date"] = df["published_at_utc"].dt.date
    df["date_key"] = df["published_at_utc"].dt.strftime("%Y%m%d").astype(int)
    df["publish_year"] = df["published_at_utc"].dt.year.astype(int)
    df["publish_month"] = df["published_at_utc"].dt.month.astype(int)
    df["month_name"] = df["published_at_utc"].dt.strftime("%b")
    df["year_month"] = df["published_at_utc"].dt.strftime("%Y-%m")
    df["publish_day"] = df["published_at_utc"].dt.day.astype(int)
    df["publish_hour"] = df["published_at_utc"].dt.hour.astype(int)
    df["weekday_name"] = df["published_at_utc"].dt.day_name()
    df["weekday_num"] = df["published_at_utc"].dt.dayofweek + 1  # 1=Mon .. 7=Sun
    df["is_weekend"] = df["weekday_num"].isin([6, 7]).astype(int)

    # 4. Validate core numeric columns
    int_cols = [
        "view_count",
        "like_count",
        "comment_count",
        "duration_seconds",
        "tags_count",
        "title_length",
        "title_word_count",
        "emoji_count",
    ]
    for col in int_cols:
        df[col] = pd.to_numeric(df[col], errors="coerce").fillna(0).astype("int64")

    # 5. Edge-case flags (explicitly preserved, not blindly deleted)
    df["is_zero_view_flag"] = (df["view_count"] == 0).astype(int)
    df["is_zero_duration_flag"] = (df["duration_seconds"] == 0).astype(int)
    df["is_ratio_anomaly_flag"] = (
        (df["like_count"] > df["view_count"]) | (df["comment_count"] > df["view_count"])
    ).astype(int)
    df["is_valid_for_rate_flag"] = (
        (df["view_count"] > 0) & (df["is_ratio_anomaly_flag"] == 0)
    ).astype(int)

    # Viral outlier detection using IQR fence on positive-view posts
    positive_views = df.loc[df["view_count"] > 0, "view_count"]
    q1 = float(positive_views.quantile(0.25))
    q3 = float(positive_views.quantile(0.75))
    iqr = q3 - q1
    iqr_upper_fence = q3 + 1.5 * iqr
    p99_views = float(positive_views.quantile(0.99))

    df["is_viral_outlier_flag"] = (df["view_count"] > iqr_upper_fence).astype(int)
    df["is_top1pct_viral_flag"] = (df["view_count"] >= p99_views).astype(int)

    # Content format bucket from duration_seconds
    df["duration_format"] = df["duration_seconds"].apply(classify_duration_format)

    audit.update(
        {
            "cleaned_rows": int(len(df)),
            "cleaned_columns": int(df.shape[1]),
            "zero_view_flagged": int(df["is_zero_view_flag"].sum()),
            "zero_duration_flagged": int(df["is_zero_duration_flag"].sum()),
            "ratio_anomaly_flagged": int(df["is_ratio_anomaly_flag"].sum()),
            "valid_for_rate_rows": int(df["is_valid_for_rate_flag"].sum()),
            "iqr_upper_fence_views": round(iqr_upper_fence, 2),
            "viral_outlier_iqr_flagged": int(df["is_viral_outlier_flag"].sum()),
            "p99_views_threshold": round(p99_views, 2),
            "top1pct_viral_flagged": int(df["is_top1pct_viral_flag"].sum()),
        }
    )

    return df, audit


def build_star_schema_tables(cleaned_df: pd.DataFrame) -> Dict[str, pd.DataFrame]:
    """Split cleaned DataFrame into normalized star-schema dimension & fact tables."""
    df = cleaned_df.copy()

    # Dimension: Channel
    dim_channel = (
        df[["channel_title"]]
        .drop_duplicates()
        .sort_values("channel_title")
        .reset_index(drop=True)
    )
    dim_channel.insert(0, "channel_id", range(1, len(dim_channel) + 1))

    # Dimension: Topic (query + domain_group)
    dim_topic = (
        df[["query", "domain_group"]]
        .drop_duplicates()
        .sort_values(["domain_group", "query"])
        .reset_index(drop=True)
    )
    dim_topic.insert(0, "topic_id", range(1, len(dim_topic) + 1))
    dim_topic = dim_topic.rename(columns={"query": "query_name"})

    # Dimension: YouTube Category
    dim_category = (
        df[["category_id", "category_name"]]
        .drop_duplicates()
        .sort_values("category_id")
        .reset_index(drop=True)
    )

    # Dimension: Date
    dim_date = (
        df[
            [
                "date_key",
                "full_date",
                "publish_year",
                "publish_month",
                "month_name",
                "year_month",
                "publish_day",
                "weekday_name",
                "weekday_num",
                "is_weekend",
            ]
        ]
        .drop_duplicates(subset=["date_key"])
        .sort_values("date_key")
        .reset_index(drop=True)
    )

    # Attach foreign keys to fact table
    fact = df.merge(dim_channel, on="channel_title", how="left")
    fact = fact.merge(dim_topic, left_on=["query", "domain_group"], right_on=["query_name", "domain_group"], how="left")

    fact_cols = [
        "video_id",
        "channel_id",
        "topic_id",
        "category_id",
        "date_key",
        "published_at_utc",
        "publish_hour",
        "default_language",
        "base_language",
        "duration_format",
        "duration_seconds",
        "tags_count",
        "has_description",
        "view_count",
        "like_count",
        "comment_count",
        "total_engagement",
        "engagement_rate_pct",
        "like_view_ratio_pct",
        "comment_view_ratio_pct",
        "title_length",
        "title_word_count",
        "title_uppercase_ratio",
        "has_question_mark",
        "has_exclamation",
        "has_number",
        "emoji_count",
        "title_sentiment",
        "trending_score",
        "is_zero_view_flag",
        "is_zero_duration_flag",
        "is_ratio_anomaly_flag",
        "is_valid_for_rate_flag",
        "is_viral_outlier_flag",
        "is_top1pct_viral_flag",
    ]
    fact_video_posts = fact[fact_cols].copy()

    return {
        "dim_channel": dim_channel,
        "dim_topic": dim_topic,
        "dim_category": dim_category,
        "dim_date": dim_date,
        "fact_video_posts": fact_video_posts,
    }
