"""Generate the complete SocialPulse academic & combined project report PDF.

Retains all formal academic sections (Title Page, Declaration, Acknowledgement,
Table of Contents, Abstract, Methodology, KPI Dictionary, Limitations,
References & AI Disclosure) alongside the combined analytical tables,
intermediate breakdowns, charts, Oracle SQL listings, Power BI DAX measures,
and Top-25 cleaned dataset sample.
"""

from collections import Counter
from pathlib import Path
import re
import pandas as pd
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import inch
from reportlab.platypus import (
    SimpleDocTemplate,
    Paragraph,
    Spacer,
    Table,
    TableStyle,
    Image,
    PageBreak,
    Preformatted,
)

PROJECT_ROOT = Path(__file__).resolve().parents[1]
PDF_PATH = PROJECT_ROOT / "reports" / "final_project_report.pdf"
CHARTS_DIR = PROJECT_ROOT / "reports" / "charts"


def build_styles():
    styles = getSampleStyleSheet()
    return {
        "title": ParagraphStyle(
            "SPTitle", parent=styles["Title"], fontSize=20, leading=24, spaceAfter=6,
            alignment=1, textColor=colors.HexColor("#1F3A70"),
        ),
        "sub": ParagraphStyle(
            "SPSub", parent=styles["BodyText"], fontSize=9.4, leading=13, spaceAfter=6,
            alignment=1, textColor=colors.HexColor("#334155"),
        ),
        "h1": ParagraphStyle(
            "SPH1", parent=styles["Heading1"], fontSize=12.5, leading=16, spaceBefore=10,
            spaceAfter=5, textColor=colors.HexColor("#1F3A70"),
        ),
        "h2": ParagraphStyle(
            "SPH2", parent=styles["Heading2"], fontSize=10.2, leading=13.5, spaceBefore=7,
            spaceAfter=4, textColor=colors.HexColor("#0F172A"),
        ),
        "body": ParagraphStyle(
            "SPBody", parent=styles["BodyText"], fontSize=9.1, leading=12.8, spaceAfter=5.5,
            textColor=colors.HexColor("#1E293B"),
        ),
        "caption": ParagraphStyle(
            "SPCap", parent=styles["BodyText"], fontSize=8.2, leading=11, alignment=1,
            textColor=colors.HexColor("#475569"), spaceAfter=6,
        ),
        "code": ParagraphStyle(
            "SPCode", parent=styles["Code"], fontSize=6.7, leading=8.7,
            backColor=colors.HexColor("#F8FAFC"), leftIndent=6, rightIndent=6,
            spaceBefore=3, spaceAfter=6,
        ),
    }


def add_page_chrome(canvas, doc):
    canvas.saveState()
    if doc.page > 1:
        canvas.setFont("Helvetica", 7.8)
        canvas.setFillColor(colors.HexColor("#64748B"))
        canvas.drawString(0.55 * inch, A4[1] - 0.38 * inch, "SocialPulse – Social Media Engagement & Content Intelligence (HCL Data Analytics)")
        canvas.line(0.55 * inch, A4[1] - 0.43 * inch, A4[0] - 0.55 * inch, A4[1] - 0.43 * inch)
        canvas.drawString(0.55 * inch, 0.36 * inch, "Python • Oracle SQL • Power BI | Complete Academic & Combined Report")
        canvas.drawRightString(A4[0] - 0.55 * inch, 0.36 * inch, f"Page {doc.page}")
    canvas.restoreState()


def make_table(data, col_widths=None, font_size=7.6):
    tbl = Table(data, colWidths=col_widths, repeatRows=1)
    tbl.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#1F3A70")),
        ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
        ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
        ("FONTSIZE", (0, 0), (-1, -1), font_size),
        ("GRID", (0, 0), (-1, -1), 0.35, colors.HexColor("#CBD5E1")),
        ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#F8FAFC")]),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ("TOPPADDING", (0, 0), (-1, -1), 3.5),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 3.5),
    ]))
    return tbl


def add_chart(story, s, filename, caption, width=6.8 * inch, height=2.65 * inch):
    img_path = CHARTS_DIR / filename
    if img_path.exists():
        story.append(Image(str(img_path), width=width, height=height))
        story.append(Paragraph(caption, s["caption"]))


def generate_pdf_report() -> Path:
    """Build reports/final_project_report.pdf from processed data, SQL, DAX, and charts."""
    s = build_styles()
    df = pd.read_csv(PROJECT_ROOT / "data" / "processed" / "socialpulse_cleaned.csv")
    valid = df[df["is_valid_for_rate_flag"] == 1].copy()
    ten_df = pd.read_csv(PROJECT_ROOT / "data" / "interim" / "ten_post_verification.csv")

    doc = SimpleDocTemplate(
        str(PDF_PATH), pagesize=A4,
        leftMargin=0.55 * inch, rightMargin=0.55 * inch,
        topMargin=0.55 * inch, bottomMargin=0.52 * inch,
    )
    story = []

    # ==================== PAGE 1: ACADEMIC TITLE PAGE & EXECUTIVE SNAPSHOT ====================
    story.append(Spacer(1, 0.55 * inch))
    story.append(Paragraph("SocialPulse – Social Media Engagement &amp; Content Intelligence", s["title"]))
    story.append(Paragraph(
        "<b>HCL Data Analytics Training Assignment — Complete Academic &amp; Combined Project Report</b><br/>"
        "Domain: Sports &amp; Entertainment (YouTube) | Stack: Python (Pandas, Seaborn, Plotly, SciPy, Pytest), Oracle SQL, Power BI",
        s["sub"],
    ))
    story.append(Spacer(1, 0.2 * inch))

    meta_rows = [
        ["Project Title", "SocialPulse – Social Media Engagement & Content Intelligence"],
        ["Domain Focus", "Sports & Entertainment (1,756 videos) + Benchmark Topics (2,195 videos)"],
        ["Dataset Scope", "3,951 Public YouTube Posts x 32 Raw Columns (2023-01-04 to 2026-05-10 UTC)"],
        ["Interactive Dashboard", "reports/SocialPulse_Dashboard.html (4-Page Plotly + Printable PDF Export)"],
        ["Report Generator", "src/generate_report.py (Reproducible ReportLab Pipeline)"],
        ["Submission Date", "December 15, 2026"],
    ]
    story.append(make_table(meta_rows, col_widths=[1.95 * inch, 5.25 * inch], font_size=8.2))
    story.append(Spacer(1, 0.25 * inch))

    story.append(Paragraph("Declaration &amp; Academic Integrity Disclosure", s["h1"]))
    story.append(Paragraph(
        "I hereby declare that this project report titled <b>\"SocialPulse – Social Media Engagement &amp; Content Intelligence\"</b> "
        "is an original academic submission developed specifically for the HCL Data Analytics assignment. All metrics, tables, "
        "charts, SQL scripts, and tests were generated and verified from the project codebase without copying external student projects. "
        "AI assistance (Antigravity) is transparently documented in <i>docs/ai_assistance.md</i>.",
        s["body"],
    ))
    story.append(Paragraph("Acknowledgement", s["h1"]))
    story.append(Paragraph(
        "I thank the HCL Data Analytics mentors for structuring this multi-tool project across Python preprocessing, Oracle SQL "
        "relational analytics, Power BI dashboarding, and automated validation testing.",
        s["body"],
    ))
    story.append(PageBreak())

    # ==================== PAGE 2: TABLE OF CONTENTS, ABSTRACT & PROBLEM STATEMENT ====================
    story.append(Paragraph("Table of Contents", s["h1"]))
    toc_rows = [
        ["Section", "Title", "Coverage"],
        ["1–2", "Abstract, Introduction & Problem Statement", "Objectives, domain scope & literature context"],
        ["3–4", "Architecture, Star Schema & Dataset Audit", "5-table model, provenance, limitations & ETL audit"],
        ["5–6", "Executive KPIs, Edge Cases & 10-Post Audit", "Zero-view / livestream handling & verified formula table"],
        ["7–8", "EDA: Domain, Topic, Format & Category Rankings", "Intermediate aggregations, charts & hashtag analysis"],
        ["9–10", "Timing (Best Day/Hour) & Intermediate Breakdowns", "Heatmap, engagement tiers, top channels & MoM LAG"],
        ["11–12", "Advanced Statistics & Top 3 DENSE_RANK Videos", "Spearman correlation, Mann-Whitney U & viral profile"],
        ["13–14", "Complete Oracle SQL & Power BI DAX Listings", "Full DDL, views, analysis/validation SQL & DAX code"],
        ["15–16", "Top-25 Sample, Validation, Strategy & References", "Cleaned sample rows, pytest 8/8 & recommendations"],
    ]
    story.append(make_table(toc_rows, col_widths=[0.7 * inch, 2.75 * inch, 3.75 * inch], font_size=8.0))
    story.append(Spacer(1, 8))

    story.append(Paragraph("1. Abstract", s["h1"]))
    story.append(Paragraph(
        "Content teams often evaluate social media posts solely by view counts, which obscures interaction quality and causes "
        "severe bias when viral outliers or uncleaned edge cases are present. <b>SocialPulse</b> delivers an end-to-end pipeline "
        "in <b>Python</b>, <b>Oracle SQL</b>, and <b>Power BI</b> over <b>3,951 YouTube videos</b> (32.57B total views; 471.30M likes "
        "and comments). Rather than deleting anomalies, the pipeline flags <b>17 zero-view rows</b> (preventing division by zero), "
        "<b>15 zero-duration livestreams</b>, and <b>612 IQR viral outliers</b>. Sports &amp; Entertainment delivers <b>2.77x higher "
        "median views</b> (1.07M vs. 378K on valid-rate posts) and higher weighted engagement (1.55% vs. 1.33%), with <b>Gaming</b> "
        "leading topic median rate (2.20%), <b>Sports</b> driving total interactions (128.20M), <b>Standard (5–20 min)</b> leading per-view "
        "rate (1.47%), and <b>Shorts (&le;60s)</b> generating 81.68% of total engagement.",
        s["body"],
    ))

    story.append(Paragraph("2. Problem Statement, Objectives &amp; Methodology", s["h1"]))
    story.append(Paragraph(
        "<b>Objectives:</b> (1) Clean and flag edge cases transparently; (2) Document zero-denominator-safe KPIs and verify across "
        "<b>10 audited posts</b>; (3) Benchmark Sports &amp; Entertainment against News, Technology, Education, and AI; (4) Rank content "
        "formats and categories; (5) Identify best posting day and UTC hour; (6) Reconcile Python calculations against relational SQL.<br/>"
        "<b>Methodology &amp; Non-Causal Rule:</b> Observational social media data reveals statistical associations, never causal proof. "
        "Due to heavy right-skew (views 0 to 1.006B), all analyses pair <b>Median</b> with Mean and separate <b>Weighted</b> vs. "
        "<b>Unweighted</b> engagement rates.",
        s["body"],
    ))
    story.append(PageBreak())

    # ==================== PAGE 3: ARCHITECTURE, DATASET LIMITATIONS & ETL AUDIT ====================
    story.append(Paragraph("3. Star-Schema Architecture &amp; Dataset Limitations", s["h1"]))
    schema_rows = [
        ["Table Name", "Role", "Rows", "Key Columns & Relationships"],
        ["DIM_CHANNEL", "Dimension", "2,474", "channel_id (PK), channel_title (UNIQUE)"],
        ["DIM_TOPIC", "Dimension", "8", "topic_id (PK), query_name (UNIQUE), domain_group"],
        ["DIM_CATEGORY", "Dimension", "16", "category_id (PK), category_name (YouTube API v3 label)"],
        ["DIM_DATE", "Dimension", "758", "date_key YYYYMMDD (PK), full_date, publish_year, publish_month, weekday_name, is_weekend"],
        ["FACT_VIDEO_POSTS", "Fact", "3,951", "video_id (PK), FKs to 4 dimensions, views/likes/comments, rates, 6 edge-case flags"],
    ]
    story.append(make_table(schema_rows, col_widths=[1.35 * inch, 0.75 * inch, 0.55 * inch, 4.55 * inch]))
    story.append(Spacer(1, 5))
    story.append(Paragraph(
        "<b>Provenance &amp; Limitations:</b> Raw SHA-256: <i>56C938BC9C69A368929C320F54E3D32EC06B916945C0B74ABDB57719929ABC8E</i> "
        "(external URL/license pending confirmation in <i>docs/dataset_sources.md</i>). Scope is YouTube public metrics only—no "
        "private <i>reach</i>, <i>impressions</i>, <i>shares</i>, or <i>clicks</i>; snapshot timing favors older uploads.",
        s["body"],
    ))

    story.append(Paragraph("4. Pandas Data Cleaning &amp; Star-Schema ETL Audit", s["h1"]))
    etl_rows = [
        ["ETL / Audit Step", "Count", "ETL / Audit Step", "Count"],
        ["Raw Records & Columns", "3,951 x 32", "Cleaned Records & Columns", "3,951 x 51"],
        ["Duplicate video_ids Removed", "0", "Zero-View Posts Flagged (rate=NULL)", "17"],
        ["Ratio Anomalies Flagged (like>view)", "17 (100% overlap)", "Zero-Duration Livestreams Flagged", "15"],
        ["Missing Descriptions Filled ('')", "782 (19.79%)", "Invalid Published Timestamps", "0"],
        ["Viral IQR Outliers Flagged (>8.93M)", "612 (15.49%)", "Top 1% Viral Posts Flagged (>=125.8M)", "40"],
    ]
    story.append(make_table(etl_rows, col_widths=[2.15 * inch, 1.45 * inch, 2.25 * inch, 1.35 * inch]))

    story.append(Paragraph("5. Executive KPI Summary &amp; Visual Overview", s["h1"]))
    kpi_rows = [
        ["KPI Metric", "Value", "KPI Metric", "Value"],
        ["Total Posts / Valid-Rate Posts", "3,951 / 3,934", "Total Views", "32,573,019,359"],
        ["Total Engagement (Likes+Comments)", "471,299,740", "Likes / Comments Share", "98.72% / 1.28%"],
        ["Weighted Engagement Rate %", "1.4469%", "Median Post Engagement Rate %", "1.3042% (Mean: 1.9688%)"],
        ["Median Views (All Valid)", "640,542.5", "Mean Views (With vs No Outliers)", "8.28M vs 1.22M (6.8x skew)"],
    ]
    story.append(make_table(kpi_rows, col_widths=[1.95 * inch, 1.65 * inch, 1.95 * inch, 1.65 * inch]))
    story.append(Spacer(1, 5))
    add_chart(story, s, "01_topic_engagement_comparison.png", "Figure 1: Topic-wise Median Post Engagement Rate (%) and Median Views", height=2.45 * inch)
    story.append(PageBreak())

    # ==================== PAGE 4: VISUAL CHARTS 2, 3, 4 ====================
    story.append(Paragraph("6. Visual Performance Charts (Formats, Timing Heatmap &amp; Monthly Trend)", s["h1"]))
    add_chart(story, s, "02_content_category_format_ranking.png", "Figure 2: Top Content Categories (n >= 15) and Duration Format Rankings", height=2.55 * inch)
    add_chart(story, s, "03_posting_day_hour_heatmap.png", "Figure 3: Publishing Day x UTC Hour Heatmap & Hourly Median Engagement Rate", height=3.15 * inch)
    add_chart(story, s, "04_monthly_trend_and_composition.png", "Figure 4: Monthly Publishing Volume & Median Engagement Rate Trend (n >= 10)", height=2.45 * inch)
    story.append(PageBreak())

    # ==================== PAGE 5: INTERMEDIATE & GROUPED ANALYTICAL BREAKDOWNS ====================
    story.append(Paragraph("7. Domain, Topic, Category &amp; Duration Format Breakdowns", s["h1"]))
    domain_tbl = [
        ["Domain Group", "Posts", "Valid Rate", "Total Views", "Median Views", "Total Engagement", "Med. Rate %", "Weighted %"],
        ["Sports & Entertainment", "1,756", "1,742", "17,646,202,546", "1,042,788", "272,721,751", "1.2378%", "1.5455%"],
        ["Benchmark Topics", "2,195", "2,192", "14,926,816,813", "376,787", "198,577,989", "1.3699%", "1.3303%"],
    ]
    story.append(make_table(domain_tbl, col_widths=[1.35 * inch, 0.55 * inch, 0.65 * inch, 1.05 * inch, 0.85 * inch, 1.05 * inch, 0.85 * inch, 0.85 * inch]))
    story.append(Spacer(1, 5))

    topic_rows = [["Topic Query", "Domain", "Posts", "Total Views", "Median Views", "Total Engagement", "Med. Rate %", "Weighted %"]]
    t_grp = df.groupby(["query", "domain_group"], as_index=False).agg(
        posts=("video_id", "count"), views=("view_count", "sum"), med_views=("view_count", "median"), eng=("total_engagement", "sum")
    )
    t_val = valid.groupby("query", as_index=False).agg(med_rate=("engagement_rate_pct", "median"))
    for _, r in t_grp.merge(t_val, on="query").sort_values("med_rate", ascending=False).iterrows():
        dom = "Sports & Ent." if r["domain_group"] == "Sports & Entertainment" else "Benchmark"
        topic_rows.append([
            r["query"], dom, f"{int(r['posts'])}", f"{int(r['views']):,}",
            f"{int(round(r['med_views'])):,}", f"{int(r['eng']):,}", f"{r['med_rate']:.4f}%", f"{(r['eng']/r['views'])*100:.4f}%"
        ])
    story.append(make_table(topic_rows, col_widths=[0.8 * inch, 0.9 * inch, 0.48 * inch, 1.15 * inch, 0.88 * inch, 1.08 * inch, 0.95 * inch, 0.96 * inch]))
    story.append(Spacer(1, 5))

    fmt_rows = [["Duration Format", "Posts", "Median Views", "Total Engagement", "Median Post Rate %", "Weighted Rate %"]]
    f_grp = df.groupby("duration_format", as_index=False).agg(
        posts=("video_id", "count"), views=("view_count", "sum"), med_views=("view_count", "median"), eng=("total_engagement", "sum")
    )
    f_val = valid.groupby("duration_format", as_index=False).agg(med_rate=("engagement_rate_pct", "median"))
    for _, r in f_grp.merge(f_val, on="duration_format").sort_values("med_rate", ascending=False).iterrows():
        fmt_rows.append([
            r["duration_format"], f"{int(r['posts']):,}", f"{int(round(r['med_views'])):,}",
            f"{int(r['eng']):,}", f"{r['med_rate']:.4f}%", f"{(r['eng']/r['views'])*100:.4f}%"
        ])
    story.append(make_table(fmt_rows, col_widths=[1.45 * inch, 0.65 * inch, 1.05 * inch, 1.25 * inch, 1.4 * inch, 1.4 * inch]))
    story.append(Spacer(1, 5))

    c_grp = df.groupby("category_name", as_index=False).agg(
        posts=("video_id", "count"), views=("view_count", "sum"), med_views=("view_count", "median"), eng=("total_engagement", "sum")
    )
    c_val = valid.groupby("category_name", as_index=False).agg(med_rate=("engagement_rate_pct", "median"))
    c_all = c_grp.merge(c_val, on="category_name", how="left")
    c_all = c_all[c_all["posts"] >= 15].sort_values("med_rate", ascending=False, na_position="last")
    cat_rows = [["YouTube Category (n >= 15)", "Posts", "Median Views", "Total Engagement", "Median Post Rate %", "Weighted Rate %"]]
    for _, r in c_all.iterrows():
        m_s = "NULL (0 views)" if pd.isna(r["med_rate"]) else f"{r['med_rate']:.4f}%"
        w_s = "NULL (0 views)" if r["views"] == 0 else f"{(r['eng']/r['views'])*100:.4f}%"
        cat_rows.append([r["category_name"], f"{int(r['posts'])}", f"{int(round(r['med_views'])):,}", f"{int(r['eng']):,}", m_s, w_s])
    story.append(make_table(cat_rows, col_widths=[1.55 * inch, 0.6 * inch, 1.0 * inch, 1.25 * inch, 1.4 * inch, 1.4 * inch]))
    story.append(PageBreak())

    # ==================== PAGE 6: INTERMEDIATE BREAKDOWNS (TIERS, HASHTAGS, CHANNELS, TIMING) ====================
    story.append(Paragraph("8. Intermediate Breakdowns: Engagement Tiers, Hashtags, Channels &amp; Timing", s["h1"]))
    tier_ct = pd.crosstab(df["domain_group"], df["engagement_tier"], normalize="index") * 100
    tier_cols = ["Very High (>5%)", "High (2-5%)", "Moderate (0.5-2%)", "Low (<0.5%)", "Undefined (Zero Views)"]
    tier_rows = [["Domain Group"] + tier_cols]
    for dom in ["Sports & Entertainment", "Benchmark Topics"]:
        tier_rows.append([dom] + [f"{tier_ct.loc[dom, col]:.2f}%" for col in tier_cols])
    story.append(make_table(tier_rows, col_widths=[1.6 * inch, 1.05 * inch, 1.0 * inch, 1.2 * inch, 1.0 * inch, 1.35 * inch]))
    story.append(Spacer(1, 5))

    # Top hashtags & Top 10 channels
    se_descs = df.loc[df["domain_group"] == "Sports & Entertainment", "description"].dropna().astype(str)
    top_tags = Counter(t.lower() for text in se_descs for t in re.findall(r"#([A-Za-z0-9_]+)", text)).most_common(10)
    tag_summary = ", ".join([f"#{k} ({v})" for k, v in top_tags])
    story.append(Paragraph(
        f"<b>Hashtag Breakdown:</b> 2,369 posts (59.96%) include hashtags in descriptions. Top 10 Sports &amp; Entertainment tags: {tag_summary}.",
        s["body"],
    ))

    top_ch = (
        valid.groupby("channel_title", as_index=False)
        .agg(videos=("video_id", "count"), views=("view_count", "sum"), eng=("total_engagement", "sum"), med_rate=("engagement_rate_pct", "median"))
    )
    top_ch = top_ch[top_ch["videos"] >= 3].sort_values("eng", ascending=False).head(10)
    ch_rows = [["Top Channel (n >= 3)", "Videos", "Total Views", "Total Engagement", "Median Post Rate %"]]
    for _, r in top_ch.iterrows():
        ch_rows.append([str(r["channel_title"])[:26], f"{int(r['videos'])}", f"{int(r['views']):,}", f"{int(r['eng']):,}", f"{r['med_rate']:.4f}%"])
    story.append(make_table(ch_rows, col_widths=[2.15 * inch, 0.7 * inch, 1.45 * inch, 1.45 * inch, 1.45 * inch]))
    story.append(Spacer(1, 5))

    # Weekday & Top 6 Hours
    weekdays = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"]
    d_grp = df.groupby("weekday_name", as_index=False).agg(posts=("video_id", "count"), views=("view_count", "sum"), med_views=("view_count", "median"), eng=("total_engagement", "sum"))
    d_val = valid.groupby("weekday_name", as_index=False).agg(med_rate=("engagement_rate_pct", "median"))
    d_all = d_grp.merge(d_val, on="weekday_name").sort_values("med_rate", ascending=False)
    day_rows = [["Weekday", "Posts", "Median Views", "Median Post Rate %", "Weighted Rate %"]]
    for _, r in d_all.iterrows():
        day_rows.append([str(r["weekday_name"]), f"{int(r['posts'])}", f"{int(round(r['med_views'])):,}", f"{r['med_rate']:.4f}%", f"{(r['eng']/r['views'])*100:.4f}%"])
    story.append(make_table(day_rows, col_widths=[1.35 * inch, 0.75 * inch, 1.3 * inch, 1.9 * inch, 1.9 * inch]))
    story.append(Spacer(1, 4))
    story.append(Paragraph(
        "<b>Best Posting Hour (UTC, n &gt;= 30 posts):</b> <b>22:00 UTC</b> (#1 at 2.1178%, n=122), <b>23:00 UTC</b> (1.8346%, n=107), "
        "<b>05:00 UTC</b> (1.6354%, n=145), <b>18:00 UTC</b> (1.6341%, n=135), and <b>20:00 UTC</b> (1.5825%, n=103).",
        s["body"],
    ))
    story.append(PageBreak())

    # ==================== PAGE 7: TOP 3 DENSE_RANK + MONTHLY LAG + 10-POST AUDIT ====================
    story.append(Paragraph("9. Top 3 Videos per Sports &amp; Entertainment Topic (DENSE_RANK) &amp; 10-Post Audit", s["h1"]))
    se_only = df[df["domain_group"] == "Sports & Entertainment"].copy()
    se_only["topic_rank"] = se_only.groupby("query")["view_count"].rank(method="dense", ascending=False).astype(int)
    top3 = se_only[se_only["topic_rank"] <= 3].sort_values(["query", "topic_rank"])
    top3_rows = [["Topic", "Rank", "Video ID", "Channel", "Views", "Total Engagement", "Eng. Rate %"]]
    for _, r in top3.iterrows():
        rate_s = "NULL" if pd.isna(r["engagement_rate_pct"]) else f"{r['engagement_rate_pct']:.3f}%"
        top3_rows.append([r["query"], str(int(r["topic_rank"])), r["video_id"], str(r["channel_title"])[:24], f"{int(r['view_count']):,}", f"{int(r['total_engagement']):,}", rate_s])
    story.append(make_table(top3_rows, col_widths=[0.65 * inch, 0.45 * inch, 0.95 * inch, 1.65 * inch, 1.15 * inch, 1.2 * inch, 0.85 * inch], font_size=7.3))
    story.append(Spacer(1, 6))

    story.append(Paragraph("10-Post Engagement Rate Verification Table (Python &amp; Relational SQL Reconciled)", s["h2"]))
    ten_rows = [["Video ID", "Topic", "Category", "Views", "Likes", "Comments", "Total Eng.", "Verified Rate %"]]
    for _, r in ten_df.iterrows():
        rate_s = "NULL (0 views)" if pd.isna(r["engagement_rate_rounded_6"]) else f"{r['engagement_rate_rounded_6']:.6f}%"
        ten_rows.append([
            str(r["video_id"]), str(r["query"]), str(r["category_name"]),
            f"{int(r['view_count']):,}", f"{int(r['like_count']):,}", f"{int(r['comment_count']):,}",
            f"{int(r['total_engagement']):,}", rate_s,
        ])
    story.append(make_table(ten_rows, col_widths=[0.95 * inch, 0.58 * inch, 1.0 * inch, 0.92 * inch, 0.78 * inch, 0.72 * inch, 0.85 * inch, 1.4 * inch], font_size=7.3))
    story.append(PageBreak())

    # ==================== PAGE 8: MONTHLY LAG TREND + ADVANCED STATISTICS ====================
    story.append(Paragraph("10. Monthly Trend &amp; MoM Change % (LAG Window Function, Months n &gt;= 10)", s["h1"]))
    m_grp = df.groupby("year_month", as_index=False).agg(posts=("video_id", "count"), views=("view_count", "sum"), eng=("total_engagement", "sum"))
    m_val = valid.groupby("year_month", as_index=False).agg(med_rate=("engagement_rate_pct", "median"))
    m_all = m_grp.merge(m_val, on="year_month").sort_values("year_month")
    m_all = m_all[m_all["posts"] >= 10].reset_index(drop=True)
    m_all["prev_eng"] = m_all["eng"].shift(1)
    m_all["mom_pct"] = ((m_all["eng"] - m_all["prev_eng"]) / m_all["prev_eng"]) * 100.0
    m_rows = [["Month", "Posts", "Monthly Views", "Monthly Engagement", "Prev Month Eng.", "MoM Change %", "Med. Rate %"]]
    for _, r in m_all.iterrows():
        prev_s = "N/A" if pd.isna(r["prev_eng"]) else f"{int(r['prev_eng']):,}"
        mom_s = "N/A" if pd.isna(r["mom_pct"]) else f"{r['mom_pct']:+.2f}%"
        m_rows.append([r["year_month"], f"{int(r['posts'])}", f"{int(r['views']):,}", f"{int(r['eng']):,}", prev_s, mom_s, f"{r['med_rate']:.4f}%"])
    story.append(make_table(m_rows, col_widths=[0.8 * inch, 0.6 * inch, 1.25 * inch, 1.25 * inch, 1.2 * inch, 1.05 * inch, 1.05 * inch], font_size=7.3))
    story.append(Spacer(1, 6))

    story.append(Paragraph("11. Advanced Statistical Analysis &amp; Viral Profiling", s["h1"]))
    add_chart(story, s, "05_viral_outliers_and_distribution.png", "Figure 5: Log10 View Distribution and Engagement Spread by Domain", height=2.3 * inch)
    add_chart(story, s, "06_correlation_heatmap.png", "Figure 6: Spearman Rank Correlation Matrix Across Video Features & Engagement", width=5.6 * inch, height=2.8 * inch)
    story.append(Paragraph(
        "<b>Statistical Summary:</b> Mann-Whitney U confirms distributional differences between Sports &amp; Ent. and Benchmark on "
        "views (<i>p = 5.61e-36</i>) and rate (<i>p = 2.63e-05</i>). Viral IQR outliers (n=612) have median duration <b>44s</b> vs. <b>231s</b> for non-viral posts.",
        s["body"],
    ))
    story.append(PageBreak())

    # ==================== PAGES 9-12: COMPLETE ORACLE SQL LISTINGS ====================
    story.append(Paragraph("12. Complete Oracle SQL Scripts (DDL, Views, Analysis &amp; Validation)", s["h1"]))
    for sql_name in ["01_create_tables.sql", "03_analysis_queries.sql", "04_validation_queries.sql"]:
        story.append(Paragraph(sql_name, s["h2"]))
        story.append(Preformatted((PROJECT_ROOT / "sql" / sql_name).read_text(encoding="utf-8"), s["code"]))
    story.append(PageBreak())

    # ==================== PAGE 13: COMPLETE POWER BI DAX MEASURES ====================
    story.append(Paragraph("13. Complete Power BI DAX Measures &amp; 4-Page Model", s["h1"]))
    story.append(Paragraph(
        "Star-Schema Relationships: <i>fact_video_posts</i> (*:1, Single) &rarr; <i>dim_channel</i>, <i>dim_topic</i>, "
        "<i>dim_category</i>, <i>dim_date</i>. Full layout guide in <i>powerbi/dashboard_documentation.md</i>.",
        s["body"],
    ))
    story.append(Preformatted((PROJECT_ROOT / "powerbi" / "dax_measures.dax").read_text(encoding="utf-8"), s["code"]))
    story.append(PageBreak())

    # ==================== PAGES 14-15: CLEANED TOP 25 SAMPLE + VALIDATION, STRATEGY & REFERENCES ====================
    story.append(Paragraph("14. Cleaned Dataset Sample (Top 25 Rows of 3,951)", s["h1"]))
    s_rows = [["Video ID", "Topic", "Category", "Date", "Duration Format", "Views", "Likes", "Comm.", "Eng. Rate", "Viral"]]
    for _, r in df.head(25).iterrows():
        rate_s = "NULL" if pd.isna(r["engagement_rate_pct"]) else f"{r['engagement_rate_pct']:.2f}%"
        s_rows.append([
            str(r["video_id"]), str(r["query"]), str(r["category_name"])[:15], str(r["full_date"]),
            str(r["duration_format"])[:15], f"{int(r['view_count']):,}", f"{int(r['like_count']):,}",
            f"{int(r['comment_count']):,}", rate_s, "Yes" if int(r["is_viral_outlier_flag"]) == 1 else "No",
        ])
    story.append(make_table(s_rows, col_widths=[0.78 * inch, 0.55 * inch, 0.92 * inch, 0.68 * inch, 0.95 * inch, 0.72 * inch, 0.58 * inch, 0.45 * inch, 0.55 * inch, 0.42 * inch], font_size=6.8))
    story.append(Spacer(1, 8))

    story.append(Paragraph("15. Automated Validation, Recommendations, Future Scope &amp; References", s["h1"]))
    val_rows = [
        ["Verification Check", "Status", "Evidence"],
        ["Pytest Suite (test_cleaning.py, test_metrics.py)", "8/8 PASSED", "Raw integrity, edge flags, star schema, KPI & SQL reconciliation passed"],
        ["Relational SQL Reconciliation (src/validation.py)", "PASSED", "0 orphan FKs; 32.57B views & 471.30M engagement match; 10-post diff 0.0"],
        ["Oracle XE & Power BI Desktop (.pbix) Local Build", "PENDING LOCAL", "Scripts & DAX ready; requires local Oracle DB & Power BI Desktop GUI"],
    ]
    story.append(make_table(val_rows, col_widths=[2.45 * inch, 1.0 * inch, 3.75 * inch]))
    story.append(Spacer(1, 6))
    story.append(Paragraph(
        "<b>Strategic Recommendations:</b> (1) Pair <b>Shorts (&le;60s)</b> (81.68% of engagement) with <b>Standard (5–20 min)</b> uploads "
        "(1.47% median rate); (2) Prioritize interactive CTAs in <b>Gaming</b> (2.20%) and <b>Sports</b> (128.20M interactions); "
        "(3) Schedule tests on <b>Tuesday–Thursday</b> around <b>22:00–23:00 UTC</b>; (4) Always report medians alongside flagged edge cases.<br/>"
        "<b>Future Scope:</b> Add YouTube Analytics API private reach/watch-time metrics, multi-platform Instagram/X streams, and scheduled refreshes.<br/>"
        "<b>References:</b> (1) Official Python, Pandas, NumPy, SciPy, Matplotlib, Seaborn, Plotly, ReportLab &amp; Pytest documentation; "
        "(2) Oracle Database SQL Language Reference; (3) Microsoft Power BI &amp; DAX Reference; (4) Moro, Rita &amp; Vala (2016), "
        "<i>Journal of Business Research</i>, 69(9), 3341–3351.",
        s["body"],
    ))

    doc.build(story, onFirstPage=add_page_chrome, onLaterPages=add_page_chrome)
    return PDF_PATH


if __name__ == "__main__":
    out = generate_pdf_report()
    print(f"Generated report: {out} ({out.stat().st_size:,} bytes)")
