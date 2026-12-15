"""KPI calculation and feature engineering utilities for SocialPulse.

All engagement rate formulas safely guard against zero denominators and
preserve precision for cross-validation with Oracle SQL and Power BI.
"""

import numpy as np
import pandas as pd


def safe_rate_pct(numerator: float | int, denominator: float | int) -> float:
    """Compute (numerator / denominator) * 100 safely, returning NaN if denominator <= 0."""
    if pd.isna(numerator) or pd.isna(denominator) or denominator <= 0:
        return float("nan")
    return (float(numerator) / float(denominator)) * 100.0


def add_engagement_kpis(df: pd.DataFrame) -> pd.DataFrame:
    """Compute documented SocialPulse KPIs on a cleaned DataFrame.

    Adds:
    - ``total_engagement``: ``like_count + comment_count``
    - ``engagement_rate_pct``: ``((like_count + comment_count) / view_count) * 100``
      when ``view_count > 0``, else ``NaN``
    - ``like_view_ratio_pct``: ``(like_count / view_count) * 100`` when ``view_count > 0``, else ``NaN``
    - ``comment_view_ratio_pct``: ``(comment_count / view_count) * 100`` when ``view_count > 0``, else ``NaN``
    - ``engagement_tier``: categorical tier based on valid post engagement rate
    """
    out = df.copy()
    out["total_engagement"] = out["like_count"] + out["comment_count"]

    valid_views = out["view_count"] > 0
    out["engagement_rate_pct"] = np.where(
        valid_views,
        (out["total_engagement"] / out["view_count"].replace(0, np.nan)) * 100.0,
        np.nan,
    )
    out["like_view_ratio_pct"] = np.where(
        valid_views,
        (out["like_count"] / out["view_count"].replace(0, np.nan)) * 100.0,
        np.nan,
    )
    out["comment_view_ratio_pct"] = np.where(
        valid_views,
        (out["comment_count"] / out["view_count"].replace(0, np.nan)) * 100.0,
        np.nan,
    )

    out["engagement_tier"] = pd.cut(
        out["engagement_rate_pct"],
        bins=[-0.0001, 0.5, 2.0, 5.0, float("inf")],
        labels=["Low (<0.5%)", "Moderate (0.5-2%)", "High (2-5%)", "Very High (>5%)"],
    ).astype(object)
    out.loc[out["engagement_rate_pct"].isna(), "engagement_tier"] = "Undefined (Zero Views)"

    return out


def compute_group_kpis(df: pd.DataFrame, group_col: str) -> pd.DataFrame:
    """Compute group-level KPIs separating unweighted post rates from weighted rates."""
    valid = df[df["is_valid_for_rate_flag"] == 1].copy()

    grouped = (
        df.groupby(group_col, dropna=False)
        .agg(
            total_posts=("video_id", "count"),
            total_views=("view_count", "sum"),
            total_likes=("like_count", "sum"),
            total_comments=("comment_count", "sum"),
            total_engagement=("total_engagement", "sum"),
            mean_views=("view_count", "mean"),
            median_views=("view_count", "median"),
        )
        .reset_index()
    )

    valid_grouped = (
        valid.groupby(group_col, dropna=False)
        .agg(
            valid_rate_posts=("video_id", "count"),
            mean_post_eng_rate_pct=("engagement_rate_pct", "mean"),
            median_post_eng_rate_pct=("engagement_rate_pct", "median"),
        )
        .reset_index()
    )

    merged = grouped.merge(valid_grouped, on=group_col, how="left")
    merged["weighted_eng_rate_pct"] = np.where(
        merged["total_views"] > 0,
        (merged["total_engagement"] / merged["total_views"].replace(0, np.nan)) * 100.0,
        np.nan,
    )
    return merged
