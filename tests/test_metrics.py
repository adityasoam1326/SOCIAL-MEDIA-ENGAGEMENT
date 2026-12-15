"""Unit tests for KPI formulas, zero-denominator safety, and SQL reconciliation."""

from pathlib import Path
import math
import sys
import pandas as pd

PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from src.feature_engineering import safe_rate_pct, add_engagement_kpis
from src.validation import run_relational_reconciliation


def test_safe_rate_pct_handles_zero_and_negative():
    assert math.isnan(safe_rate_pct(100, 0))
    assert math.isnan(safe_rate_pct(100, -5))
    assert round(safe_rate_pct(250, 10000), 4) == 2.5


def test_add_engagement_kpis_edge_cases():
    sample = pd.DataFrame(
        [
            {"video_id": "v1", "view_count": 1000, "like_count": 40, "comment_count": 10},
            {"video_id": "v2", "view_count": 0, "like_count": 15, "comment_count": 2},
        ]
    )
    res = add_engagement_kpis(sample)
    assert res.loc[0, "total_engagement"] == 50
    assert round(res.loc[0, "engagement_rate_pct"], 4) == 5.0
    assert res.loc[1, "total_engagement"] == 17
    assert pd.isna(res.loc[1, "engagement_rate_pct"])
    assert res.loc[1, "engagement_tier"] == "Undefined (Zero Views)"


def test_ten_post_verification_file_matches_formula():
    audit_path = PROJECT_ROOT / "data" / "interim" / "ten_post_verification.csv"
    df = pd.read_csv(audit_path)
    assert len(df) == 10
    valid = df[df["view_count"] > 0]
    recomputed = ((valid["like_count"] + valid["comment_count"]) / valid["view_count"]) * 100.0
    assert (recomputed.round(6) - valid["engagement_rate_rounded_6"]).abs().max() < 1e-6
    zero_rows = df[df["view_count"] == 0]
    assert len(zero_rows) == 1
    assert pd.isna(zero_rows.iloc[0]["engagement_rate_pct"])


def test_relational_sql_reconciliation():
    result = run_relational_reconciliation()
    assert result["orphan_fk_count"] == 0
    assert result["totals_exact_match"] is True
    assert result["ten_post_count"] == 10
    assert result["ten_post_max_rate_diff"] == 0.0
