"""Data loading and initial profiling utilities for SocialPulse.

This module provides beginner-friendly, reusable functions to load the untouched
raw YouTube dataset and generate structured inspection summaries without mutating
the original file.
"""

from pathlib import Path
from typing import Any, Dict, List
import pandas as pd

EXPECTED_COLUMNS: List[str] = [
    "video_id",
    "query",
    "title",
    "description",
    "channel_title",
    "published_at",
    "category_id",
    "default_language",
    "view_count",
    "like_count",
    "comment_count",
    "duration_seconds",
    "tags_count",
    "thumbnail_url",
    "title_length",
    "description_length",
    "title_word_count",
    "description_word_count",
    "title_uppercase_ratio",
    "has_question_mark",
    "has_exclamation",
    "has_number",
    "emoji_count",
    "publish_year",
    "publish_month",
    "publish_day",
    "publish_hour",
    "publish_weekday",
    "like_view_ratio",
    "comment_view_ratio",
    "trending_score",
    "title_sentiment",
]

DEFAULT_RAW_PATH = Path(__file__).resolve().parents[1] / "data" / "raw" / "data.csv"


def load_raw_data(filepath: Path | str = DEFAULT_RAW_PATH) -> pd.DataFrame:
    """Load the raw SocialPulse CSV file and validate its expected columns.

    Parameters
    ----------
    filepath : Path or str
        Path to the raw CSV dataset.

    Returns
    -------
    pd.DataFrame
        Loaded raw DataFrame (no rows dropped or modified).
    """
    path = Path(filepath)
    if not path.exists():
        raise FileNotFoundError(f"Raw dataset not found at: {path}")

    df = pd.read_csv(path)
    missing_cols = [c for c in EXPECTED_COLUMNS if c not in df.columns]
    if missing_cols:
        raise ValueError(f"Raw dataset is missing expected columns: {missing_cols}")

    return df


def summarize_missing_and_uniques(df: pd.DataFrame) -> pd.DataFrame:
    """Return a per-column audit table of dtypes, missing values, and unique counts."""
    total_rows = len(df)
    summary = pd.DataFrame(
        {
            "column": df.columns,
            "dtype": [str(df[c].dtype) for c in df.columns],
            "non_null_count": [int(df[c].notna().sum()) for c in df.columns],
            "missing_count": [int(df[c].isna().sum()) for c in df.columns],
            "missing_pct": [
                round((df[c].isna().sum() / total_rows) * 100, 2) if total_rows else 0.0
                for c in df.columns
            ],
            "unique_count": [int(df[c].nunique(dropna=True)) for c in df.columns],
        }
    )
    return summary


def summarize_edge_cases(df: pd.DataFrame) -> Dict[str, Any]:
    """Count key assignment edge cases in the raw dataset without modifying data."""
    return {
        "total_rows": int(len(df)),
        "total_columns": int(df.shape[1]),
        "exact_duplicate_rows": int(df.duplicated().sum()),
        "duplicate_video_ids": int(df["video_id"].duplicated().sum()),
        "zero_view_posts": int((df["view_count"] == 0).sum()),
        "negative_view_posts": int((df["view_count"] < 0).sum()),
        "zero_like_posts": int((df["like_count"] == 0).sum()),
        "zero_comment_posts": int((df["comment_count"] == 0).sum()),
        "zero_duration_posts": int((df["duration_seconds"] == 0).sum()),
        "like_greater_than_view_posts": int((df["like_count"] > df["view_count"]).sum()),
        "comment_greater_than_view_posts": int((df["comment_count"] > df["view_count"]).sum()),
        "null_descriptions": int(df["description"].isna().sum()),
        "sports_entertainment_rows": int(
            df["query"].isin(["sports", "music", "gaming", "movies"]).sum()
        ),
    }
