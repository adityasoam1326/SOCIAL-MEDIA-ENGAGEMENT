"""Cross-tool validation utilities for SocialPulse (Python vs. Relational SQL).

Loads the processed star-schema CSVs into an in-memory SQLite database to
verify relational joins, foreign-key integrity, KPI formulas, and 10-post
reconciliation against Python calculations. (Note: Oracle-specific syntax in
sql/*.sql such as MEDIAN(), NUMBER, VARCHAR2, and CREATE OR REPLACE VIEW
requires live Oracle Database execution for Oracle-dialect verification.)
"""

from pathlib import Path
import sqlite3
from typing import Dict
import pandas as pd

DEFAULT_PROCESSED_DIR = Path(__file__).resolve().parents[1] / "data" / "processed"
TEN_POST_IDS = (
    "1-s-xpgT7EE",
    "rNcMFBHikKc",
    "-uT14vLwn14",
    "na6pHzMd0rY",
    "KdXQIYc6xWY",
    "bU8emuzp2BI",
    "NBSUkKSA1BI",
    "ZJxmk3eFEL4",
    "bB94kfyjO3w",
    "vcARypELAqY",
)


def run_relational_reconciliation(processed_dir: Path = DEFAULT_PROCESSED_DIR) -> Dict[str, object]:
    """Load star-schema CSVs into SQLite and reconcile key totals against pandas."""
    tables = {
        name: pd.read_csv(processed_dir / f"{name}.csv")
        for name in ["dim_channel", "dim_topic", "dim_category", "dim_date", "fact_video_posts"]
    }
    master_df = pd.read_csv(processed_dir / "socialpulse_cleaned.csv")

    conn = sqlite3.connect(":memory:")
    try:
        for name, df in tables.items():
            df.to_sql(name.upper(), conn, if_exists="replace", index=False)

        # 1. Orphan foreign-key check
        orphan_sql = """
        SELECT
            (SELECT COUNT(*) FROM FACT_VIDEO_POSTS f LEFT JOIN DIM_CHANNEL c ON f.channel_id = c.channel_id WHERE c.channel_id IS NULL) +
            (SELECT COUNT(*) FROM FACT_VIDEO_POSTS f LEFT JOIN DIM_TOPIC t ON f.topic_id = t.topic_id WHERE t.topic_id IS NULL) +
            (SELECT COUNT(*) FROM FACT_VIDEO_POSTS f LEFT JOIN DIM_CATEGORY cat ON f.category_id = cat.category_id WHERE cat.category_id IS NULL) +
            (SELECT COUNT(*) FROM FACT_VIDEO_POSTS f LEFT JOIN DIM_DATE d ON f.date_key = d.date_key WHERE d.date_key IS NULL) AS orphan_total
        """
        orphan_total = int(pd.read_sql_query(orphan_sql, conn).iloc[0, 0])

        # 2. Global totals reconciliation
        totals_sql = """
        SELECT
            COUNT(*) AS total_posts,
            SUM(view_count) AS total_views,
            SUM(like_count) AS total_likes,
            SUM(comment_count) AS total_comments,
            SUM(total_engagement) AS total_engagement,
            ROUND((SUM(total_engagement) * 1.0 / NULLIF(SUM(view_count), 0)) * 100.0, 6) AS weighted_eng_rate_pct
        FROM FACT_VIDEO_POSTS
        """
        sql_totals = pd.read_sql_query(totals_sql, conn).iloc[0].to_dict()
        py_totals = {
            "total_posts": int(len(master_df)),
            "total_views": int(master_df["view_count"].sum()),
            "total_likes": int(master_df["like_count"].sum()),
            "total_comments": int(master_df["comment_count"].sum()),
            "total_engagement": int(master_df["total_engagement"].sum()),
            "weighted_eng_rate_pct": round(
                float(master_df["total_engagement"].sum() / master_df["view_count"].sum()) * 100.0, 6
            ),
        }

        # 3. 10-post reconciliation
        placeholders = ",".join("?" for _ in TEN_POST_IDS)
        ten_sql = f"""
        SELECT
            f.video_id,
            f.view_count,
            f.like_count,
            f.comment_count,
            (f.like_count + f.comment_count) AS sql_total_engagement,
            ROUND(((f.like_count + f.comment_count) * 1.0 / NULLIF(f.view_count, 0)) * 100.0, 6) AS sql_eng_rate_pct
        FROM FACT_VIDEO_POSTS f
        WHERE f.video_id IN ({placeholders})
        ORDER BY f.view_count DESC
        """
        sql_ten = pd.read_sql_query(ten_sql, conn, params=TEN_POST_IDS)
        py_ten = (
            master_df[master_df["video_id"].isin(TEN_POST_IDS)]
            .sort_values("view_count", ascending=False)[["video_id", "engagement_rate_pct"]]
            .copy()
        )
        py_ten["py_eng_rate_pct"] = py_ten["engagement_rate_pct"].round(6)
        merged_ten = sql_ten.merge(py_ten[["video_id", "py_eng_rate_pct"]], on="video_id", how="inner")
        ten_diff = (merged_ten["sql_eng_rate_pct"] - merged_ten["py_eng_rate_pct"]).abs().fillna(0).max()

        return {
            "orphan_fk_count": orphan_total,
            "sql_totals": {k: int(v) if k != "weighted_eng_rate_pct" else float(v) for k, v in sql_totals.items()},
            "python_totals": py_totals,
            "totals_exact_match": bool(
                sql_totals["total_views"] == py_totals["total_views"]
                and sql_totals["total_engagement"] == py_totals["total_engagement"]
                and abs(sql_totals["weighted_eng_rate_pct"] - py_totals["weighted_eng_rate_pct"]) < 1e-6
            ),
            "ten_post_count": int(len(merged_ten)),
            "ten_post_max_rate_diff": float(ten_diff),
        }
    finally:
        conn.close()


if __name__ == "__main__":
    result = run_relational_reconciliation()
    for k, v in result.items():
        print(f"{k}: {v}")
