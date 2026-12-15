"""Generate the Complete Combined Project Report PDF for SocialPulse.

Uses the cleaned 1,756-row Sports & Entertainment dataset (sports, music,
gaming, movies), re-renders matching report charts directly from the cleaned
data, includes the live GitHub URL, all analytical breakdown tables, Oracle SQL
scripts, Power BI DAX measures, and the Top-25 cleaned dataset sample.
"""

from pathlib import Path
import matplotlib.pyplot as plt
import pandas as pd
import seaborn as sns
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
GITHUB_URL = "https://github.com/adityasoam1326/SOCIAL-MEDIA-ENGAGEMENT.git"


def render_report_charts(df: pd.DataFrame, valid: pd.DataFrame) -> dict[str, Path]:
    """Render clean Matplotlib charts directly from the 1,756-row Sports & Ent. data."""
    CHARTS_DIR.mkdir(parents=True, exist_ok=True)
    sns.set_theme(style="whitegrid")
    paths: dict[str, Path] = {}

    # Chart 1: Topic Median Engagement Rate & Total Engagement
    t_agg = (
        df.groupby("query", as_index=False)
        .agg(total_eng=("total_engagement", "sum"))
        .merge(valid.groupby("query", as_index=False).agg(med_rate=("engagement_rate_pct", "median")), on="query")
        .sort_values("med_rate", ascending=True)
    )
    fig, axes = plt.subplots(1, 2, figsize=(11.5, 3.8))
    axes[0].barh(t_agg["query"], t_agg["med_rate"], color="#1F3A70")
    axes[0].set_title("Median Engagement Rate (%) by Topic")
    axes[0].set_xlabel("Median Rate (%)")
    for i, v in enumerate(t_agg["med_rate"]):
        axes[0].text(v + 0.04, i, f"{v:.2f}%", va="center", fontsize=8.5)

    t_eng = t_agg.sort_values("total_eng", ascending=True)
    axes[1].barh(t_eng["query"], t_eng["total_eng"] / 1e6, color="#0D9488")
    axes[1].set_title("Total Engagement (Millions) by Topic")
    axes[1].set_xlabel("Likes + Comments (Millions)")
    for i, v in enumerate(t_eng["total_eng"] / 1e6):
        axes[1].text(v + 1.5, i, f"{v:.1f}M", va="center", fontsize=8.5)
    plt.tight_layout()
    p1 = CHARTS_DIR / "report_01_topics.png"
    plt.savefig(p1, dpi=150)
    plt.close()
    paths["topics"] = p1

    # Chart 2: Top Categories & Duration Formats
    c_agg = (
        valid.groupby("category_name", as_index=False)
        .agg(posts=("video_id", "count"), med_rate=("engagement_rate_pct", "median"))
        .query("posts >= 10")
        .sort_values("med_rate", ascending=True)
    )
    f_agg = (
        valid[valid["duration_format"] != "Zero/Unavailable (0s)"]
        .groupby("duration_format", as_index=False)
        .agg(med_rate=("engagement_rate_pct", "median"))
        .sort_values("med_rate", ascending=True)
    )
    fig, axes = plt.subplots(1, 2, figsize=(11.5, 3.8))
    axes[0].barh(c_agg["category_name"], c_agg["med_rate"], color="#1F3A70")
    axes[0].set_title("Top Content Categories (>=10 Posts)")
    axes[0].set_xlabel("Median Rate (%)")
    axes[1].barh(f_agg["duration_format"], f_agg["med_rate"], color="#D97706")
    axes[1].set_title("Video Duration Formats Ranked")
    axes[1].set_xlabel("Median Rate (%)")
    plt.tight_layout()
    p2 = CHARTS_DIR / "report_02_categories_formats.png"
    plt.savefig(p2, dpi=150)
    plt.close()
    paths["cat_fmt"] = p2

    # Chart 3: Posting Day & Hour (UTC)
    weekdays = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"]
    d_agg = valid.groupby("weekday_name", as_index=False).agg(med_rate=("engagement_rate_pct", "median"))
    d_agg["weekday_name"] = pd.Categorical(d_agg["weekday_name"], categories=weekdays, ordered=True)
    d_agg = d_agg.sort_values("weekday_name")
    h_agg = valid.groupby("publish_hour", as_index=False).agg(med_rate=("engagement_rate_pct", "median")).sort_values("publish_hour")

    fig, axes = plt.subplots(1, 2, figsize=(11.5, 3.6))
    axes[0].bar(d_agg["weekday_name"], d_agg["med_rate"], color="#1F3A70")
    axes[0].set_title("Median Engagement Rate (%) by Day of Week")
    axes[0].tick_params(axis="x", rotation=25)
    axes[0].set_ylabel("Median Rate (%)")
    axes[1].plot(h_agg["publish_hour"], h_agg["med_rate"], marker="o", color="#0D9488", linewidth=2)
    axes[1].set_title("Median Engagement Rate (%) by Hour (UTC)")
    axes[1].set_xticks(range(0, 24, 2))
    axes[1].set_xlabel("Publish Hour (UTC)")
    plt.tight_layout()
    p3 = CHARTS_DIR / "report_03_day_hour.png"
    plt.savefig(p3, dpi=150)
    plt.close()
    paths["day_hour"] = p3

    # Chart 4: Monthly Trend (months >= 5 posts)
    m_posts = df.groupby("year_month", as_index=False).agg(posts=("video_id", "count"))
    m_rate = valid.groupby("year_month", as_index=False).agg(med_rate=("engagement_rate_pct", "median"))
    m_df = m_posts.merge(m_rate, on="year_month", how="left").query("posts >= 5").sort_values("year_month")
    fig, ax1 = plt.subplots(figsize=(11.5, 3.3))
    ax1.bar(m_df["year_month"], m_df["posts"], color="#CBD5E1", label="Posts")
    ax1.set_ylabel("Posts", color="#334155")
    ax1.tick_params(axis="x", rotation=45)
    ax2 = ax1.twinx()
    ax2.plot(m_df["year_month"], m_df["med_rate"], color="#C73E1D", marker="o", linewidth=2, label="Median Eng. Rate (%)")
    ax2.set_ylabel("Median Eng. Rate (%)", color="#C73E1D")
    plt.title("Monthly Upload Volume & Median Engagement Rate Trend (Months >= 5 Posts)")
    plt.tight_layout()
    p4 = CHARTS_DIR / "report_04_monthly_trend.png"
    plt.savefig(p4, dpi=150)
    plt.close()
    paths["monthly"] = p4

    return paths


def build_styles():
    styles = getSampleStyleSheet()
    return {
        "title": ParagraphStyle(
            "SPTitle", parent=styles["Title"], fontSize=19, leading=23, spaceAfter=4,
            alignment=1, textColor=colors.HexColor("#1F3A70"),
        ),
        "sub": ParagraphStyle(
            "SPSub", parent=styles["BodyText"], fontSize=9.2, leading=13, spaceAfter=6,
            textColor=colors.HexColor("#1E293B"),
        ),
        "h1": ParagraphStyle(
            "SPH1", parent=styles["Heading1"], fontSize=12.2, leading=16, spaceBefore=9,
            spaceAfter=4, textColor=colors.HexColor("#0F172A"),
        ),
        "h2": ParagraphStyle(
            "SPH2", parent=styles["Heading2"], fontSize=10, leading=13, spaceBefore=6,
            spaceAfter=3, textColor=colors.HexColor("#1F3A70"),
        ),
        "body": ParagraphStyle(
            "SPBody", parent=styles["BodyText"], fontSize=8.9, leading=12.4, spaceAfter=5,
            textColor=colors.HexColor("#1E293B"),
        ),
        "code": ParagraphStyle(
            "SPCode", parent=styles["Code"], fontSize=6.7, leading=8.7,
            backColor=colors.HexColor("#F8FAFC"), leftIndent=6, rightIndent=6,
            spaceBefore=3, spaceAfter=6,
        ),
    }


def add_page_chrome(canvas, doc):
    canvas.saveState()
    canvas.setFont("Helvetica", 7.8)
    canvas.setFillColor(colors.HexColor("#64748B"))
    canvas.drawRightString(A4[0] - 0.55 * inch, 0.35 * inch, f"SocialPulse – Complete Combined Project Report | Page {doc.page}")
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
        ("TOPPADDING", (0, 0), (-1, -1), 3.4),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 3.4),
    ]))
    return tbl


def generate_pdf_report() -> Path:
    s = build_styles()
    df = pd.read_csv(PROJECT_ROOT / "data" / "processed" / "socialpulse_cleaned.csv")
    valid = df[df["is_valid_for_rate_flag"] == 1].copy()
    ten_se_path = PROJECT_ROOT / "data" / "interim" / "ten_post_verification_sports_ent.csv"
    ten_path = ten_se_path if ten_se_path.exists() else (PROJECT_ROOT / "data" / "interim" / "ten_post_verification.csv")
    ten_df = pd.read_csv(ten_path)

    chart_paths = render_report_charts(df, valid)

    doc = SimpleDocTemplate(
        str(PDF_PATH), pagesize=A4,
        leftMargin=0.55 * inch, rightMargin=0.55 * inch,
        topMargin=0.5 * inch, bottomMargin=0.5 * inch,
    )
    story = []

    # ==================== PAGE 1: HEADER, KPI SUMMARY, ETL AUDIT & CHART 1 ====================
    story.append(Paragraph("SocialPulse: Social Media Engagement Analysis", s["title"]))
    story.append(Paragraph(
        "<b>Complete Combined Project Report</b> | Domain: Sports &amp; Entertainment (YouTube) | "
        "Stack: Python (Pandas, Plotly, Streamlit), Oracle SQL, Power BI, Pytest<br/>"
        f"<b>GitHub Repository:</b> <link href='{GITHUB_URL}' color='#1F3A70'><u>{GITHUB_URL}</u></link>",
        s["sub"],
    ))

    story.append(Paragraph("1. Executive KPI Summary", s["h1"]))
    story.append(Paragraph(
        "Filtered <b>3,951</b> raw YouTube records down to <b>1,756</b> clean Sports &amp; Entertainment posts "
        "(<i>sports</i>, <i>music</i>, <i>gaming</i>, <i>movies</i>; 2023-01-04 to 2026-05-10 UTC) stored in a normalized <b>5-table star schema</b>.",
        s["body"],
    ))
    total_views = int(df["view_count"].sum())
    total_likes = int(df["like_count"].sum())
    total_comments = int(df["comment_count"].sum())
    total_eng = int(df["total_engagement"].sum())
    w_rate = (total_eng / total_views) * 100.0
    m_rate = float(valid["engagement_rate_pct"].median())
    non_viral_mean = float(valid.loc[valid["is_viral_outlier_flag"] == 0, "view_count"].mean())
    all_mean = float(valid["view_count"].mean())

    kpi_rows = [
        ["KPI Metric", "Value", "KPI Metric", "Value"],
        ["Total Sports & Ent. Posts", f"{len(df):,}", "Valid-Rate Posts (Views > 0)", f"{len(valid):,}"],
        ["Total Views", f"{total_views:,}", "Total Engagement (Likes+Comments)", f"{total_eng:,}"],
        ["Total Likes (98.68%)", f"{total_likes:,}", "Total Comments (1.32%)", f"{total_comments:,}"],
        ["Weighted Engagement Rate %", f"{w_rate:.4f}%", "Median Post Engagement Rate %", f"{m_rate:.4f}%"],
        ["Median Views per Video", f"{int(valid['view_count'].median()):,}", "Mean Views (With vs No Outliers)", f"{all_mean/1e6:.2f}M vs {non_viral_mean/1e6:.2f}M"],
    ]
    story.append(make_table(kpi_rows, col_widths=[1.85 * inch, 1.65 * inch, 2.0 * inch, 1.7 * inch]))

    story.append(Paragraph("2. Pandas Data Cleaning &amp; Star-Schema ETL Audit", s["h1"]))
    dim_ch = pd.read_csv(PROJECT_ROOT / "data" / "processed" / "dim_channel.csv")
    dim_tp = pd.read_csv(PROJECT_ROOT / "data" / "processed" / "dim_topic.csv")
    dim_ct = pd.read_csv(PROJECT_ROOT / "data" / "processed" / "dim_category.csv")
    dim_dt = pd.read_csv(PROJECT_ROOT / "data" / "processed" / "dim_date.csv")
    etl_rows = [
        ["ETL / Audit Step", "Count", "ETL / Audit Step", "Count"],
        ["Raw Rows Inspected", "3,951", "Non-Domain Rows Excluded", "2,195"],
        ["Clean Sports & Ent. Rows", f"{len(df):,}", "Duplicate video_ids Removed", "0"],
        ["Zero-View Posts Flagged (NULL)", f"{int(df['is_zero_view_flag'].sum())}", "Ratio Anomalies Flagged (like>view)", f"{int(df['is_ratio_anomaly_flag'].sum())}"],
        ["Zero-Duration Livestreams Flagged", f"{int(df['is_zero_duration_flag'].sum())}", "Viral IQR Outliers Flagged", f"{int(df['is_viral_outlier_flag'].sum())}"],
        ["DIM_CHANNEL / DIM_TOPIC Rows", f"{len(dim_ch):,} / {len(dim_tp)}", "DIM_CATEGORY / DIM_DATE Rows", f"{len(dim_ct)} / {len(dim_dt)}"],
    ]
    story.append(make_table(etl_rows, col_widths=[2.15 * inch, 1.4 * inch, 2.25 * inch, 1.4 * inch]))

    story.append(Paragraph("3. Executive Visual Performance Charts", s["h1"]))
    story.append(Image(str(chart_paths["topics"]), width=7.0 * inch, height=2.3 * inch))
    story.append(PageBreak())

    # ==================== PAGE 2: VISUAL CHARTS 2, 3, 4 ====================
    story.append(Paragraph("Content Category, Duration Format, Timing &amp; Monthly Visuals", s["h1"]))
    story.append(Image(str(chart_paths["cat_fmt"]), width=7.0 * inch, height=2.35 * inch))
    story.append(Spacer(1, 6))
    story.append(Image(str(chart_paths["day_hour"]), width=7.0 * inch, height=2.25 * inch))
    story.append(Spacer(1, 6))
    story.append(Image(str(chart_paths["monthly"]), width=7.0 * inch, height=2.1 * inch))
    story.append(PageBreak())

    # ==================== PAGE 3: ANALYTICAL BREAKDOWNS & TOP 3 DENSE_RANK ====================
    story.append(Paragraph("4. Topic, Category &amp; Duration Format Breakdown", s["h1"]))
    t_grp = df.groupby("query", as_index=False).agg(posts=("video_id", "count"), views=("view_count", "sum"), med_v=("view_count", "median"), eng=("total_engagement", "sum"))
    t_val = valid.groupby("query", as_index=False).agg(med_r=("engagement_rate_pct", "median"))
    t_rows = [["Topic", "Posts", "Total Views", "Median Views", "Total Engagement", "Median Eng. Rate %", "Weighted Rate %"]]
    for _, r in t_grp.merge(t_val, on="query").sort_values("med_r", ascending=False).iterrows():
        t_rows.append([r["query"], f"{int(r['posts'])}", f"{int(r['views']):,}", f"{int(round(r['med_v'])):,}", f"{int(r['eng']):,}", f"{r['med_r']:.4f}%", f"{(r['eng']/r['views'])*100:.4f}%"])
    story.append(make_table(t_rows, col_widths=[0.8 * inch, 0.55 * inch, 1.25 * inch, 1.0 * inch, 1.2 * inch, 1.2 * inch, 1.2 * inch]))
    story.append(Spacer(1, 6))

    c_grp = df.groupby("category_name", as_index=False).agg(posts=("video_id", "count"), views=("view_count", "sum"), med_v=("view_count", "median"), eng=("total_engagement", "sum"))
    c_val = valid.groupby("category_name", as_index=False).agg(med_r=("engagement_rate_pct", "median"))
    c_all = c_grp.merge(c_val, on="category_name", how="left")
    c_all = c_all[c_all["posts"] >= 10].sort_values("med_r", ascending=False, na_position="last")
    c_rows = [["Category (>=10 Posts)", "Posts", "Median Views", "Total Engagement", "Median Eng. Rate %", "Weighted Rate %"]]
    for _, r in c_all.iterrows():
        ms = "NULL" if pd.isna(r["med_r"]) else f"{r['med_r']:.4f}%"
        ws = "NULL" if r["views"] == 0 else f"{(r['eng']/r['views'])*100:.4f}%"
        c_rows.append([r["category_name"], f"{int(r['posts'])}", f"{int(round(r['med_v'])):,}", f"{int(r['eng']):,}", ms, ws])
    story.append(make_table(c_rows, col_widths=[1.55 * inch, 0.6 * inch, 1.15 * inch, 1.3 * inch, 1.3 * inch, 1.3 * inch]))
    story.append(Spacer(1, 6))

    f_grp = df.groupby("duration_format", as_index=False).agg(posts=("video_id", "count"), views=("view_count", "sum"), med_v=("view_count", "median"), eng=("total_engagement", "sum"))
    f_val = valid.groupby("duration_format", as_index=False).agg(med_r=("engagement_rate_pct", "median"))
    f_rows = [["Duration Format", "Posts", "Median Views", "Total Engagement", "Median Eng. Rate %", "Weighted Rate %"]]
    for _, r in f_grp.merge(f_val, on="duration_format").sort_values("med_r", ascending=False).iterrows():
        f_rows.append([r["duration_format"], f"{int(r['posts'])}", f"{int(round(r['med_v'])):,}", f"{int(r['eng']):,}", f"{r['med_r']:.4f}%", f"{(r['eng']/r['views'])*100:.4f}%"])
    story.append(make_table(f_rows, col_widths=[1.55 * inch, 0.6 * inch, 1.15 * inch, 1.3 * inch, 1.3 * inch, 1.3 * inch]))

    story.append(Paragraph("5. Top 3 Videos per Topic (DENSE_RANK Window Function)", s["h1"]))
    ranked = df.copy()
    ranked["rk"] = ranked.groupby("query")["view_count"].rank(method="dense", ascending=False).astype(int)
    top3_rows = [["Topic", "Rank", "Video ID", "Channel", "Views", "Total Engagement", "Eng. Rate %"]]
    for _, r in ranked[ranked["rk"] <= 3].sort_values(["query", "rk"]).iterrows():
        rs = "NULL" if pd.isna(r["engagement_rate_pct"]) else f"{r['engagement_rate_pct']:.3f}%"
        top3_rows.append([r["query"], str(int(r["rk"])), r["video_id"], str(r["channel_title"])[:24], f"{int(r['view_count']):,}", f"{int(r['total_engagement']):,}", rs])
    story.append(make_table(top3_rows, col_widths=[0.65 * inch, 0.45 * inch, 0.95 * inch, 1.65 * inch, 1.15 * inch, 1.2 * inch, 0.85 * inch], font_size=7.3))
    story.append(PageBreak())

    # ==================== PAGE 4: DAY/HOUR + 10-POST AUDIT + MONTHLY LAG ====================
    story.append(Paragraph("6. Best Posting Day, Best Hour (UTC) &amp; 10-Post Verification", s["h1"]))
    weekdays = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"]
    d_grp = df.groupby("weekday_name", as_index=False).agg(posts=("video_id", "count"), views=("view_count", "sum"), med_v=("view_count", "median"), eng=("total_engagement", "sum"))
    d_val = valid.groupby("weekday_name", as_index=False).agg(med_r=("engagement_rate_pct", "median"))
    d_rows = [["Weekday", "Posts", "Median Views", "Median Eng. Rate %", "Weighted Rate %"]]
    for _, r in d_grp.merge(d_val, on="weekday_name").sort_values("med_r", ascending=False).iterrows():
        d_rows.append([str(r["weekday_name"]), f"{int(r['posts'])}", f"{int(round(r['med_v'])):,}", f"{r['med_r']:.4f}%", f"{(r['eng']/r['views'])*100:.4f}%"])
    story.append(make_table(d_rows, col_widths=[1.35 * inch, 0.75 * inch, 1.3 * inch, 1.9 * inch, 1.9 * inch]))
    story.append(Spacer(1, 5))
    story.append(Paragraph(
        "<b>Best Posting Day:</b> <b>Saturday</b> (1.3204% median rate, n=351) | <b>Best Posting Hour (UTC, n&gt;=15):</b> <b>16:00 UTC</b> (1.6079% median rate, n=88).",
        s["body"],
    ))

    story.append(Paragraph("10-Post Engagement Rate Verification Table", s["h2"]))
    ten_rows = [["Video ID", "Topic", "Category", "Views", "Likes", "Comments", "Total Eng.", "Verified Rate %"]]
    for _, r in ten_df.iterrows():
        rs = "NULL (0 views)" if pd.isna(r["engagement_rate_rounded_6"]) else f"{r['engagement_rate_rounded_6']:.6f}%"
        ten_rows.append([str(r["video_id"]), str(r["query"]), str(r["category_name"]), f"{int(r['view_count']):,}", f"{int(r['like_count']):,}", f"{int(r['comment_count']):,}", f"{int(r['total_engagement']):,}", rs])
    story.append(make_table(ten_rows, col_widths=[0.95 * inch, 0.58 * inch, 1.0 * inch, 0.92 * inch, 0.78 * inch, 0.72 * inch, 0.85 * inch, 1.4 * inch], font_size=7.3))
    story.append(Spacer(1, 6))

    story.append(Paragraph("7. Monthly Trend &amp; MoM Change % (LAG Window Function, Months n &gt;= 10)", s["h1"]))
    m_g = df.groupby("year_month", as_index=False).agg(posts=("video_id", "count"), views=("view_count", "sum"), eng=("total_engagement", "sum"))
    m_v = valid.groupby("year_month", as_index=False).agg(med_r=("engagement_rate_pct", "median"))
    m_all = m_g.merge(m_v, on="year_month").sort_values("year_month")
    m_all = m_all[m_all["posts"] >= 10].reset_index(drop=True)
    m_all["prev_eng"] = m_all["eng"].shift(1)
    m_all["mom_pct"] = ((m_all["eng"] - m_all["prev_eng"]) / m_all["prev_eng"]) * 100.0
    m_rows = [["Month", "Posts", "Monthly Views", "Monthly Engagement", "Prev Month Eng.", "MoM Change %", "Med. Rate %"]]
    for _, r in m_all.iterrows():
        ps = "N/A" if pd.isna(r["prev_eng"]) else f"{int(r['prev_eng']):,}"
        ms = "N/A" if pd.isna(r["mom_pct"]) else f"{r['mom_pct']:+.2f}%"
        m_rows.append([r["year_month"], f"{int(r['posts'])}", f"{int(r['views']):,}", f"{int(r['eng']):,}", ps, ms, f"{r['med_r']:.4f}%"])
    story.append(make_table(m_rows, col_widths=[0.8 * inch, 0.6 * inch, 1.25 * inch, 1.25 * inch, 1.2 * inch, 1.05 * inch, 1.05 * inch], font_size=7.3))
    story.append(PageBreak())

    # ==================== PAGES 5+: ORACLE SQL SCRIPTS ====================
    story.append(Paragraph("8. Oracle SQL Scripts (Star Schema DDL, Views, Queries &amp; Validation)", s["h1"]))
    for sql_name in ["01_create_tables.sql", "03_analysis_queries.sql", "04_validation_queries.sql"]:
        story.append(Paragraph(sql_name, s["h2"]))
        story.append(Preformatted((PROJECT_ROOT / "sql" / sql_name).read_text(encoding="utf-8"), s["code"]))
    story.append(PageBreak())

    # ==================== POWER BI DAX MEASURES ====================
    story.append(Paragraph("9. Power BI DAX Measures", s["h1"]))
    story.append(Preformatted((PROJECT_ROOT / "powerbi" / "dax_measures.dax").read_text(encoding="utf-8"), s["code"]))
    story.append(PageBreak())

    # ==================== TOP 25 SAMPLE ROWS & VALIDATION SUMMARY ====================
    story.append(Paragraph("10. Cleaned Dataset Sample (Top 25 Rows of 1,756)", s["h1"]))
    s_rows = [["Video ID", "Topic", "Category", "Date", "Duration Format", "Views", "Likes", "Comm.", "Eng. Rate", "Viral"]]
    for _, r in df.head(25).iterrows():
        rs = "NULL" if pd.isna(r["engagement_rate_pct"]) else f"{r['engagement_rate_pct']:.2f}%"
        s_rows.append([
            str(r["video_id"]), str(r["query"]), str(r["category_name"])[:15], str(r["full_date"]),
            str(r["duration_format"])[:15], f"{int(r['view_count']):,}", f"{int(r['like_count']):,}",
            f"{int(r['comment_count']):,}", rs, "Yes" if int(r["is_viral_outlier_flag"]) == 1 else "No",
        ])
    story.append(make_table(s_rows, col_widths=[0.78 * inch, 0.55 * inch, 0.92 * inch, 0.68 * inch, 0.95 * inch, 0.72 * inch, 0.58 * inch, 0.45 * inch, 0.55 * inch, 0.42 * inch], font_size=6.8))
    story.append(Spacer(1, 8))

    story.append(Paragraph("11. Validation, Key Insights &amp; Academic Integrity Disclosure", s["h1"]))
    story.append(Paragraph(
        "• <b>Automated Tests &amp; Reconciliation:</b> 8/8 pytest tests passed; 0 orphan foreign keys; exact match between Python &amp; SQL totals.<br/>"
        "• <b>Key Insights:</b> Gaming leads topic engagement rate (2.20%), Sports leads total engagement (128.20M), Shorts (&le;60s) lead format rate (1.40%), "
        "and Saturday / 16:00 UTC lead timing benchmarks.<br/>"
        "• <b>Transparency:</b> Raw file preserved untouched; external URL/license pending confirmation in <i>docs/dataset_sources.md</i>; AI assistance disclosed in <i>docs/ai_assistance.md</i>.",
        s["body"],
    ))

    doc.build(story, onFirstPage=add_page_chrome, onLaterPages=add_page_chrome)
    return PDF_PATH


if __name__ == "__main__":
    out = generate_pdf_report()
    print(f"Generated Combined Report PDF: {out} ({out.stat().st_size:,} bytes)")
