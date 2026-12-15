# SocialPulse – Social Media Engagement & Content Intelligence

> **Academic Project (HCL Data Analytics Training Assignment)**  
> **Domain:** Sports & Entertainment (YouTube Video Engagement Analysis)  
> **Status:** Complete Python, SQL, Power BI Design, Automated Testing & PDF Report (`SocialPulse.pbix` assembly & Oracle XE run ready for local GUI/DB execution)

---

## 1. Overview & Problem Statement

Organizations publishing video content across Sports, Entertainment, and broader verticals often judge success by raw view counts. However, viral outliers heavily skew averages, and zero-view catalog records or zero-duration livestreams break naive engagement-rate formulas.

**SocialPulse** implements a transparent, end-to-end analytics pipeline (**Python → Oracle SQL → Power BI**) that:
- Audits and flags edge cases (`17` zero-view rows, `15` zero-duration livestreams, `17` `like > view` anomalies, `612` IQR viral outliers) without blind deletion.
- Standardizes and reconciles **Engagement Rate (%)** across Python, relational SQL, and Power BI—verified across **10 audited sample posts**.
- Benchmarks **Sports & Entertainment** (`sports`, `music`, `gaming`, `movies` — `1,756` posts) against broader topics (`news`, `technology`, `education`, `AI` — `2,195` posts).
- Ranks top content categories and video formats and identifies optimal publishing weekdays and UTC hours.

## 2. Technology Stack

- **Python**: `pandas`, `numpy`, `matplotlib`, `seaborn`, `plotly`, `streamlit`, `scipy`, `openpyxl`, `reportlab`, `nbformat`, `pytest`
- **Database**: Oracle SQL (`sql/01_create_tables.sql`–`04_validation_queries.sql`: PK/FK constraints, views, CTEs, `CASE`, `RANK`, `DENSE_RANK`, `LAG`, `NULLIF`)
- **Visualization**: Microsoft Power BI (Star Schema, DAX `DIVIDE`/`RANKX`, custom theme JSON, 4-page layout with slicers & drill-down)
- **Version Control & Docs**: Git, Markdown, PDF report

## 3. Dataset Summary & Limitations

- **Raw File**: `data/raw/data.csv` (`3,951` rows × `32` columns, `2023-01-04` to `2026-05-10` UTC, SHA-256 `56C938BC9C69A368929C320F54E3D32EC06B916945C0B74ABDB57719929ABC8E`)
- **Limitations**: Single-platform (YouTube only); does not include private `reach`, `impressions`, `shares`, or `clicks`; observational data shows correlation, not causation; external URL/license for `data.csv` marked `[Pending User Confirmation]` in [docs/dataset_sources.md](docs/dataset_sources.md).

## 4. Project Architecture

```text
SocialPulse/
├── README.md
├── requirements.txt
├── .gitignore
├── data/
│   ├── raw/data.csv                 # Untouched original dataset
│   ├── interim/                     # Profile summary & 10-post verification CSV
│   └── processed/                   # Cleaned CSV + 5 Star-Schema CSVs (dim_*, fact_*)
├── src/
│   ├── data_loader.py               # Schema validation & edge-case profiling
│   ├── data_cleaning.py             # Flagging pipeline & star-schema splitter
│   ├── feature_engineering.py       # Zero-denominator-safe KPI formulas
│   ├── validation.py                # Python vs. relational SQL reconciliation
│   ├── visualizations.py            # Generates visual Star-Schema & analytical PNG charts
│   ├── build_dashboard.py           # Generates 4-page interactive Plotly HTML dashboard
│   └── generate_report.py           # Generates full academic & combined PDF report
├── app.py                           # Interactive Streamlit visual dashboard (`streamlit run app.py`)
├── notebooks/
│   ├── 01_data_understanding.ipynb
│   ├── 02_data_cleaning.ipynb
│   ├── 03_exploratory_data_analysis.ipynb
│   ├── 04_advanced_analysis.ipynb
│   └── 05_final_insights.ipynb
├── sql/
│   ├── 01_create_tables.sql         # Oracle DDL + 4 analytical views
│   ├── 02_load_data.sql             # Oracle SQL Developer / SQL*Loader load guide
│   ├── 03_analysis_queries.sql      # Basic, Intermediate & Advanced Oracle SQL
│   └── 04_validation_queries.sql    # Integrity & reconciliation queries
├── powerbi/
│   ├── SocialPulse_Theme.json       # Visual color & typography theme
│   ├── dax_measures.dax             # Documented DAX measure definitions
│   └── dashboard_documentation.md   # Star model, 4-page layout & .pbix build guide
├── reports/
│   ├── charts/                      # 6 exported PNG figures (01..06)
│   ├── data_quality_report.xlsx     # 5-tab before/after cleaning QA workbook
│   └── final_project_report.pdf     # Complete academic report with embedded charts
├── tests/
│   ├── test_cleaning.py
│   └── test_metrics.py
└── docs/
    ├── dataset_sources.md
    ├── research_questions.md
    ├── project_architecture.md
    ├── methodology.md
    ├── originality_log.md
    ├── ai_assistance.md
    └── viva_preparation.md
```

## 5. Installation & Execution Instructions

```bash
git clone https://github.com/adityasoam1326/SOCIAL-MEDIA-ENGAGEMENT.git
cd SOCIAL-MEDIA-ENGAGEMENT
pip install -r requirements.txt

# Run automated tests, reconciliation, visual charts & interactive dashboards
python -m pytest -v
python src/validation.py
python src/visualizations.py
python src/build_dashboard.py
streamlit run app.py
```

### Oracle SQL Workflow
1. Run [sql/01_create_tables.sql](sql/01_create_tables.sql) in Oracle SQL Developer / SQL*Plus.
2. Import the 5 CSVs from `data/processed/` following [sql/02_load_data.sql](sql/02_load_data.sql) (`dim_*` before `fact_video_posts`).
3. Execute [sql/03_analysis_queries.sql](sql/03_analysis_queries.sql) and [sql/04_validation_queries.sql](sql/04_validation_queries.sql).

### Power BI Desktop Workflow
Follow [powerbi/dashboard_documentation.md](powerbi/dashboard_documentation.md) to import the 5 star-schema CSVs, connect relationships, apply [powerbi/SocialPulse_Theme.json](powerbi/SocialPulse_Theme.json), add [powerbi/dax_measures.dax](powerbi/dax_measures.dax), and save `powerbi/SocialPulse.pbix`.

## 6. Key Verified Findings

- **Overall Volume**: `3,951` posts (`3,934` valid-rate), `32,573,019,359` views, `471,299,740` interactions (`98.72%` likes, `1.28%` comments), **Weighted Engagement Rate = `1.4469%`**, **Median Post Engagement Rate = `1.3042%`**.
- **Outlier Effect**: `612` viral IQR outliers (`> 8.93M` views) inflate Mean Views `6.8×` (`1.22M` → `8.28M`).
- **Sports & Entertainment vs. Benchmark**: `2.77×` higher median views (`1,066,756` vs. `378,273` valid-rate) and higher weighted engagement (`1.5455%` vs. `1.3303%`), led by **`gaming` (`2.2029%` median rate)** and **`sports` (`128.20M` interactions)**.
- **Content Format Trade-Off**: `Standard (5–20 min)` leads median rate (`1.4698%`), whereas `Shorts (<=60s)` drives `81.68%` of all engagement (`384.95M` interactions).
- **Best Timing**: **Thursday** (`1.3604%` median rate) and **22:00 UTC** (`2.1178%` median rate, `n = 122`).

## 7. Governance, References & AI Disclosure

- [Originality & Audit Log](docs/originality_log.md)
- [AI Assistance Disclosure](docs/ai_assistance.md)
- [Beginner Viva Q&A & Demo Video Script](docs/viva_preparation.md)
