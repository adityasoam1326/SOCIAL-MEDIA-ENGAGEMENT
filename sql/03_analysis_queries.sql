-- ============================================================================
-- SocialPulse: Analytical Oracle SQL Queries (Basic -> Intermediate -> Advanced)
-- Includes: Joins, GROUP BY, HAVING, CTEs, CASE, RANK, DENSE_RANK, LAG,
--           Cumulative YTD Totals, 3-Month Moving Averages & NTILE(4) Quartiles
-- ============================================================================

-- ----------------------------------------------------------------------------
-- SECTION 1: BASIC SQL (SELECT, DISTINCT, WHERE, ORDER BY)
-- ----------------------------------------------------------------------------

-- Q1.1: List all distinct topic queries and domain groups
SELECT DISTINCT
    domain_group,
    query_name
FROM DIM_TOPIC
ORDER BY domain_group, query_name;

-- Q1.2: Inspect zero-view edge-case posts (engagement rate safely NULL)
SELECT
    f.video_id,
    t.query_name,
    c.category_name,
    f.view_count,
    f.like_count,
    f.comment_count,
    f.engagement_rate_pct
FROM FACT_VIDEO_POSTS f
INNER JOIN DIM_TOPIC t    ON f.topic_id = t.topic_id
INNER JOIN DIM_CATEGORY c ON f.category_id = c.category_id
WHERE f.is_zero_view_flag = 1
ORDER BY f.like_count DESC;

-- ----------------------------------------------------------------------------
-- SECTION 2: INTERMEDIATE SQL (JOINS, GROUP BY, HAVING, AGGREGATES)
-- ----------------------------------------------------------------------------

-- Q2.1: Executive KPI Summary (Single-Row Benchmark)
SELECT
    COUNT(DISTINCT video_id) AS total_posts,
    SUM(is_valid_for_rate_flag) AS valid_rate_posts,
    SUM(view_count) AS total_views,
    SUM(like_count) AS total_likes,
    SUM(comment_count) AS total_comments,
    SUM(total_engagement) AS total_engagement,
    ROUND(MEDIAN(view_count), 2) AS median_views,
    ROUND(MEDIAN(CASE WHEN is_valid_for_rate_flag = 1 THEN engagement_rate_pct END), 4) AS median_post_eng_rate_pct,
    ROUND((SUM(total_engagement) / NULLIF(SUM(view_count), 0)) * 100, 4) AS weighted_eng_rate_pct
FROM FACT_VIDEO_POSTS;

-- Q2.2: Compare Sports & Entertainment vs. Benchmark Topics
SELECT
    t.domain_group,
    COUNT(*) AS total_posts,
    SUM(f.view_count) AS total_views,
    ROUND(MEDIAN(f.view_count), 2) AS median_views,
    SUM(f.total_engagement) AS total_engagement,
    ROUND(AVG(CASE WHEN f.is_valid_for_rate_flag = 1 THEN f.engagement_rate_pct END), 4) AS mean_post_eng_rate_pct,
    ROUND(MEDIAN(CASE WHEN f.is_valid_for_rate_flag = 1 THEN f.engagement_rate_pct END), 4) AS median_post_eng_rate_pct,
    ROUND((SUM(f.total_engagement) / NULLIF(SUM(f.view_count), 0)) * 100, 4) AS weighted_eng_rate_pct
FROM FACT_VIDEO_POSTS f
INNER JOIN DIM_TOPIC t ON f.topic_id = t.topic_id
GROUP BY t.domain_group
ORDER BY median_post_eng_rate_pct DESC;

-- Q2.3: Rank Content Categories (HAVING COUNT(*) >= 15 prevents small-n bias)
SELECT
    c.category_name,
    COUNT(*) AS total_posts,
    ROUND(MEDIAN(f.view_count), 2) AS median_views,
    SUM(f.total_engagement) AS total_engagement,
    ROUND(MEDIAN(CASE WHEN f.is_valid_for_rate_flag = 1 THEN f.engagement_rate_pct END), 4) AS median_post_eng_rate_pct,
    ROUND((SUM(f.total_engagement) / NULLIF(SUM(f.view_count), 0)) * 100, 4) AS weighted_eng_rate_pct
FROM FACT_VIDEO_POSTS f
INNER JOIN DIM_CATEGORY c ON f.category_id = c.category_id
GROUP BY c.category_name
HAVING COUNT(*) >= 15
ORDER BY median_post_eng_rate_pct DESC NULLS LAST;

-- Q2.4: Best Posting Day of Week (Valid-Rate Posts)
SELECT
    d.weekday_num,
    d.weekday_name,
    COUNT(*) AS total_posts,
    ROUND(MEDIAN(f.view_count), 2) AS median_views,
    ROUND(MEDIAN(f.engagement_rate_pct), 4) AS median_post_eng_rate_pct,
    ROUND((SUM(f.total_engagement) / NULLIF(SUM(f.view_count), 0)) * 100, 4) AS weighted_eng_rate_pct
FROM FACT_VIDEO_POSTS f
INNER JOIN DIM_DATE d ON f.date_key = d.date_key
WHERE f.is_valid_for_rate_flag = 1
GROUP BY d.weekday_num, d.weekday_name
ORDER BY median_post_eng_rate_pct DESC;

-- Q2.5: Best Posting Hour UTC (Minimum 30 Posts per Hour)
SELECT
    f.publish_hour,
    COUNT(*) AS total_posts,
    ROUND(MEDIAN(f.view_count), 2) AS median_views,
    ROUND(MEDIAN(f.engagement_rate_pct), 4) AS median_post_eng_rate_pct
FROM FACT_VIDEO_POSTS f
WHERE f.is_valid_for_rate_flag = 1
GROUP BY f.publish_hour
HAVING COUNT(*) >= 30
ORDER BY median_post_eng_rate_pct DESC;

-- ----------------------------------------------------------------------------
-- SECTION 3: ADVANCED SQL (CTEs, CASE, RANK, DENSE_RANK, LAG, RUNNING TOTALS, NTILE)
-- ----------------------------------------------------------------------------

-- Q3.1: Rank Duration Content Formats using DENSE_RANK()
WITH format_stats AS (
    SELECT
        f.duration_format,
        COUNT(*) AS total_posts,
        ROUND(MEDIAN(f.view_count), 2) AS median_views,
        SUM(f.total_engagement) AS total_engagement,
        ROUND(MEDIAN(CASE WHEN f.is_valid_for_rate_flag = 1 THEN f.engagement_rate_pct END), 4) AS median_eng_rate_pct,
        ROUND((SUM(f.total_engagement) / NULLIF(SUM(f.view_count), 0)) * 100, 4) AS weighted_eng_rate_pct
    FROM FACT_VIDEO_POSTS f
    WHERE f.duration_format <> 'Zero/Unavailable (0s)'
    GROUP BY f.duration_format
)
SELECT
    DENSE_RANK() OVER (ORDER BY median_eng_rate_pct DESC) AS rate_rank,
    duration_format,
    total_posts,
    median_views,
    total_engagement,
    median_eng_rate_pct,
    weighted_eng_rate_pct
FROM format_stats
ORDER BY rate_rank;

-- Q3.2: Top 3 Most Viewed Videos per Sports & Entertainment Topic (DENSE_RANK + PARTITION BY)
WITH ranked_se AS (
    SELECT
        t.query_name,
        ch.channel_title,
        f.video_id,
        f.view_count,
        f.total_engagement,
        ROUND(f.engagement_rate_pct, 4) AS eng_rate_pct,
        DENSE_RANK() OVER (PARTITION BY t.query_name ORDER BY f.view_count DESC) AS view_rank
    FROM FACT_VIDEO_POSTS f
    INNER JOIN DIM_TOPIC t    ON f.topic_id = t.topic_id
    INNER JOIN DIM_CHANNEL ch ON f.channel_id = ch.channel_id
    WHERE t.domain_group = 'Sports & Entertainment'
)
SELECT *
FROM ranked_se
WHERE view_rank <= 3
ORDER BY query_name, view_rank;

-- Q3.3: Monthly Engagement with MoM Growth %, Cumulative YTD & 3-Month Moving Average
WITH monthly_kpi AS (
    SELECT
        d.publish_year,
        d.year_month,
        COUNT(*) AS total_posts,
        SUM(f.view_count) AS total_views,
        SUM(f.total_engagement) AS monthly_engagement
    FROM FACT_VIDEO_POSTS f
    INNER JOIN DIM_DATE d ON f.date_key = d.date_key
    GROUP BY d.publish_year, d.year_month
    HAVING COUNT(*) >= 10
)
SELECT
    publish_year,
    year_month,
    total_posts,
    total_views,
    monthly_engagement,
    LAG(monthly_engagement) OVER (ORDER BY year_month) AS prev_month_engagement,
    ROUND(
        ((monthly_engagement - LAG(monthly_engagement) OVER (ORDER BY year_month))
         / NULLIF(LAG(monthly_engagement) OVER (ORDER BY year_month), 0)) * 100,
        2
    ) AS mom_growth_pct,
    SUM(monthly_engagement) OVER (
        PARTITION BY publish_year
        ORDER BY year_month
        ROWS BETWEEN UNBOUNDED PRECEDING AND CURRENT ROW
    ) AS ytd_cumulative_engagement,
    ROUND(
        AVG(monthly_engagement) OVER (
            ORDER BY year_month
            ROWS BETWEEN 2 PRECEDING AND CURRENT ROW
        ),
        2
    ) AS rolling_3m_avg_engagement
FROM monthly_kpi
ORDER BY year_month;

-- Q3.4: Engagement Tier Share % per Domain using CASE & Window Aggregate
WITH tiered AS (
    SELECT
        t.domain_group,
        CASE
            WHEN f.is_zero_view_flag = 1 THEN 'Undefined (Zero Views)'
            WHEN f.engagement_rate_pct < 0.5 THEN 'Low (<0.5%)'
            WHEN f.engagement_rate_pct < 2.0 THEN 'Moderate (0.5-2%)'
            WHEN f.engagement_rate_pct <= 5.0 THEN 'High (2-5%)'
            ELSE 'Very High (>5%)'
        END AS engagement_tier
    FROM FACT_VIDEO_POSTS f
    INNER JOIN DIM_TOPIC t ON f.topic_id = t.topic_id
)
SELECT
    domain_group,
    engagement_tier,
    COUNT(*) AS post_count,
    ROUND(
        COUNT(*) * 100.0 / NULLIF(SUM(COUNT(*)) OVER (PARTITION BY domain_group), 0),
        2
    ) AS pct_within_domain
FROM tiered
GROUP BY domain_group, engagement_tier
ORDER BY domain_group, post_count DESC;

-- Q3.5: Channel Engagement Quartiles using NTILE(4) & ROW_NUMBER() (Min 3 Videos)
WITH channel_perf AS (
    SELECT
        ch.channel_title,
        COUNT(*) AS video_count,
        SUM(f.view_count) AS total_views,
        SUM(f.total_engagement) AS total_engagement,
        ROUND(MEDIAN(CASE WHEN f.is_valid_for_rate_flag = 1 THEN f.engagement_rate_pct END), 4) AS median_eng_rate_pct
    FROM FACT_VIDEO_POSTS f
    INNER JOIN DIM_CHANNEL ch ON f.channel_id = ch.channel_id
    GROUP BY ch.channel_title
    HAVING COUNT(*) >= 3
)
SELECT
    channel_title,
    video_count,
    total_views,
    total_engagement,
    median_eng_rate_pct,
    NTILE(4) OVER (ORDER BY total_engagement DESC) AS engagement_quartile,
    ROW_NUMBER() OVER (ORDER BY total_engagement DESC) AS overall_rank
FROM channel_perf
ORDER BY overall_rank
FETCH FIRST 20 ROWS ONLY;

-- Q3.6: 10-Post Engagement Rate Verification Query (Reconciles with Python & Power BI)
SELECT
    f.video_id,
    t.query_name,
    c.category_name,
    f.view_count,
    f.like_count,
    f.comment_count,
    (f.like_count + f.comment_count) AS sql_total_engagement,
    ROUND(((f.like_count + f.comment_count) / NULLIF(f.view_count, 0)) * 100, 6) AS sql_eng_rate_pct,
    f.is_zero_view_flag
FROM FACT_VIDEO_POSTS f
INNER JOIN DIM_TOPIC t    ON f.topic_id = t.topic_id
INNER JOIN DIM_CATEGORY c ON f.category_id = c.category_id
WHERE f.video_id IN (
    '1-s-xpgT7EE', 'rNcMFBHikKc', '-uT14vLwn14', 'na6pHzMd0rY', 'KdXQIYc6xWY',
    'bU8emuzp2BI', 'NBSUkKSA1BI', 'ZJxmk3eFEL4', 'bB94kfyjO3w', 'vcARypELAqY'
)
ORDER BY f.view_count DESC;
