# AI Assistance & Transparency Disclosure — SocialPulse

In accordance with academic integrity guidelines, this document transparently records how AI tools assisted during the development of **SocialPulse** and how every output was reviewed and validated.

## 1. AI Tools Used

| Tool | Role in Project | Scope of Assistance |
| :--- | :--- | :--- |
| **Antigravity (AI Coding & Analytics Assistant)** | Project planning, architecture structuring, Python/SQL/DAX drafting, documentation formatting, and test scaffolding | Assisted in setting up project structure, documenting KPIs, designing the star schema, and drafting phase deliverables under step-by-step user review. |
| **ChatGPT** | *Not used in Phase 1* *(update if consulted later)* | N/A |

## 2. Phase-by-Phase Assistance & Verification Log

| Date | Phase | AI-Assisted Components | Human / Automated Verification Performed |
| :--- | :---: | :--- | :--- |
| 2026-12-15 | Phase 1 | Directory setup, `docs/` planning files, ER star-schema Mermaid diagram, `README.md` | Verified raw CSV row/column counts (`3,951 × 32`), SHA-256 checksum match, `17` zero-view rows, `15` zero-duration rows, and `17` `like > view` rows directly via Python execution. |

## 3. External Technical References Consulted (Phase 1)

- Official Python `csv` / `pandas` documentation concepts for safe numeric and CSV inspection.
- UCI Machine Learning Repository (Moro et al., 2016) & Zenodo (Drivas) dataset pages reviewed during dataset comparison (not used in final dataset; cited only in research comparison).
- YouTube Data API standard public metric definitions (`viewCount`, `likeCount`, `commentCount`, `categoryId`).
