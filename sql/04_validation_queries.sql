-- ============================================================================
-- SocialPulse: Oracle SQL Data & KPI Validation Queries
-- Purpose: Reconcile Oracle SQL totals directly against Python & Power BI
-- ============================================================================

-- 1. Referential Integrity Check (Orphan Foreign Keys must all be 0)
SELECT 'Orphan Channel FK' AS check_name, COUNT(*) AS issue_count
FROM FACT_VIDEO_POSTS f LEFT JOIN DIM_CHANNEL c ON f.channel_id = c.channel_id WHERE c.channel_id IS NULL
UNION ALL
SELECT 'Orphan Topic FK', COUNT(*)
FROM FACT_VIDEO_POSTS f LEFT JOIN DIM_TOPIC t ON f.topic_id = t.topic_id WHERE t.topic_id IS NULL
UNION ALL
SELECT 'Orphan Category FK', COUNT(*)
FROM FACT_VIDEO_POSTS f LEFT JOIN DIM_CATEGORY c ON f.category_id = c.category_id WHERE c.category_id IS NULL
UNION ALL
SELECT 'Orphan Date FK', COUNT(*)
FROM FACT_VIDEO_POSTS f LEFT JOIN DIM_DATE d ON f.date_key = d.date_key WHERE d.date_key IS NULL;

-- 2. Edge-Case Flag Reconciliation
SELECT
    COUNT(*) AS total_posts,
    SUM(is_zero_view_flag) AS zero_view_posts,
    SUM(is_zero_duration_flag) AS zero_duration_posts,
    SUM(is_ratio_anomaly_flag) AS ratio_anomaly_posts,
    SUM(is_valid_for_rate_flag) AS valid_rate_posts,
    SUM(is_viral_outlier_flag) AS viral_iqr_outliers
FROM FACT_VIDEO_POSTS;

-- 3. Global Totals & Weighted Engagement Rate Check
SELECT
    SUM(view_count) AS total_views,
    SUM(like_count) AS total_likes,
    SUM(comment_count) AS total_comments,
    SUM(total_engagement) AS total_engagement,
    ROUND((SUM(total_engagement) / NULLIF(SUM(view_count), 0)) * 100, 6) AS weighted_eng_rate_pct
FROM FACT_VIDEO_POSTS;

-- 4. Null Engagement Rate Check on Zero-View Rows (Must equal zero_view_posts)
SELECT COUNT(*) AS zero_view_null_rate_count
FROM FACT_VIDEO_POSTS
WHERE view_count = 0 AND engagement_rate_pct IS NULL;
