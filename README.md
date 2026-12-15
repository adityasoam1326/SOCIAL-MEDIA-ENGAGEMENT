# SocialPulse – Social Media Engagement & Content Intelligence

> **Academic Project (HCL Data Analytics Training Assignment)**  
> **Domain:** Sports & Entertainment (YouTube Video Engagement Analysis)  
> **Status:** Phase 1 Complete (Planning, Provenance, KPI Definitions & Architecture)

## 1. Overview

**SocialPulse** is an end-to-end Data Analytics project built with **Python**, **Oracle SQL**, and **Microsoft Power BI** to investigate audience engagement patterns across YouTube content. With a primary domain focus on **Sports & Entertainment** (`sports`, `music`, `gaming`, `movies`) benchmarked against broader content verticals (`news`, `technology`, `education`, `AI`), the project cleans edge-case records transparently, validates engagement KPIs across tools, ranks top content formats, and identifies optimal publishing timing.

## 2. Problem Statement

Content teams often rely on raw view counts to judge post success, which can be misleading when viral outliers skew averages or when zero-view and unavailable posts distort engagement ratios. SocialPulse establishes a clean, reproducible pipeline to:
- Handle real-world data edge cases (**zero-view posts**, **zero-duration/unavailable posts**, and **extreme viral outliers**).
- Standardize and verify **engagement rate formulas** across Python, Oracle SQL, and Power BI.
- Rank top-performing **content types, topic queries, and duration formats**.
- Identify **best publishing days and hours** supported by data.

## 3. Technology Stack

- **Python 3.12**: `pandas`, `numpy`, `matplotlib`, `seaborn`, `plotly`, `jupyter`, `openpyxl`, `pytest`
- **Database**: Oracle SQL (DDL, constraints, joins, views, CTEs, window functions: `RANK`, `DENSE_RANK`, `LAG`)
- **BI & Visualization**: Microsoft Power BI (Star Schema, Power Query, DAX measures, slicers, drill-down)
- **Version Control & Docs**: Git, GitHub, Markdown, PDF report

## 4. Dataset Summary

- **File**: `data/raw/data.csv` (3,951 rows × 32 columns, `2023-01-04` to `2026-05-10` UTC)
- **Sports & Entertainment Subset**: 1,756 videos (`sports`, `music`, `gaming`, `movies`)
- **Comparison Subset**: 2,195 videos (`news`, `technology`, `education`, `AI`)
- Full provenance, checksum, and limitations are documented in [docs/dataset_sources.md](docs/dataset_sources.md).

## 5. Project Architecture

See [docs/project_architecture.md](docs/project_architecture.md) for the directory layout and Star-Schema ER diagram (`DIM_CHANNEL`, `DIM_TOPIC`, `DIM_CATEGORY`, `DIM_DATE`, `FACT_VIDEO_POSTS`).

## 6. Setup & Reproducibility (Python)

```bash
git clone <your-repo-url>
cd SocialPulse
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
```

*(Workflow instructions for Python notebooks, Oracle SQL scripts, and Power BI `.pbix` will be expanded as Phases 2–7 are completed.)*

## 7. Documentation & Governance

- [Problem Statement, Research Questions & KPI Dictionary](docs/research_questions.md)
- [Dataset Sources & Limitations](docs/dataset_sources.md)
- [Project Architecture & ER Diagram](docs/project_architecture.md)
- [Analytical Methodology](docs/methodology.md)
- [Originality & Academic Integrity Log](docs/originality_log.md)
- [AI Assistance Disclosure](docs/ai_assistance.md)
