-- ============================================================================
-- SocialPulse: Oracle SQL DDL (Star Schema, Constraints, Indexes & Views)
-- Target RDBMS: Oracle Database 12c / 19c / 21c / 23ai
-- ============================================================================

-- Safe cleanup if re-running script (ignores only ORA-00942: does not exist)
BEGIN
    EXECUTE IMMEDIATE 'DROP VIEW VW_SPORTS_ENTERTAINMENT_CLEAN';
EXCEPTION WHEN OTHERS THEN IF SQLCODE != -942 THEN RAISE; END IF;
END;
/
BEGIN
    EXECUTE IMMEDIATE 'DROP VIEW VW_ENGAGEMENT_BY_DAY_HOUR';
EXCEPTION WHEN OTHERS THEN IF SQLCODE != -942 THEN RAISE; END IF;
END;
/
BEGIN
    EXECUTE IMMEDIATE 'DROP VIEW VW_ENGAGEMENT_BY_FORMAT';
EXCEPTION WHEN OTHERS THEN IF SQLCODE != -942 THEN RAISE; END IF;
END;
/
BEGIN
    EXECUTE IMMEDIATE 'DROP VIEW VW_ENGAGEMENT_BY_TOPIC';
EXCEPTION WHEN OTHERS THEN IF SQLCODE != -942 THEN RAISE; END IF;
END;
/
BEGIN
    EXECUTE IMMEDIATE 'DROP TABLE FACT_VIDEO_POSTS CASCADE CONSTRAINTS';
EXCEPTION WHEN OTHERS THEN IF SQLCODE != -942 THEN RAISE; END IF;
END;
/
BEGIN
    EXECUTE IMMEDIATE 'DROP TABLE DIM_DATE CASCADE CONSTRAINTS';
EXCEPTION WHEN OTHERS THEN IF SQLCODE != -942 THEN RAISE; END IF;
END;
/
BEGIN
    EXECUTE IMMEDIATE 'DROP TABLE DIM_CATEGORY CASCADE CONSTRAINTS';
EXCEPTION WHEN OTHERS THEN IF SQLCODE != -942 THEN RAISE; END IF;
END;
/
BEGIN
    EXECUTE IMMEDIATE 'DROP TABLE DIM_TOPIC CASCADE CONSTRAINTS';
EXCEPTION WHEN OTHERS THEN IF SQLCODE != -942 THEN RAISE; END IF;
END;
/
BEGIN
    EXECUTE IMMEDIATE 'DROP TABLE DIM_CHANNEL CASCADE CONSTRAINTS';
EXCEPTION WHEN OTHERS THEN IF SQLCODE != -942 THEN RAISE; END IF;
END;
/

-- 1. Dimension: Channel
CREATE TABLE DIM_CHANNEL (
    channel_id      NUMBER(10)      CONSTRAINT pk_dim_channel PRIMARY KEY,
    channel_title   VARCHAR2(300)   NOT NULL,
    CONSTRAINT uq_dim_channel_title UNIQUE (channel_title)
);

-- 2. Dimension: Topic Query & Domain Group
CREATE TABLE DIM_TOPIC (
    topic_id        NUMBER(10)      CONSTRAINT pk_dim_topic PRIMARY KEY,
    query_name      VARCHAR2(50)    NOT NULL,
    domain_group    VARCHAR2(50)    NOT NULL,
    CONSTRAINT uq_dim_topic_query UNIQUE (query_name),
    CONSTRAINT ck_dim_topic_domain CHECK (domain_group IN ('Sports & Entertainment', 'Benchmark Topics'))
);

-- 3. Dimension: YouTube Content Category
CREATE TABLE DIM_CATEGORY (
    category_id     NUMBER(10)      CONSTRAINT pk_dim_category PRIMARY KEY,
    category_name   VARCHAR2(100)   NOT NULL
);

-- 4. Dimension: Date
CREATE TABLE DIM_DATE (
    date_key        NUMBER(8)       CONSTRAINT pk_dim_date PRIMARY KEY,
    full_date       DATE            NOT NULL,
    publish_year    NUMBER(4)       NOT NULL,
    publish_month   NUMBER(2)       NOT NULL,
    month_name      VARCHAR2(10)    NOT NULL,
    year_month      VARCHAR2(7)     NOT NULL,
    publish_day     NUMBER(2)       NOT NULL,
    weekday_name    VARCHAR2(15)    NOT NULL,
    weekday_num     NUMBER(1)       CHECK (weekday_num BETWEEN 1 AND 7) NOT NULL,
    is_weekend      NUMBER(1)       CHECK (is_weekend IN (0, 1)) NOT NULL
);

-- 5. Fact Table: Video Posts & Engagement Metrics
CREATE TABLE FACT_VIDEO_POSTS (
    video_id                VARCHAR2(30)    CONSTRAINT pk_fact_video_posts PRIMARY KEY,
    channel_id              NUMBER(10)      NOT NULL,
    topic_id                NUMBER(10)      NOT NULL,
    category_id             NUMBER(10)      NOT NULL,
    date_key                NUMBER(8)       NOT NULL,
    published_at_utc        TIMESTAMP WITH TIME ZONE NOT NULL,
    publish_hour            NUMBER(2)       CHECK (publish_hour BETWEEN 0 AND 23) NOT NULL,
    default_language        VARCHAR2(20)    NOT NULL,
    base_language           VARCHAR2(10)    NOT NULL,
    duration_format         VARCHAR2(30)    NOT NULL,
    duration_seconds        NUMBER(10)      CHECK (duration_seconds >= 0) NOT NULL,
    tags_count              NUMBER(5)       CHECK (tags_count >= 0) NOT NULL,
    has_description         NUMBER(1)       CHECK (has_description IN (0, 1)) NOT NULL,
    view_count              NUMBER(15)      CHECK (view_count >= 0) NOT NULL,
    like_count              NUMBER(15)      CHECK (like_count >= 0) NOT NULL,
    comment_count           NUMBER(15)      CHECK (comment_count >= 0) NOT NULL,
    total_engagement        NUMBER(15)      CHECK (total_engagement >= 0) NOT NULL,
    engagement_rate_pct     NUMBER(12, 6)   NULL,
    like_view_ratio_pct     NUMBER(12, 6)   NULL,
    comment_view_ratio_pct  NUMBER(12, 6)   NULL,
    title_length            NUMBER(5)       NOT NULL,
    title_word_count        NUMBER(5)       NOT NULL,
    title_uppercase_ratio   NUMBER(8, 6)    NOT NULL,
    has_question_mark       NUMBER(1)       CHECK (has_question_mark IN (0, 1)) NOT NULL,
    has_exclamation         NUMBER(1)       CHECK (has_exclamation IN (0, 1)) NOT NULL,
    has_number              NUMBER(1)       CHECK (has_number IN (0, 1)) NOT NULL,
    emoji_count             NUMBER(5)       NOT NULL,
    title_sentiment         NUMBER(10, 6)   NOT NULL,
    trending_score          NUMBER(16, 4)   NOT NULL,
    is_zero_view_flag       NUMBER(1)       CHECK (is_zero_view_flag IN (0, 1)) NOT NULL,
    is_zero_duration_flag   NUMBER(1)       CHECK (is_zero_duration_flag IN (0, 1)) NOT NULL,
    is_ratio_anomaly_flag   NUMBER(1)       CHECK (is_ratio_anomaly_flag IN (0, 1)) NOT NULL,
    is_valid_for_rate_flag  NUMBER(1)       CHECK (is_valid_for_rate_flag IN (0, 1)) NOT NULL,
    is_viral_outlier_flag   NUMBER(1)       CHECK (is_viral_outlier_flag IN (0, 1)) NOT NULL,
    is_top1pct_viral_flag   NUMBER(1)       CHECK (is_top1pct_viral_flag IN (0, 1)) NOT NULL,
    CONSTRAINT fk_fact_channel  FOREIGN KEY (channel_id)  REFERENCES DIM_CHANNEL(channel_id),
    CONSTRAINT fk_fact_topic    FOREIGN KEY (topic_id)    REFERENCES DIM_TOPIC(topic_id),
    CONSTRAINT fk_fact_category FOREIGN KEY (category_id) REFERENCES DIM_CATEGORY(category_id),
    CONSTRAINT fk_fact_date     FOREIGN KEY (date_key)    REFERENCES DIM_DATE(date_key)
);

-- Indexes to accelerate joins, Power BI filtering & time-series queries
CREATE INDEX idx_fact_channel   ON FACT_VIDEO_POSTS (channel_id);
CREATE INDEX idx_fact_topic     ON FACT_VIDEO_POSTS (topic_id);
CREATE INDEX idx_fact_category  ON FACT_VIDEO_POSTS (category_id);
CREATE INDEX idx_fact_date      ON FACT_VIDEO_POSTS (date_key);
CREATE INDEX idx_fact_valid_flg ON FACT_VIDEO_POSTS (is_valid_for_rate_flag);

-- ============================================================================
-- Analytical Views
-- ============================================================================

CREATE OR REPLACE VIEW VW_ENGAGEMENT_BY_TOPIC AS
SELECT
    t.domain_group,
    t.query_name,
    COUNT(*) AS total_posts,
    SUM(f.is_valid_for_rate_flag) AS valid_rate_posts,
    SUM(f.view_count) AS total_views,
    ROUND(MEDIAN(f.view_count), 2) AS median_views,
    SUM(f.total_engagement) AS total_engagement,
    ROUND(MEDIAN(CASE WHEN f.is_valid_for_rate_flag = 1 THEN f.engagement_rate_pct END), 4) AS median_post_eng_rate_pct,
    ROUND((SUM(f.total_engagement) / NULLIF(SUM(f.view_count), 0)) * 100, 4) AS weighted_eng_rate_pct
FROM FACT_VIDEO_POSTS f
INNER JOIN DIM_TOPIC t ON f.topic_id = t.topic_id
GROUP BY t.domain_group, t.query_name;

CREATE OR REPLACE VIEW VW_ENGAGEMENT_BY_FORMAT AS
SELECT
    f.duration_format,
    COUNT(*) AS total_posts,
    SUM(f.view_count) AS total_views,
    ROUND(MEDIAN(f.view_count), 2) AS median_views,
    SUM(f.total_engagement) AS total_engagement,
    ROUND(MEDIAN(CASE WHEN f.is_valid_for_rate_flag = 1 THEN f.engagement_rate_pct END), 4) AS median_post_eng_rate_pct,
    ROUND((SUM(f.total_engagement) / NULLIF(SUM(f.view_count), 0)) * 100, 4) AS weighted_eng_rate_pct
FROM FACT_VIDEO_POSTS f
GROUP BY f.duration_format;

CREATE OR REPLACE VIEW VW_ENGAGEMENT_BY_DAY_HOUR AS
SELECT
    d.weekday_num,
    d.weekday_name,
    f.publish_hour,
    COUNT(*) AS total_posts,
    ROUND(MEDIAN(f.view_count), 2) AS median_views,
    ROUND(MEDIAN(CASE WHEN f.is_valid_for_rate_flag = 1 THEN f.engagement_rate_pct END), 4) AS median_post_eng_rate_pct
FROM FACT_VIDEO_POSTS f
INNER JOIN DIM_DATE d ON f.date_key = d.date_key
GROUP BY d.weekday_num, d.weekday_name, f.publish_hour;

CREATE OR REPLACE VIEW VW_SPORTS_ENTERTAINMENT_CLEAN AS
SELECT
    f.video_id,
    t.query_name,
    c.category_name,
    ch.channel_title,
    d.full_date,
    d.weekday_name,
    f.publish_hour,
    f.duration_format,
    f.view_count,
    f.like_count,
    f.comment_count,
    f.total_engagement,
    ROUND(((f.like_count + f.comment_count) / NULLIF(f.view_count, 0)) * 100, 6) AS calc_eng_rate_pct,
    f.is_viral_outlier_flag
FROM FACT_VIDEO_POSTS f
INNER JOIN DIM_TOPIC t    ON f.topic_id = t.topic_id
INNER JOIN DIM_CATEGORY c ON f.category_id = c.category_id
INNER JOIN DIM_CHANNEL ch ON f.channel_id = ch.channel_id
INNER JOIN DIM_DATE d     ON f.date_key = d.date_key
WHERE t.domain_group = 'Sports & Entertainment'
  AND f.is_valid_for_rate_flag = 1;
