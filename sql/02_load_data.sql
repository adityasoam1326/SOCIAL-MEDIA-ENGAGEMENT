-- ============================================================================
-- SocialPulse: Oracle Data Load Guide & Verification Script
-- ============================================================================
-- Load processed star-schema CSVs from data/processed/ in STRICT parent-before-child
-- order so foreign keys never fail:
--   1. data/processed/dim_channel.csv   -> DIM_CHANNEL
--   2. data/processed/dim_topic.csv     -> DIM_TOPIC
--   3. data/processed/dim_category.csv  -> DIM_CATEGORY
--   4. data/processed/dim_date.csv      -> DIM_DATE
--   5. data/processed/fact_video_posts.csv -> FACT_VIDEO_POSTS
--
-- Option A: Oracle SQL Developer GUI Import (Recommended for Beginners)
--   1. Right-click each table -> Import Data -> select corresponding CSV.
--   2. Set Encoding = UTF-8, Header = checked, Format = CSV.
--   3. For DIM_DATE.full_date use Date Format: YYYY-MM-DD
--   4. For FACT_VIDEO_POSTS.published_at_utc use Timestamp TZ Format:
--      YYYY-MM-DD HH24:MI:SS+TZH:TZM
--
-- Option B: SQL*Loader Control File Example (fact_video_posts.ctl)
--   OPTIONS (SKIP=1, DIRECT=FALSE, ERRORS=50)
--   LOAD DATA CHARACTERSET UTF8
--   INFILE 'data/processed/fact_video_posts.csv'
--   INTO TABLE FACT_VIDEO_POSTS
--   APPEND FIELDS TERMINATED BY ',' OPTIONALLY ENCLOSED BY '"'
--   TRAILING NULLCOLS
--   (
--     video_id, channel_id, topic_id, category_id, date_key,
--     published_at_utc TIMESTAMP WITH TIME ZONE "YYYY-MM-DD HH24:MI:SS+TZH:TZM",
--     publish_hour, default_language, base_language, duration_format,
--     duration_seconds, tags_count, has_description, view_count, like_count,
--     comment_count, total_engagement, engagement_rate_pct,
--     like_view_ratio_pct, comment_view_ratio_pct, title_length,
--     title_word_count, title_uppercase_ratio, has_question_mark,
--     has_exclamation, has_number, emoji_count, title_sentiment,
--     trending_score, is_zero_view_flag, is_zero_duration_flag,
--     is_ratio_anomaly_flag, is_valid_for_rate_flag,
--     is_viral_outlier_flag, is_top1pct_viral_flag
--   )
-- ============================================================================

-- Post-Load Row Count Check
SELECT 'DIM_CHANNEL'      AS table_name, COUNT(*) AS row_count FROM DIM_CHANNEL
UNION ALL
SELECT 'DIM_TOPIC'        AS table_name, COUNT(*) AS row_count FROM DIM_TOPIC
UNION ALL
SELECT 'DIM_CATEGORY'     AS table_name, COUNT(*) AS row_count FROM DIM_CATEGORY
UNION ALL
SELECT 'DIM_DATE'         AS table_name, COUNT(*) AS row_count FROM DIM_DATE
UNION ALL
SELECT 'FACT_VIDEO_POSTS' AS table_name, COUNT(*) AS row_count FROM FACT_VIDEO_POSTS;
