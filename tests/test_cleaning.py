"""Unit tests for data loading, cleaning, edge-case flagging, and star schema."""

from pathlib import Path
import sys

PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from src.data_loader import load_raw_data, summarize_edge_cases
from src.data_cleaning import clean_social_data, classify_duration_format, build_star_schema_tables
from src.feature_engineering import add_engagement_kpis


def test_raw_data_integrity():
    df = load_raw_data()
    assert df.shape == (3951, 32)
    edge = summarize_edge_cases(df)
    assert edge["duplicate_video_ids"] == 0
    assert edge["zero_view_posts"] == 17
    assert edge["zero_duration_posts"] == 15
    assert edge["sports_entertainment_rows"] == 1756


def test_duration_format_buckets():
    assert classify_duration_format(0) == "Zero/Unavailable (0s)"
    assert classify_duration_format(45) == "Shorts (<=60s)"
    assert classify_duration_format(180) == "Short-Form (1-5 min)"
    assert classify_duration_format(600) == "Standard (5-20 min)"
    assert classify_duration_format(1800) == "Long-Form (>20 min)"


def test_cleaning_filters_to_sports_entertainment_and_flags_edge_cases():
    raw_df = load_raw_data()
    cleaned_df, audit = clean_social_data(raw_df, domain_scope="sports_entertainment")
    cleaned_df = add_engagement_kpis(cleaned_df)

    assert len(cleaned_df) == 1756
    assert audit["non_domain_rows_excluded"] == 2195
    assert audit["invalid_timestamps"] == 0
    assert (cleaned_df["domain_group"] == "Sports & Entertainment").all()
    assert set(cleaned_df["query"].unique()) == {"sports", "music", "gaming", "movies"}
    assert audit["zero_view_flagged"] >= 1
    assert audit["valid_for_rate_rows"] == len(cleaned_df) - audit["zero_view_flagged"]
    assert int(cleaned_df.loc[cleaned_df["is_zero_view_flag"] == 1, "engagement_rate_pct"].notna().sum()) == 0


def test_star_schema_has_no_orphan_keys():
    raw_df = load_raw_data()
    cleaned_df, _ = clean_social_data(raw_df, domain_scope="sports_entertainment")
    cleaned_df = add_engagement_kpis(cleaned_df)
    tables = build_star_schema_tables(cleaned_df)

    fact = tables["fact_video_posts"]
    assert len(fact) == 1756
    assert len(tables["dim_topic"]) == 4
    assert fact["channel_id"].isin(tables["dim_channel"]["channel_id"]).all()
    assert fact["topic_id"].isin(tables["dim_topic"]["topic_id"]).all()
    assert fact["category_id"].isin(tables["dim_category"]["category_id"]).all()
    assert fact["date_key"].isin(tables["dim_date"]["date_key"]).all()
