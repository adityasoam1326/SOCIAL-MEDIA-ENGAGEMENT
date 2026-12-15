"""Build a self-contained, 4-tab interactive HTML dashboard for SocialPulse.

Uses Plotly (bundled offline) and cleaned processed data so beginners can open
one file in any browser and explore all KPIs, filters, charts, the 10-post
verification table, and the data-quality audit without running a server.
"""

from collections import Counter
import html
import json
from pathlib import Path
import re
import numpy as np
import pandas as pd
from plotly.offline import get_plotlyjs

PROJECT_ROOT = Path(__file__).resolve().parents[1]
PROCESSED_CSV = PROJECT_ROOT / "data" / "processed" / "socialpulse_cleaned.csv"
TEN_POST_CSV = PROJECT_ROOT / "data" / "interim" / "ten_post_verification.csv"
OUT_HTML = PROJECT_ROOT / "reports" / "SocialPulse_Dashboard.html"


def _compute_slice_payload(df_slice: pd.DataFrame) -> dict:
    """Compute pre-aggregated KPI cards and chart series for a filter slice."""
    valid = df_slice[df_slice["is_valid_for_rate_flag"] == 1]
    total_posts = int(len(df_slice))
    valid_posts = int(len(valid))
    total_views = int(df_slice["view_count"].sum())
    total_likes = int(df_slice["like_count"].sum())
    total_comments = int(df_slice["comment_count"].sum())
    total_eng = int(df_slice["total_engagement"].sum())
    weighted_rate = round((total_eng / total_views) * 100.0, 4) if total_views > 0 else 0.0
    median_rate = round(float(valid["engagement_rate_pct"].median()), 4) if valid_posts > 0 else 0.0
    median_views = round(float(df_slice["view_count"].median()), 1) if total_posts > 0 else 0.0
    zero_views = int(df_slice["is_zero_view_flag"].sum())
    zero_dur = int(df_slice["is_zero_duration_flag"].sum())

    # Topic breakdown
    topic_grp = (
        df_slice.groupby(["query", "domain_group"], as_index=False)
        .agg(
            total_posts=("video_id", "count"),
            total_views=("view_count", "sum"),
            median_views=("view_count", "median"),
            total_engagement=("total_engagement", "sum"),
        )
    )
    topic_valid = (
        valid.groupby("query", as_index=False)
        .agg(median_rate=("engagement_rate_pct", "median"))
    )
    topic_tbl = topic_grp.merge(topic_valid, on="query", how="left").fillna(0.0)
    topic_tbl = topic_tbl.sort_values("median_rate", ascending=True)

    # Monthly trend (months with >= 5 posts in slice)
    month_grp = (
        df_slice.groupby("year_month", as_index=False)
        .agg(total_posts=("video_id", "count"), total_engagement=("total_engagement", "sum"))
    )
    month_valid = (
        valid.groupby("year_month", as_index=False)
        .agg(median_rate=("engagement_rate_pct", "median"))
    )
    month_tbl = month_grp.merge(month_valid, on="year_month", how="left")
    month_tbl = month_tbl[month_tbl["total_posts"] >= 5].sort_values("year_month").fillna(0.0)

    # Category ranking (top 10 with >= 10 posts in slice)
    cat_grp = (
        df_slice.groupby("category_name", as_index=False)
        .agg(total_posts=("video_id", "count"), total_engagement=("total_engagement", "sum"))
    )
    cat_valid = (
        valid.groupby("category_name", as_index=False)
        .agg(median_rate=("engagement_rate_pct", "median"))
    )
    cat_tbl = cat_grp.merge(cat_valid, on="category_name", how="inner")
    cat_tbl = cat_tbl[cat_tbl["total_posts"] >= 10].sort_values("median_rate", ascending=True).tail(10)

    # Duration format
    fmt_grp = (
        df_slice[df_slice["duration_format"] != "Zero/Unavailable (0s)"]
        .groupby("duration_format", as_index=False)
        .agg(total_posts=("video_id", "count"), total_engagement=("total_engagement", "sum"), median_views=("view_count", "median"))
    )
    fmt_valid = (
        valid[valid["duration_format"] != "Zero/Unavailable (0s)"]
        .groupby("duration_format", as_index=False)
        .agg(median_rate=("engagement_rate_pct", "median"))
    )
    fmt_tbl = fmt_grp.merge(fmt_valid, on="duration_format", how="left").fillna(0.0).sort_values("median_rate", ascending=True)

    # Day & Hour
    weekdays = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"]
    day_valid = (
        valid.groupby("weekday_name", as_index=False)
        .agg(posts=("video_id", "count"), median_rate=("engagement_rate_pct", "median"), median_views=("view_count", "median"))
    )
    day_valid["weekday_name"] = pd.Categorical(day_valid["weekday_name"], categories=weekdays, ordered=True)
    day_valid = day_valid.sort_values("weekday_name")

    hour_valid = (
        valid.groupby("publish_hour", as_index=False)
        .agg(posts=("video_id", "count"), median_rate=("engagement_rate_pct", "median"))
        .sort_values("publish_hour")
    )

    heat = (
        valid.pivot_table(index="weekday_name", columns="publish_hour", values="engagement_rate_pct", aggfunc="median")
        .reindex(index=weekdays, columns=list(range(24)))
    )
    heat_z = [[None if pd.isna(val) else round(float(val), 3) for val in row] for row in heat.values]

    # Top channels (min 2 videos in slice)
    chan_tbl = (
        valid.groupby("channel_title", as_index=False)
        .agg(videos=("video_id", "count"), total_views=("view_count", "sum"), total_engagement=("total_engagement", "sum"), median_rate=("engagement_rate_pct", "median"))
    )
    chan_tbl = chan_tbl[chan_tbl["videos"] >= 2].sort_values("total_engagement", ascending=False).head(10).iloc[::-1]

    return {
        "kpis": {
            "total_posts": total_posts,
            "valid_posts": valid_posts,
            "total_views": total_views,
            "total_likes": total_likes,
            "total_comments": total_comments,
            "total_eng": total_eng,
            "weighted_rate": weighted_rate,
            "median_rate": median_rate,
            "median_views": median_views,
            "zero_views": zero_views,
            "zero_dur": zero_dur,
        },
        "topics": {
            "query": topic_tbl["query"].tolist(),
            "domain": topic_tbl["domain_group"].tolist(),
            "posts": topic_tbl["total_posts"].astype(int).tolist(),
            "median_views": [round(float(x), 1) for x in topic_tbl["median_views"]],
            "median_rate": [round(float(x), 3) for x in topic_tbl["median_rate"]],
            "total_eng": topic_tbl["total_engagement"].astype(int).tolist(),
        },
        "monthly": {
            "ym": month_tbl["year_month"].tolist(),
            "posts": month_tbl["total_posts"].astype(int).tolist(),
            "median_rate": [round(float(x), 3) for x in month_tbl["median_rate"]],
        },
        "categories": {
            "name": cat_tbl["category_name"].tolist(),
            "posts": cat_tbl["total_posts"].astype(int).tolist(),
            "median_rate": [round(float(x), 3) for x in cat_tbl["median_rate"]],
        },
        "formats": {
            "name": fmt_tbl["duration_format"].tolist(),
            "posts": fmt_tbl["total_posts"].astype(int).tolist(),
            "median_rate": [round(float(x), 3) for x in fmt_tbl["median_rate"]],
            "total_eng": fmt_tbl["total_engagement"].astype(int).tolist(),
        },
        "weekdays": {
            "name": day_valid["weekday_name"].astype(str).tolist(),
            "posts": day_valid["posts"].astype(int).tolist(),
            "median_rate": [round(float(x), 3) for x in day_valid["median_rate"]],
        },
        "hours": {
            "hour": hour_valid["publish_hour"].astype(int).tolist(),
            "posts": hour_valid["posts"].astype(int).tolist(),
            "median_rate": [round(float(x), 3) for x in hour_valid["median_rate"]],
        },
        "heatmap": {
            "y": weekdays,
            "x": list(range(24)),
            "z": heat_z,
        },
        "channels": {
            "name": chan_tbl["channel_title"].tolist(),
            "videos": chan_tbl["videos"].astype(int).tolist(),
            "total_eng": chan_tbl["total_engagement"].astype(int).tolist(),
            "median_rate": [round(float(x), 3) for x in chan_tbl["median_rate"]],
        },
    }


def build_dashboard() -> Path:
    df = pd.read_csv(PROCESSED_CSV)
    ten_df = pd.read_csv(TEN_POST_CSV)

    # Precompute 6 interactive filter combinations (3 domains x 2 outlier modes)
    slices = {}
    domain_filters = {
        "all": df,
        "se": df[df["domain_group"] == "Sports & Entertainment"],
        "bm": df[df["domain_group"] == "Benchmark Topics"],
    }
    for d_key, d_df in domain_filters.items():
        slices[f"{d_key}_inc"] = _compute_slice_payload(d_df)
        slices[f"{d_key}_exc"] = _compute_slice_payload(d_df[d_df["is_viral_outlier_flag"] == 0])

    # Top Sports & Entertainment Hashtags
    se_descs = df.loc[df["domain_group"] == "Sports & Entertainment", "description"].dropna().astype(str)
    tag_counts = Counter(t.lower() for text in se_descs for t in re.findall(r"#([A-Za-z0-9_]+)", text)).most_common(12)
    hashtag_data = {
        "tags": [f"#{k}" for k, _ in reversed(tag_counts)],
        "counts": [int(v) for _, v in reversed(tag_counts)],
    }

    # Build 10-post verification HTML rows
    ten_rows_html = []
    for _, r in ten_df.iterrows():
        rate = "<span class='badge badge-warn'>NULL (0 views)</span>" if pd.isna(r["engagement_rate_rounded_6"]) else f"<b>{r['engagement_rate_rounded_6']:.6f}%</b>"
        ten_rows_html.append(
            f"<tr><td><code>{html.escape(str(r['video_id']))}</code></td>"
            f"<td>{html.escape(str(r['query']))}</td>"
            f"<td>{html.escape(str(r['category_name']))}</td>"
            f"<td>{html.escape(str(r['channel_title']))}</td>"
            f"<td class='num'>{int(r['view_count']):,}</td>"
            f"<td class='num'>{int(r['like_count']):,}</td>"
            f"<td class='num'>{int(r['comment_count']):,}</td>"
            f"<td class='num'>{int(r['total_engagement']):,}</td>"
            f"<td class='num'>{rate}</td></tr>"
        )

    plotly_js = get_plotlyjs()
    slices_json = json.dumps(slices)
    hashtags_json = json.dumps(hashtag_data)

    html_content = f"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <title>SocialPulse — All-in-One Engagement & Content Intelligence Dashboard</title>
  <script>{plotly_js}</script>
  <style>
    :root {{
      --bg: #f1f5f9; --card: #ffffff; --primary: #1f4e78; --accent: #2e86ab;
      --warn: #d97706; --good: #16a34a; --text: #0f172a; --muted: #475569; --border: #e2e8f0;
    }}
    * {{ box-sizing: border-box; }}
    body {{ margin: 0; font-family: 'Segoe UI', system-ui, -apple-system, sans-serif; background: var(--bg); color: var(--text); }}
    header {{
      background: linear-gradient(135deg, #0f172a, #1f4e78); color: #fff;
      padding: 18px 28px; display: flex; flex-wrap: wrap; justify-content: space-between; align-items: center; gap: 14px;
    }}
    header h1 {{ margin: 0; font-size: 1.35rem; }}
    header p {{ margin: 4px 0 0; font-size: 0.85rem; color: #cbd5e1; }}
    .controls {{ display: flex; flex-wrap: wrap; gap: 10px; align-items: center; }}
    .controls label {{ font-size: 0.78rem; color: #cbd5e1; display: flex; flex-direction: column; gap: 3px; }}
    select {{
      padding: 6px 10px; border-radius: 6px; border: 1px solid #475569; background: #1e293b; color: #fff; font-size: 0.86rem; cursor: pointer;
    }}
    nav.tabs {{
      background: #fff; border-bottom: 1px solid var(--border); padding: 0 28px; display: flex; flex-wrap: wrap; gap: 6px;
      position: sticky; top: 0; z-index: 20;
    }}
    .tab-btn {{
      border: none; background: none; padding: 12px 16px; font-size: 0.9rem; font-weight: 600; color: var(--muted);
      cursor: pointer; border-bottom: 3px solid transparent; transition: 0.15s;
    }}
    .tab-btn.active {{ color: var(--primary); border-bottom-color: var(--primary); }}
    main {{ max-width: 1380px; margin: 0 auto; padding: 20px 24px 40px; }}
    .tab-panel {{ display: none; }}
    .tab-panel.active {{ display: block; }}
    .kpi-grid {{ display: grid; grid-template-columns: repeat(auto-fit, minmax(185px, 1fr)); gap: 14px; margin-bottom: 18px; }}
    .kpi-card {{
      background: var(--card); border: 1px solid var(--border); border-radius: 10px; padding: 14px 16px;
      box-shadow: 0 1px 2px rgba(15,23,42,0.04);
    }}
    .kpi-label {{ font-size: 0.76rem; color: var(--muted); text-transform: uppercase; letter-spacing: 0.04em; }}
    .kpi-value {{ font-size: 1.55rem; font-weight: 700; color: var(--primary); margin-top: 4px; }}
    .kpi-sub {{ font-size: 0.75rem; color: var(--muted); margin-top: 3px; }}
    .grid-2 {{ display: grid; grid-template-columns: repeat(auto-fit, minmax(460px, 1fr)); gap: 16px; margin-bottom: 16px; }}
    .card {{
      background: var(--card); border: 1px solid var(--border); border-radius: 10px; padding: 16px;
      box-shadow: 0 1px 2px rgba(15,23,42,0.04); margin-bottom: 16px;
    }}
    .card h3 {{ margin: 0 0 8px; font-size: 1rem; color: var(--text); }}
    .card p.note {{ margin: 0 0 10px; font-size: 0.82rem; color: var(--muted); }}
    .chart-box {{ width: 100%; height: 340px; }}
    table {{ width: 100%; border-collapse: collapse; font-size: 0.84rem; }}
    th, td {{ padding: 8px 10px; border-bottom: 1px solid var(--border); text-align: left; }}
    th {{ background: #f8fafc; color: var(--primary); font-weight: 600; }}
    td.num {{ text-align: right; font-variant-numeric: tabular-nums; }}
    .badge {{ display: inline-block; padding: 2px 7px; border-radius: 999px; font-size: 0.74rem; font-weight: 600; }}
    .badge-ok {{ background: #dcfce7; color: #166534; }}
    .badge-warn {{ background: #fef3c7; color: #92400e; }}
    .insight-list {{ margin: 6px 0 0; padding-left: 18px; line-height: 1.6; font-size: 0.9rem; }}
    .print-btn {{
      padding: 7px 12px; border-radius: 6px; border: 1px solid #38bdf8; background: #0284c7;
      color: #fff; font-size: 0.84rem; font-weight: 600; cursor: pointer; align-self: flex-end;
    }}
    .print-btn:hover {{ background: #0369a1; }}
    @media print {{
      body {{ background: #fff; }}
      nav.tabs, .controls {{ display: none !important; }}
      .tab-panel {{ display: block !important; page-break-after: always; }}
      .tab-panel:last-of-type {{ page-break-after: auto; }}
      .card, .kpi-card {{ break-inside: avoid; box-shadow: none; }}
    }}
    @media (max-width: 600px) {{ .grid-2 {{ grid-template-columns: 1fr; }} }}
  </style>
</head>
<body>
  <header>
    <div>
      <h1>SocialPulse — Social Media Engagement &amp; Content Intelligence</h1>
      <p>HCL Data Analytics Project &bull; Sports &amp; Entertainment Focus &bull; 3,951 YouTube Posts (2023–2026 UTC)</p>
    </div>
    <div class="controls">
      <label>Domain Group
        <select id="domainFilter">
          <option value="all">All Topics (3,951)</option>
          <option value="se">Sports &amp; Entertainment (1,756)</option>
          <option value="bm">Benchmark Topics (2,195)</option>
        </select>
      </label>
      <label>Viral Outliers (&gt;8.93M Views)
        <select id="outlierFilter">
          <option value="inc">Include Viral Outliers</option>
          <option value="exc">Exclude Viral Outliers (Typical View)</option>
        </select>
      </label>
      <button class="print-btn" onclick="printAllPages()">Print / Save All Pages (PDF)</button>
    </div>
  </header>

  <nav class="tabs">
    <button class="tab-btn active" onclick="openTab('tab1', this)">1. Executive Overview</button>
    <button class="tab-btn" onclick="openTab('tab2', this)">2. Sports &amp; Ent. vs Benchmark</button>
    <button class="tab-btn" onclick="openTab('tab3', this)">3. Content Intelligence &amp; 10-Post Audit</button>
    <button class="tab-btn" onclick="openTab('tab4', this)">4. Best Day/Hour &amp; Data Quality</button>
  </nav>

  <main>
    <!-- TAB 1 -->
    <section id="tab1" class="tab-panel active">
      <div class="kpi-grid">
        <div class="kpi-card"><div class="kpi-label">Total Posts</div><div class="kpi-value" id="kpi-posts">-</div><div class="kpi-sub" id="kpi-valid">-</div></div>
        <div class="kpi-card"><div class="kpi-label">Total Views</div><div class="kpi-value" id="kpi-views">-</div><div class="kpi-sub" id="kpi-medviews">-</div></div>
        <div class="kpi-card"><div class="kpi-label">Total Engagement</div><div class="kpi-value" id="kpi-eng">-</div><div class="kpi-sub">Likes + Comments</div></div>
        <div class="kpi-card"><div class="kpi-label">Weighted Eng. Rate</div><div class="kpi-value" id="kpi-wrate">-</div><div class="kpi-sub">SUM(Eng) / SUM(Views)</div></div>
        <div class="kpi-card"><div class="kpi-label">Median Post Eng. Rate</div><div class="kpi-value" id="kpi-mrate">-</div><div class="kpi-sub">Typical upload rate</div></div>
        <div class="kpi-card"><div class="kpi-label">Edge-Case Posts</div><div class="kpi-value" id="kpi-edge">-</div><div class="kpi-sub">Zero-view &amp; 0s duration</div></div>
      </div>

      <div class="grid-2">
        <div class="card">
          <h3>Topic Performance by Median Engagement Rate (%)</h3>
          <p class="note">Blue = Sports &amp; Entertainment; Slate = Benchmark Topics. Hover bars for views and post counts.</p>
          <div id="chart-topic-rate" class="chart-box"></div>
        </div>
        <div class="card">
          <h3>Monthly Upload Volume &amp; Median Engagement Rate</h3>
          <p class="note">Months with &ge; 5 posts in the selected slice.</p>
          <div id="chart-monthly" class="chart-box"></div>
        </div>
      </div>

      <div class="grid-2">
        <div class="card">
          <h3>Engagement Composition (Likes vs. Comments)</h3>
          <div id="chart-comp" class="chart-box"></div>
        </div>
        <div class="card">
          <h3>Key Executive Takeaways &amp; Recommendations</h3>
          <ul class="insight-list">
            <li><b>Viral Skew Proof:</b> 612 IQR viral outliers (&gt;8.93M views) inflate mean views <b>6.8x</b> (1.22M &rarr; 8.28M), so <b>Median</b> is our primary benchmark.</li>
            <li><b>Sports &amp; Entertainment Reach:</b> Generates <b>2.77x higher median views</b> (1.07M vs 378K) and higher weighted engagement (1.55% vs 1.33%).</li>
            <li><b>Top Topic &amp; Format:</b> <b>Gaming</b> leads median engagement rate (2.20%), <b>Sports</b> leads total interactions (128.20M), <b>Standard (5–20m)</b> leads median rate (1.47%), and <b>Shorts (&le;60s)</b> drive 81.68% of total engagement.</li>
            <li><b>Best Timing (UTC):</b> <b>Thursday</b> (1.36%) &amp; <b>22:00 UTC</b> (2.12%, n=122) rank highest; findings are observational associations, not causal proof.</li>
          </ul>
        </div>
      </div>
    </section>

    <!-- TAB 2 -->
    <section id="tab2" class="tab-panel">
      <div class="grid-2">
        <div class="card">
          <h3>Median Views by Topic Query</h3>
          <p class="note">Music (4.04M) and Movies (1.07M) draw huge views, while Gaming &amp; Sports drive active interactions.</p>
          <div id="chart-topic-views" class="chart-box"></div>
        </div>
        <div class="card">
          <h3>Top 10 Channels (&ge;2 Videos in Slice) by Total Engagement</h3>
          <div id="chart-channels" class="chart-box"></div>
        </div>
      </div>
      <div class="card">
        <h3>Statistical Domain Comparison (All Valid-Rate Posts)</h3>
        <table>
          <thead><tr><th>Domain Group</th><th class="num">Posts</th><th class="num">Valid Rate</th><th class="num">Median Views</th><th class="num">Total Engagement</th><th class="num">Median Post Rate</th><th class="num">Weighted Rate</th></tr></thead>
          <tbody>
            <tr><td><b>Sports &amp; Entertainment</b> (sports, music, gaming, movies)</td><td class="num">1,756</td><td class="num">1,742</td><td class="num">1,042,788</td><td class="num">272,721,751</td><td class="num">1.2378%</td><td class="num">1.5455%</td></tr>
            <tr><td><b>Benchmark Topics</b> (news, technology, education, AI)</td><td class="num">2,195</td><td class="num">2,192</td><td class="num">376,787</td><td class="num">198,577,989</td><td class="num">1.3699%</td><td class="num">1.3303%</td></tr>
          </tbody>
        </table>
        <p class="note" style="margin-top:8px;">Mann-Whitney U test confirms significant differences in both views (p = 5.61e-36) and post engagement rate (p = 2.63e-05).</p>
      </div>
    </section>

    <!-- TAB 3 -->
    <section id="tab3" class="tab-panel">
      <div class="grid-2">
        <div class="card">
          <h3>Top Content Categories (&ge;10 Posts) by Median Eng. Rate</h3>
          <div id="chart-categories" class="chart-box"></div>
        </div>
        <div class="card">
          <h3>Duration Format: Total Engagement vs. Median Rate</h3>
          <div id="chart-formats" class="chart-box"></div>
        </div>
      </div>
      <div class="card">
        <h3>Top 12 Hashtags in Sports &amp; Entertainment Descriptions</h3>
        <div id="chart-hashtags" class="chart-box" style="height:290px;"></div>
      </div>
      <div class="card">
        <h3>10-Post Engagement Rate Verification Table (Python &amp; SQL Reconciled, Max Diff = 0.0)</h3>
        <p class="note">Formula: <code>((like_count + comment_count) / NULLIF(view_count, 0)) * 100</code>. Zero-view post safely evaluates to NULL.</p>
        <div style="overflow-x:auto;">
          <table>
            <thead><tr><th>Video ID</th><th>Topic</th><th>Category</th><th>Channel</th><th class="num">Views</th><th class="num">Likes</th><th class="num">Comments</th><th class="num">Total Eng.</th><th class="num">Verified Rate</th></tr></thead>
            <tbody>{"".join(ten_rows_html)}</tbody>
          </table>
        </div>
      </div>
    </section>

    <!-- TAB 4 -->
    <section id="tab4" class="tab-panel">
      <div class="card">
        <h3>Publishing Day &times; UTC Hour Heatmap (Median Engagement Rate %)</h3>
        <p class="note">Darker cells show stronger typical engagement rates. Best overall day: <b>Thursday</b>; best hour (n&ge;30): <b>22:00 UTC</b>.</p>
        <div id="chart-heatmap" class="chart-box" style="height:370px;"></div>
      </div>
      <div class="grid-2">
        <div class="card">
          <h3>Median Engagement Rate by Day of Week</h3>
          <div id="chart-weekday" class="chart-box"></div>
        </div>
        <div class="card">
          <h3>Median Engagement Rate by Hour (UTC)</h3>
          <div id="chart-hour" class="chart-box"></div>
        </div>
      </div>
      <div class="card">
        <h3>Data Quality, Edge-Case Audit &amp; Cross-Tool Validation</h3>
        <table>
          <thead><tr><th>Check</th><th class="num">Count</th><th>Handling &amp; Verification Status</th></tr></thead>
          <tbody>
            <tr><td>Zero-View Posts (<code>view_count == 0</code>)</td><td class="num">17</td><td><span class="badge badge-ok">Flagged</span> Rate set to NULL; 100% overlap with <code>like &gt; view</code> catalog items.</td></tr>
            <tr><td>Zero-Duration Posts (<code>duration_seconds == 0</code>)</td><td class="num">15</td><td><span class="badge badge-ok">Flagged</span> Identified as live broadcasts &amp; 24/7 radio streams.</td></tr>
            <tr><td>Viral IQR Outliers (<code>views &gt; 8.93M</code>)</td><td class="num">612</td><td><span class="badge badge-ok">Flagged</span> Preserved; toggle above to compare with vs. without outliers.</td></tr>
            <tr><td>Python + Relational SQL Tests (<code>pytest</code>)</td><td class="num">8 / 8</td><td><span class="badge badge-ok">Passed</span> 0 orphan FKs; exact totals &amp; 10-post match.</td></tr>
            <tr><td>Oracle XE / Power BI Desktop Local Run</td><td class="num">Pending</td><td><span class="badge badge-warn">Ready</span> Run <code>sql/*.sql</code> in Oracle &amp; assemble <code>SocialPulse.pbix</code> locally.</td></tr>
          </tbody>
        </table>
      </div>
    </section>
  </main>

  <script>
    const SLICES = {slices_json};
    const HASHTAGS = {hashtags_json};
    const fmtNum = (n) => Number(n).toLocaleString('en-US');
    const fmtCompact = (n) => {{
      if (n >= 1e9) return (n / 1e9).toFixed(2) + 'B';
      if (n >= 1e6) return (n / 1e6).toFixed(2) + 'M';
      if (n >= 1e3) return (n / 1e3).toFixed(1) + 'K';
      return fmtNum(n);
    }};

    function openTab(tabId, btn) {{
      document.querySelectorAll('.tab-panel').forEach(p => p.classList.remove('active'));
      document.querySelectorAll('.tab-btn').forEach(b => b.classList.remove('active'));
      document.getElementById(tabId).classList.add('active');
      btn.classList.add('active');
      window.dispatchEvent(new Event('resize'));
    }}

    function printAllPages() {{
      document.querySelectorAll('.tab-panel').forEach(p => p.style.display = 'block');
      window.dispatchEvent(new Event('resize'));
      setTimeout(() => {{
        window.print();
        document.querySelectorAll('.tab-panel').forEach(p => p.style.display = '');
      }}, 300);
    }}

    function renderAll() {{
      const key = document.getElementById('domainFilter').value + '_' + document.getElementById('outlierFilter').value;
      const d = SLICES[key];
      const k = d.kpis;

      document.getElementById('kpi-posts').textContent = fmtNum(k.total_posts);
      document.getElementById('kpi-valid').textContent = fmtNum(k.valid_posts) + ' valid-rate posts';
      document.getElementById('kpi-views').textContent = fmtCompact(k.total_views);
      document.getElementById('kpi-medviews').textContent = 'Median: ' + fmtCompact(k.median_views);
      document.getElementById('kpi-eng').textContent = fmtCompact(k.total_eng);
      document.getElementById('kpi-wrate').textContent = k.weighted_rate.toFixed(2) + '%';
      document.getElementById('kpi-mrate').textContent = k.median_rate.toFixed(2) + '%';
      document.getElementById('kpi-edge').textContent = k.zero_views + ' / ' + k.zero_dur;

      const baseLayout = {{ margin: {{ l: 120, r: 20, t: 16, b: 40 }}, paper_bgcolor: '#fff', plot_bgcolor: '#fff', font: {{ family: 'Segoe UI, sans-serif', size: 11 }} }};

      // Topic rate
      const tColors = d.topics.domain.map(dm => dm === 'Sports & Entertainment' ? '#1f4e78' : '#94a3b8');
      Plotly.newPlot('chart-topic-rate', [{{
        type: 'bar', orientation: 'h', y: d.topics.query, x: d.topics.median_rate,
        marker: {{ color: tColors }},
        customdata: d.topics.posts,
        hovertemplate: '<b>%{{y}}</b><br>Median Rate: %{{x:.2f}}%<br>Posts: %{{customdata}}<extra></extra>'
      }}], {{ ...baseLayout, margin: {{ l: 95, r: 20, t: 10, b: 40 }}, xaxis: {{ title: 'Median Eng. Rate (%)' }} }}, {{ responsive: true }});

      // Monthly trend
      Plotly.newPlot('chart-monthly', [
        {{ type: 'bar', x: d.monthly.ym, y: d.monthly.posts, name: 'Posts', marker: {{ color: '#cbd5e1' }} }},
        {{ type: 'scatter', mode: 'lines+markers', x: d.monthly.ym, y: d.monthly.median_rate, name: 'Median Rate (%)', yaxis: 'y2', line: {{ color: '#c73e1d', width: 2.5 }} }}
      ], {{
        margin: {{ l: 50, r: 50, t: 15, b: 60 }}, legend: {{ orientation: 'h', y: 1.12 }},
        yaxis: {{ title: 'Posts' }}, yaxis2: {{ title: 'Median Rate (%)', overlaying: 'y', side: 'right' }},
        paper_bgcolor: '#fff', plot_bgcolor: '#fff'
      }}, {{ responsive: true }});

      // Composition donut
      Plotly.newPlot('chart-comp', [{{
        type: 'pie', hole: 0.55, labels: ['Likes', 'Comments'], values: [k.total_likes, k.total_comments],
        marker: {{ colors: ['#1f4e78', '#f18f01'] }}, textinfo: 'label+percent'
      }}], {{ margin: {{ l: 20, r: 20, t: 10, b: 20 }}, showlegend: true }}, {{ responsive: true }});

      // Topic median views
      Plotly.newPlot('chart-topic-views', [{{
        type: 'bar', orientation: 'h', y: d.topics.query, x: d.topics.median_views,
        marker: {{ color: tColors }},
        hovertemplate: '<b>%{{y}}</b><br>Median Views: %{{x:,.0f}}<extra></extra>'
      }}], {{ ...baseLayout, margin: {{ l: 95, r: 20, t: 10, b: 40 }}, xaxis: {{ title: 'Median Views' }} }}, {{ responsive: true }});

      // Top channels
      Plotly.newPlot('chart-channels', [{{
        type: 'bar', orientation: 'h', y: d.channels.name, x: d.channels.total_eng,
        marker: {{ color: '#2e86ab' }}, customdata: d.channels.median_rate,
        hovertemplate: '<b>%{{y}}</b><br>Total Engagement: %{{x:,.0f}}<br>Median Rate: %{{customdata:.2f}}%<extra></extra>'
      }}], {{ ...baseLayout, margin: {{ l: 150, r: 20, t: 10, b: 40 }}, xaxis: {{ title: 'Total Engagement' }} }}, {{ responsive: true }});

      // Categories
      Plotly.newPlot('chart-categories', [{{
        type: 'bar', orientation: 'h', y: d.categories.name, x: d.categories.median_rate,
        marker: {{ color: '#16a34a' }}, customdata: d.categories.posts,
        hovertemplate: '<b>%{{y}}</b><br>Median Rate: %{{x:.2f}}%<br>Posts: %{{customdata}}<extra></extra>'
      }}], {{ ...baseLayout, margin: {{ l: 145, r: 20, t: 10, b: 40 }}, xaxis: {{ title: 'Median Eng. Rate (%)' }} }}, {{ responsive: true }});

      // Formats
      Plotly.newPlot('chart-formats', [{{
        type: 'bar', orientation: 'h', y: d.formats.name, x: d.formats.median_rate,
        marker: {{ color: '#f18f01' }}, customdata: d.formats.total_eng,
        hovertemplate: '<b>%{{y}}</b><br>Median Rate: %{{x:.2f}}%<br>Total Eng: %{{customdata:,.0f}}<extra></extra>'
      }}], {{ ...baseLayout, margin: {{ l: 145, r: 20, t: 10, b: 40 }}, xaxis: {{ title: 'Median Eng. Rate (%)' }} }}, {{ responsive: true }});

      // Hashtags
      Plotly.newPlot('chart-hashtags', [{{
        type: 'bar', orientation: 'h', y: HASHTAGS.tags, x: HASHTAGS.counts,
        marker: {{ color: '#4b3f72' }}
      }}], {{ ...baseLayout, margin: {{ l: 110, r: 20, t: 10, b: 40 }}, xaxis: {{ title: 'Post Count (Sports & Entertainment)' }} }}, {{ responsive: true }});

      // Heatmap
      Plotly.newPlot('chart-heatmap', [{{
        type: 'heatmap', x: d.heatmap.x, y: d.heatmap.y, z: d.heatmap.z,
        colorscale: 'YlGnBu', reversescale: false,
        hovertemplate: '%{{y}} @ %{{x}}:00 UTC<br>Median Rate: %{{z:.2f}}%<extra></extra>'
      }}], {{ margin: {{ l: 90, r: 20, t: 15, b: 45 }}, xaxis: {{ title: 'Publish Hour (UTC)', dtick: 1 }}, yaxis: {{ autorange: 'reversed' }} }}, {{ responsive: true }});

      // Weekday & Hour
      Plotly.newPlot('chart-weekday', [{{
        type: 'bar', x: d.weekdays.name, y: d.weekdays.median_rate, marker: {{ color: '#1f4e78' }},
        customdata: d.weekdays.posts,
        hovertemplate: '<b>%{{x}}</b><br>Median Rate: %{{y:.2f}}%<br>Posts: %{{customdata}}<extra></extra>'
      }}], {{ margin: {{ l: 55, r: 20, t: 15, b: 45 }}, yaxis: {{ title: 'Median Eng. Rate (%)' }} }}, {{ responsive: true }});

      Plotly.newPlot('chart-hour', [{{
        type: 'scatter', mode: 'lines+markers', x: d.hours.hour, y: d.hours.median_rate,
        line: {{ color: '#2e86ab', width: 2.5 }}, customdata: d.hours.posts,
        hovertemplate: '<b>%{{x}}:00 UTC</b><br>Median Rate: %{{y:.2f}}%<br>Posts: %{{customdata}}<extra></extra>'
      }}], {{ margin: {{ l: 55, r: 20, t: 15, b: 45 }}, xaxis: {{ title: 'Publish Hour (UTC)', dtick: 2 }}, yaxis: {{ title: 'Median Eng. Rate (%)' }} }}, {{ responsive: true }});
    }}

    document.getElementById('domainFilter').addEventListener('change', renderAll);
    document.getElementById('outlierFilter').addEventListener('change', renderAll);
    renderAll();
  </script>
</body>
</html>
"""
    OUT_HTML.write_text(html_content, encoding="utf-8")
    print(f"Generated interactive dashboard: {OUT_HTML} ({OUT_HTML.stat().st_size:,} bytes)")
    return OUT_HTML


if __name__ == "__main__":
    build_dashboard()
