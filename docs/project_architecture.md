# Project Architecture & Star-Schema Design — SocialPulse

## 1. Repository Structure

```text
SocialPulse/
├── README.md
├── requirements.txt
├── .gitignore
├── data/
│   ├── raw/                 # Untouched source CSV (data.csv)
│   ├── interim/             # Intermediate audit snapshots
│   └── processed/           # Cleaned fact & dimension CSVs for Oracle SQL & Power BI
├── src/                     # Reusable, tested Python modules (Phases 2–6)
├── notebooks/               # Beginner-friendly Jupyter notebooks (Phases 2–5)
├── sql/                     # Oracle DDL, load, analytical & validation SQL (Phase 6)
├── powerbi/                 # Power BI data model, DAX & dashboard (.pbix) (Phase 7)
├── reports/                 # Exported charts, data_quality_report.xlsx, final PDF (Phases 3–8)
├── tests/                   # Pytest unit tests for cleaning & KPI formulas (Phase 8)
└── docs/                    # Governance, provenance, methodology, architecture & viva Q&A
```

## 2. End-to-End Data Flow

```text
[data/raw/data.csv (Untouched)]
        │
        ▼ (Python: data_loader.py + data_cleaning.py)
[Cleaning, Edge-Case Flagging & Feature Engineering]
        │
        ├──► [reports/data_quality_report.xlsx]
        ├──► [data/processed/ (Normalized Star-Schema CSVs)]
        │          │
        │          ├──► [Oracle SQL: DDL + Load + Analytical Views & Queries]
        │          └──► [Power BI: Star Model + DAX Measures + 4-Page Dashboard]
        │
        └──► [Cross-Tool Validation (Python vs. SQL vs. Power BI + 10-Post Audit)]
```

## 3. ER / Star-Schema Diagram (Oracle SQL & Power BI)

To support normalized relational querying in **Oracle SQL** and clean slice-and-dice filtering (by date, topic, category, channel, and duration format) in **Power BI**, the cleaned dataset maps into a **Star Schema** with one central fact table and four dimension tables:

```mermaid
erDiagram
    DIM_CHANNEL ||--o{ FACT_VIDEO_POSTS : publishes
    DIM_TOPIC ||--o{ FACT_VIDEO_POSTS : categorizes_query
    DIM_CATEGORY ||--o{ FACT_VIDEO_POSTS : classifies_youtube_cat
    DIM_DATE ||--o{ FACT_VIDEO_POSTS : published_on

    DIM_CHANNEL {
        NUMBER channel_id PK
        VARCHAR2 channel_title UK
    }

    DIM_TOPIC {
        NUMBER topic_id PK
        VARCHAR2 query_name UK
        VARCHAR2 domain_group "Sports & Entertainment vs Benchmark"
    }

    DIM_CATEGORY {
        NUMBER category_id PK
        VARCHAR2 category_name
    }

    DIM_DATE {
        NUMBER date_key PK "YYYYMMDD"
        DATE full_date
        NUMBER publish_year
        NUMBER publish_month
        VARCHAR2 month_name
        NUMBER publish_day
        VARCHAR2 weekday_name
        NUMBER is_weekend
    }

    FACT_VIDEO_POSTS {
        VARCHAR2 video_id PK
        NUMBER channel_id FK
        NUMBER topic_id FK
        NUMBER category_id FK
        NUMBER date_key FK
        TIMESTAMP published_at_utc
        NUMBER publish_hour
        VARCHAR2 default_language
        VARCHAR2 duration_format "Shorts / Short / Standard / Long-form"
        NUMBER duration_seconds
        NUMBER tags_count
        NUMBER view_count
        NUMBER like_count
        NUMBER comment_count
        NUMBER total_engagement
        NUMBER engagement_rate_pct
        NUMBER like_view_ratio_pct
        NUMBER comment_view_ratio_pct
        NUMBER title_length
        NUMBER title_word_count
        NUMBER emoji_count
        NUMBER title_sentiment
        NUMBER trending_score
        NUMBER is_zero_view_flag
        NUMBER is_zero_duration_flag
        NUMBER is_ratio_anomaly_flag
        NUMBER is_viral_outlier_flag
    }
```

### Why This Schema Works Well for Both Oracle SQL and Power BI
- **No duplicate descriptive strings** in the fact table (`channel_title`, `query`, YouTube `category_name` live in dimensions), enforcing referential integrity via **Primary Keys (`PK`)** and **Foreign Keys (`FK`)**.
- **Explicit edge-case flags** (`is_zero_view_flag`, `is_zero_duration_flag`, `is_ratio_anomaly_flag`, `is_viral_outlier_flag`) allow analysts and Power BI slicers to include or exclude edge cases transparently without deleting raw history.
- **Power BI Drill-Down Hierarchies**: `DIM_DATE` supports `Year → Month → Date`, and `DIM_TOPIC` supports `Domain Group (Sports & Entertainment vs. Benchmark) → Topic Query → Channel`.
