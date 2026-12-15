# Dataset Sources & Provenance — SocialPulse

## 1. Selected Primary Dataset

| Field | Details |
| :--- | :--- |
| **Local File** | `data/raw/data.csv` (copied unchanged from `C:\Users\adity\Desktop\SOCIAL MEDIA\data.csv`) |
| **SHA-256 Checksum** | `56C938BC9C69A368929C320F54E3D32EC06B916945C0B74ABDB57719929ABC8E` |
| **Dataset Title** | YouTube Video Metadata & Engagement Dataset *(exact external title pending user confirmation)* |
| **Source URL** | **[Pending User Confirmation]** — User provided `data.csv`; confirm original Kaggle URL or YouTube Data API v3 collection script |
| **Publisher / Author** | **[Pending User Confirmation]** |
| **License** | **[Pending User Confirmation]** *(must be verified against original source before public GitHub upload or final submission)* |
| **Access / Copy Date** | 2026-12-15 |
| **Dimensions (Raw)** | 3,951 rows × 32 columns |
| **Time Coverage** | `2023-01-04 08:10:00+00:00` to `2026-05-10 08:04:39+00:00` (UTC) |

## 2. Dataset Description

The dataset contains public YouTube video records collected across **8 search topic queries**:
- **Sports & Entertainment focus (1,756 rows / 44.4%)**: `sports` (526), `music` (502), `gaming` (482), `movies` (246)
- **Comparison / Broader topics (2,195 rows / 55.6%)**: `news` (618), `technology` (593), `education` (525), `AI` (459)

Keeping the full 3,951-row dataset allows us to deeply analyze **Sports & Entertainment** performance while benchmarking it against other content verticals.

## 3. Original Columns (32 Columns)

1. **Identifiers & Grouping**: `video_id`, `query`, `channel_title`, `category_id`, `default_language`
2. **Text & URL Metadata**: `title`, `description`, `thumbnail_url`
3. **Engagement & Video Metrics**: `view_count`, `like_count`, `comment_count`, `duration_seconds`, `tags_count`
4. **Publishing Timestamp Parts**: `published_at`, `publish_year`, `publish_month`, `publish_day`, `publish_hour`, `publish_weekday`
5. **Pre-Engineered Text Features**: `title_length`, `description_length`, `title_word_count`, `description_word_count`, `title_uppercase_ratio`, `has_question_mark`, `has_exclamation`, `has_number`, `emoji_count`, `title_sentiment`
6. **Pre-Engineered Engagement Features**: `like_view_ratio`, `comment_view_ratio`, `trending_score`

## 4. Initial Data Quality Observations (Pre-Cleaning)

From initial inspection of `data/raw/data.csv`:
- **Duplicate `video_id` rows**: `0`
- **Missing values**: `description` has `782` nulls; remaining 31 columns have `0` nulls.
- **Zero-view anomalies**: `17` records have `view_count == 0`, and `17` records have `like_count > view_count` (must be investigated in Phase 2/3 — e.g., catalog/movie entries or hidden view counts).
- **Zero-duration anomalies**: `15` records have `duration_seconds == 0` (potential livestreams, premieres, or unavailable media).
- **Zero likes / zero comments**: `218` records with `like_count == 0`; `354` records with `comment_count == 0`.
- **Extreme viral outliers**: `view_count` ranges from `0` up to `1,006,397,969`.

## 5. Known Limitations & Scope Boundaries

1. **Single-Platform Scope**: Data covers **YouTube only** (no Instagram, X/Twitter, Facebook, or TikTok records). Platform-comparison questions are therefore scoped to **YouTube topics (`query`), YouTube categories (`category_id`), video duration formats, and languages**.
2. **Unavailable Private Metrics**: YouTube public data does not expose private creator metrics such as `reach`, `impressions`, `shares`, or `clicks`. Engagement rate is therefore defined using **views** as the exposure denominator (`(likes + comments) / views × 100`), not reach or impressions.
3. **Snapshot Bias**: Counts (`view_count`, `like_count`, `comment_count`) reflect a single collection snapshot; older videos had longer to accumulate views than newer 2026 uploads.
4. **Observational Nature**: Metrics show correlations and patterns, not causal proof.

## 6. Rejected Alternatives (For Transparency)

During dataset research, popular multi-platform Kaggle CSVs advertising cross-platform `reach`, `impressions`, and `shares` were evaluated and **excluded** because they are synthetically generated/simulated rather than real-world observational data.
