"""Build a simple, 4-page interactive HTML dashboard matching app.py.

Generates reports/SocialPulse_Dashboard.html (offline-ready with bundled
Plotly.js and a Print / Save All Pages button).
"""

import html
import json
from pathlib import Path
import pandas as pd
from plotly.offline import get_plotlyjs

PROJECT_ROOT = Path(__file__).resolve().parents[1]
PROCESSED_CSV = PROJECT_ROOT / "data" / "processed" / "socialpulse_cleaned.csv"
TEN_POST_CSV = PROJECT_ROOT / "data" / "interim" / "ten_post_verification.csv"
OUT_HTML = PROJECT_ROOT / "reports" / "SocialPulse_Dashboard.html"


def _compute_slice_payload(df_slice: pd.DataFrame) -> dict:
    valid = df_slice[df_slice["is_valid_for_rate_flag"] == 1]
    total_posts = int(len(df_slice))
    valid_posts = int(len(valid))
    total_views = int(df_slice["view_count"].sum())
    total_likes = int(df_slice["like_count"].sum())
    total_comments = int(df_slice["comment_count"].sum())
    total_eng = int(df_slice["total_engagement"].sum())
    weighted_rate = round((total_eng / total_views) * 100.0, 2) if total_views > 0 else 0.0
    median_rate = round(float(valid["engagement_rate_pct"].median()), 2) if valid_posts > 0 else 0.0
    zero_views = int(df_slice["is_zero_view_flag"].sum())
    zero_dur = int(df_slice["is_zero_duration_flag"].sum())

    topic_tbl = (
        valid.groupby("query", as_index=False)
        .agg(posts=("video_id", "count"), median_views=("view_count", "median"), median_rate=("engagement_rate_pct", "median"))
        .sort_values("median_rate", ascending=True)
    )

    m_posts = df_slice.groupby("year_month", as_index=False).agg(posts=("video_id", "count"))
    m_rate = valid.groupby("year_month", as_index=False).agg(median_rate=("engagement_rate_pct", "median"))
    m_df = m_posts.merge(m_rate, on="year_month", how="left").fillna(0.0)
    m_df = m_df[m_df["posts"] >= 5].sort_values("year_month")

    cat_tbl = (
        valid.groupby("category_name", as_index=False)
        .agg(posts=("video_id", "count"), median_rate=("engagement_rate_pct", "median"))
    )
    cat_tbl = cat_tbl[cat_tbl["posts"] >= 10].sort_values("median_rate", ascending=True).tail(10)

    fmt_tbl = (
        valid[valid["duration_format"] != "Zero/Unavailable (0s)"]
        .groupby("duration_format", as_index=False)
        .agg(posts=("video_id", "count"), total_eng=("total_engagement", "sum"), median_rate=("engagement_rate_pct", "median"))
        .sort_values("median_rate", ascending=True)
    )

    weekdays = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"]
    day_tbl = valid.groupby("weekday_name", as_index=False).agg(posts=("video_id", "count"), median_rate=("engagement_rate_pct", "median"))
    day_tbl["weekday_name"] = pd.Categorical(day_tbl["weekday_name"], categories=weekdays, ordered=True)
    day_tbl = day_tbl.sort_values("weekday_name")

    hour_tbl = (
        valid.groupby("publish_hour", as_index=False)
        .agg(posts=("video_id", "count"), median_rate=("engagement_rate_pct", "median"))
        .sort_values("publish_hour")
    )

    heat = (
        valid.pivot_table(index="weekday_name", columns="publish_hour", values="engagement_rate_pct", aggfunc="median")
        .reindex(index=weekdays, columns=list(range(24)))
    )
    heat_z = [[None if pd.isna(val) else round(float(val), 2) for val in row] for row in heat.values]

    return {
        "kpis": {
            "total_posts": total_posts,
            "total_views": total_views,
            "total_likes": total_likes,
            "total_comments": total_comments,
            "total_eng": total_eng,
            "weighted_rate": weighted_rate,
            "median_rate": median_rate,
            "zero_views": zero_views,
            "zero_dur": zero_dur,
        },
        "topics": {
            "query": topic_tbl["query"].tolist(),
            "posts": topic_tbl["posts"].astype(int).tolist(),
            "median_rate": [round(float(x), 2) for x in topic_tbl["median_rate"]],
        },
        "monthly": {
            "ym": m_df["year_month"].tolist(),
            "posts": m_df["posts"].astype(int).tolist(),
            "median_rate": [round(float(x), 2) for x in m_df["median_rate"]],
        },
        "categories": {
            "name": cat_tbl["category_name"].tolist(),
            "posts": cat_tbl["posts"].astype(int).tolist(),
            "median_rate": [round(float(x), 2) for x in cat_tbl["median_rate"]],
        },
        "formats": {
            "name": fmt_tbl["duration_format"].tolist(),
            "posts": fmt_tbl["posts"].astype(int).tolist(),
            "median_rate": [round(float(x), 2) for x in fmt_tbl["median_rate"]],
        },
        "weekdays": {
            "name": day_tbl["weekday_name"].astype(str).tolist(),
            "posts": day_tbl["posts"].astype(int).tolist(),
            "median_rate": [round(float(x), 2) for x in day_tbl["median_rate"]],
        },
        "hours": {
            "hour": hour_tbl["publish_hour"].astype(int).tolist(),
            "posts": hour_tbl["posts"].astype(int).tolist(),
            "median_rate": [round(float(x), 2) for x in hour_tbl["median_rate"]],
        },
        "heatmap": {"y": weekdays, "x": list(range(24)), "z": heat_z},
    }


def build_dashboard() -> Path:
    df = pd.read_csv(PROCESSED_CSV)
    ten_df = pd.read_csv(TEN_POST_CSV)

    slices = {}
    for scope_key, scope_df in [("se", df[df["domain_group"] == "Sports & Entertainment"]), ("all", df)]:
        slices[f"{scope_key}_inc"] = _compute_slice_payload(scope_df)
        slices[f"{scope_key}_exc"] = _compute_slice_payload(scope_df[scope_df["is_viral_outlier_flag"] == 0])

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

    top10_rows_html = []
    for _, r in df.nlargest(10, "view_count").iterrows():
        rate_s = "NULL" if pd.isna(r["engagement_rate_pct"]) else f"{r['engagement_rate_pct']:.2f}%"
        top10_rows_html.append(
            f"<tr><td><code>{html.escape(str(r['video_id']))}</code></td>"
            f"<td>{html.escape(str(r['query']))}</td>"
            f"<td>{html.escape(str(r['category_name']))}</td>"
            f"<td>{html.escape(str(r['channel_title']))}</td>"
            f"<td>{html.escape(str(r['duration_format']))}</td>"
            f"<td class='num'>{int(r['view_count']):,}</td>"
            f"<td class='num'>{rate_s}</td></tr>"
        )

    plotly_js = get_plotlyjs()
    slices_json = json.dumps(slices)

    html_content = f"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <title>SocialPulse — Social Media Engagement Dashboard</title>
  <script>{plotly_js}</script>
  <style>
    :root {{ --bg:#f1f5f9; --card:#ffffff; --primary:#1f4e78; --text:#0f172a; --muted:#475569; --border:#e2e8f0; }}
    * {{ box-sizing:border-box; }}
    body {{ margin:0; font-family:'Segoe UI',system-ui,sans-serif; background:var(--bg); color:var(--text); }}
    header {{ background:linear-gradient(135deg,#0f172a,#1f4e78); color:#fff; padding:16px 26px; display:flex; flex-wrap:wrap; justify-content:space-between; align-items:center; gap:12px; }}
    header h1 {{ margin:0; font-size:1.3rem; }}
    header p {{ margin:3px 0 0; font-size:0.84rem; color:#cbd5e1; }}
    .controls {{ display:flex; flex-wrap:wrap; gap:10px; align-items:flex-end; }}
    .controls label {{ font-size:0.78rem; color:#cbd5e1; display:flex; flex-direction:column; gap:3px; }}
    select {{ padding:6px 10px; border-radius:6px; border:1px solid #475569; background:#1e293b; color:#fff; font-size:0.85rem; }}
    .print-btn {{ padding:7px 12px; border-radius:6px; border:1px solid #38bdf8; background:#0284c7; color:#fff; font-size:0.84rem; font-weight:600; cursor:pointer; }}
    nav.tabs {{ background:#fff; border-bottom:1px solid var(--border); padding:0 26px; display:flex; flex-wrap:wrap; gap:6px; position:sticky; top:0; z-index:20; }}
    .tab-btn {{ border:none; background:none; padding:12px 16px; font-size:0.9rem; font-weight:600; color:var(--muted); cursor:pointer; border-bottom:3px solid transparent; }}
    .tab-btn.active {{ color:var(--primary); border-bottom-color:var(--primary); }}
    main {{ max-width:1360px; margin:0 auto; padding:18px 22px 40px; }}
    .tab-panel {{ display:none; }} .tab-panel.active {{ display:block; }}
    .kpi-grid {{ display:grid; grid-template-columns:repeat(auto-fit,minmax(190px,1fr)); gap:12px; margin-bottom:14px; }}
    .kpi-card {{ background:var(--card); border:1px solid var(--border); border-radius:10px; padding:14px 16px; }}
    .kpi-label {{ font-size:0.75rem; color:var(--muted); text-transform:uppercase; }}
    .kpi-value {{ font-size:1.5rem; font-weight:700; color:var(--primary); margin-top:4px; }}
    .kpi-sub {{ font-size:0.75rem; color:var(--muted); margin-top:2px; }}
    .formula-box {{ background:#eff6ff; border:1px solid #bfdbfe; color:#1e3a8a; border-radius:8px; padding:10px 14px; font-size:0.88rem; margin-bottom:16px; }}
    .grid-2 {{ display:grid; grid-template-columns:repeat(auto-fit,minmax(450px,1fr)); gap:14px; margin-bottom:14px; }}
    .card {{ background:var(--card); border:1px solid var(--border); border-radius:10px; padding:15px; margin-bottom:14px; }}
    .card h3 {{ margin:0 0 8px; font-size:0.98rem; }}
    .chart-box {{ width:100%; height:330px; }}
    table {{ width:100%; border-collapse:collapse; font-size:0.83rem; }}
    th,td {{ padding:8px 10px; border-bottom:1px solid var(--border); text-align:left; }}
    th {{ background:#f8fafc; color:var(--primary); font-weight:600; }}
    td.num {{ text-align:right; font-variant-numeric:tabular-nums; }}
    .badge {{ display:inline-block; padding:2px 7px; border-radius:999px; font-size:0.74rem; font-weight:600; }}
    .badge-ok {{ background:#dcfce7; color:#166534; }} .badge-warn {{ background:#fef3c7; color:#92400e; }}
    @media print {{ nav.tabs,.controls {{ display:none !important; }} .tab-panel {{ display:block !important; page-break-after:always; }} }}
    @media (max-width:600px) {{ .grid-2 {{ grid-template-columns:1fr; }} }}
  </style>
</head>
<body>
  <header>
    <div>
      <h1>SocialPulse — Social Media Engagement Dashboard</h1>
      <p>Sports &amp; Entertainment Focus (YouTube Dataset) &bull; Python • Oracle SQL • Power BI</p>
    </div>
    <div class="controls">
      <label>Topic Scope
        <select id="scopeFilter">
          <option value="se">Sports &amp; Entertainment (1,756)</option>
          <option value="all" selected>All Topics (3,951)</option>
        </select>
      </label>
      <label>Viral Outliers (&gt;8.93M Views)
        <select id="outlierFilter">
          <option value="inc">Include Viral Outliers</option>
          <option value="exc">Exclude Viral Outliers</option>
        </select>
      </label>
      <button class="print-btn" onclick="printAllPages()">Print / Save All Pages (PDF)</button>
    </div>
  </header>

  <nav class="tabs">
    <button class="tab-btn active" onclick="openTab('tab1',this)">1. Executive Overview</button>
    <button class="tab-btn" onclick="openTab('tab2',this)">2. Top Content Types Ranked</button>
    <button class="tab-btn" onclick="openTab('tab3',this)">3. Best Posting Day &amp; Hour</button>
    <button class="tab-btn" onclick="openTab('tab4',this)">4. 10-Post Audit &amp; Edge Cases</button>
  </nav>

  <main>
    <div class="kpi-grid">
      <div class="kpi-card"><div class="kpi-label">Total Posts</div><div class="kpi-value" id="kpi-posts">-</div></div>
      <div class="kpi-card"><div class="kpi-label">Total Views</div><div class="kpi-value" id="kpi-views">-</div></div>
      <div class="kpi-card"><div class="kpi-label">Total Engagement</div><div class="kpi-value" id="kpi-eng">-</div><div class="kpi-sub">Likes + Comments</div></div>
      <div class="kpi-card"><div class="kpi-label">Median Engagement Rate</div><div class="kpi-value" id="kpi-mrate">-</div><div class="kpi-sub" id="kpi-wrate">-</div></div>
      <div class="kpi-card"><div class="kpi-label">Zero-View Edge Cases</div><div class="kpi-value" id="kpi-zv">-</div><div class="kpi-sub">Safely excluded from /0</div></div>
    </div>

    <div class="formula-box">
      <b>Documented Engagement Rate Formula:</b> <code>Engagement Rate (%) = ((Likes + Comments) / Views) &times; 100</code> —
      Zero-view posts (<code>Views = 0</code>) are safely set to <code>NULL</code> so division by zero never happens.
    </div>

    <section id="tab1" class="tab-panel active">
      <div class="grid-2">
        <div class="card"><h3>Topics Ranked by Median Engagement Rate (%)</h3><div id="chart-topics" class="chart-box"></div></div>
        <div class="card"><h3>Engagement Split: Likes vs. Comments</h3><div id="chart-comp" class="chart-box"></div></div>
      </div>
      <div class="card"><h3>Monthly Posts &amp; Median Engagement Rate Trend</h3><div id="chart-monthly" class="chart-box"></div></div>
    </section>

    <section id="tab2" class="tab-panel">
      <div class="grid-2">
        <div class="card"><h3>Top Content Categories (&ge;10 Posts) Ranked by Engagement Rate</h3><div id="chart-cats" class="chart-box"></div></div>
        <div class="card"><h3>Video Duration Formats Ranked by Engagement Rate</h3><div id="chart-fmts" class="chart-box"></div></div>
      </div>
      <div class="card">
        <h3>Top 10 Viral Posts (Outlier Check)</h3>
        <div style="overflow-x:auto;">
          <table><thead><tr><th>Video ID</th><th>Topic</th><th>Category</th><th>Channel</th><th>Format</th><th class="num">Views</th><th class="num">Eng. Rate</th></tr></thead>
          <tbody>{"".join(top10_rows_html)}</tbody></table>
        </div>
      </div>
    </section>

    <section id="tab3" class="tab-panel">
      <div class="grid-2">
        <div class="card"><h3>Median Engagement Rate (%) by Day of Week</h3><div id="chart-day" class="chart-box"></div></div>
        <div class="card"><h3>Median Engagement Rate (%) by Hour (UTC)</h3><div id="chart-hour" class="chart-box"></div></div>
      </div>
      <div class="card"><h3>Day of Week &times; Hour (UTC) Engagement Rate Heatmap</h3><div id="chart-heat" class="chart-box" style="height:360px;"></div></div>
    </section>

    <section id="tab4" class="tab-panel">
      <div class="card">
        <h3>1. Edge Cases Handled (Data Quality Summary)</h3>
        <table><thead><tr><th>Edge Case</th><th class="num">Total Count</th><th>How Handled</th></tr></thead>
        <tbody>
          <tr><td>Zero-View Posts (<code>view_count = 0</code>)</td><td class="num">17</td><td><span class="badge badge-ok">Flagged</span> Rate set to NULL so division by zero never occurs.</td></tr>
          <tr><td>Zero-Duration / Livestreams (<code>duration = 0s</code>)</td><td class="num">15</td><td><span class="badge badge-ok">Flagged</span> Kept separately from Shorts/Standard/Long-Form formats.</td></tr>
          <tr><td>Ratio Anomalies (<code>like &gt; view</code>)</td><td class="num">17</td><td><span class="badge badge-ok">Flagged</span> 100% overlap with zero-view catalog items; excluded from rate averages.</td></tr>
          <tr><td>Viral Outliers (<code>views &gt; 8.93M</code>)</td><td class="num">612</td><td><span class="badge badge-ok">Flagged</span> Toggle in header to view metrics with or without viral outliers.</td></tr>
        </tbody></table>
      </div>
      <div class="card">
        <h3>2. Verify Engagement Rate for 10 Sample Posts</h3>
        <div style="overflow-x:auto;">
          <table><thead><tr><th>Video ID</th><th>Topic</th><th>Category</th><th>Channel</th><th class="num">Views</th><th class="num">Likes</th><th class="num">Comments</th><th class="num">Total Eng.</th><th class="num">Verified Rate</th></tr></thead>
          <tbody>{"".join(ten_rows_html)}</tbody></table>
        </div>
      </div>
    </section>
  </main>

  <script>
    const SLICES = {slices_json};
    const fmtCompact = (n) => n >= 1e9 ? (n/1e9).toFixed(2)+'B' : n >= 1e6 ? (n/1e6).toFixed(2)+'M' : Number(n).toLocaleString('en-US');

    function openTab(id, btn) {{
      document.querySelectorAll('.tab-panel').forEach(p => p.classList.remove('active'));
      document.querySelectorAll('.tab-btn').forEach(b => b.classList.remove('active'));
      document.getElementById(id).classList.add('active');
      btn.classList.add('active');
      window.dispatchEvent(new Event('resize'));
    }}
    function printAllPages() {{
      document.querySelectorAll('.tab-panel').forEach(p => p.style.display = 'block');
      window.dispatchEvent(new Event('resize'));
      setTimeout(() => {{ window.print(); document.querySelectorAll('.tab-panel').forEach(p => p.style.display = ''); }}, 300);
    }}
    function renderAll() {{
      const d = SLICES[document.getElementById('scopeFilter').value + '_' + document.getElementById('outlierFilter').value];
      const k = d.kpis;
      document.getElementById('kpi-posts').textContent = Number(k.total_posts).toLocaleString('en-US');
      document.getElementById('kpi-views').textContent = fmtCompact(k.total_views);
      document.getElementById('kpi-eng').textContent = fmtCompact(k.total_eng);
      document.getElementById('kpi-mrate').textContent = k.median_rate.toFixed(2) + '%';
      document.getElementById('kpi-wrate').textContent = 'Weighted: ' + k.weighted_rate.toFixed(2) + '%';
      document.getElementById('kpi-zv').textContent = k.zero_views;

      const base = {{ margin:{{l:120,r:20,t:15,b:40}}, paper_bgcolor:'#fff', plot_bgcolor:'#fff' }};
      Plotly.newPlot('chart-topics', [{{ type:'bar', orientation:'h', y:d.topics.query, x:d.topics.median_rate, marker:{{color:'#1f4e78'}}, text:d.topics.median_rate.map(v=>v+'%'), textposition:'auto' }}], {{ ...base, margin:{{l:95,r:20,t:15,b:40}}, xaxis:{{title:'Median Eng. Rate (%)'}} }}, {{responsive:true}});
      Plotly.newPlot('chart-comp', [{{ type:'pie', hole:0.55, labels:['Likes','Comments'], values:[k.total_likes,k.total_comments], marker:{{colors:['#1f4e78','#f18f01']}}, textinfo:'label+percent' }}], {{ margin:{{l:20,r:20,t:10,b:20}} }}, {{responsive:true}});
      Plotly.newPlot('chart-monthly', [{{ type:'bar', x:d.monthly.ym, y:d.monthly.posts, name:'Posts', marker:{{color:'#cbd5e1'}} }}, {{ type:'scatter', mode:'lines+markers', x:d.monthly.ym, y:d.monthly.median_rate, name:'Median Rate (%)', yaxis:'y2', line:{{color:'#c73e1d',width:2.5}} }}], {{ margin:{{l:50,r:50,t:15,b:55}}, yaxis:{{title:'Posts'}}, yaxis2:{{title:'Median Rate (%)',overlaying:'y',side:'right'}} }}, {{responsive:true}});
      Plotly.newPlot('chart-cats', [{{ type:'bar', orientation:'h', y:d.categories.name, x:d.categories.median_rate, marker:{{color:'#16a34a'}}, text:d.categories.median_rate.map(v=>v+'%'), textposition:'auto' }}], {{ ...base, margin:{{l:145,r:20,t:15,b:40}}, xaxis:{{title:'Median Eng. Rate (%)'}} }}, {{responsive:true}});
      Plotly.newPlot('chart-fmts', [{{ type:'bar', orientation:'h', y:d.formats.name, x:d.formats.median_rate, marker:{{color:'#f18f01'}}, text:d.formats.median_rate.map(v=>v+'%'), textposition:'auto' }}], {{ ...base, margin:{{l:145,r:20,t:15,b:40}}, xaxis:{{title:'Median Eng. Rate (%)'}} }}, {{responsive:true}});
      Plotly.newPlot('chart-day', [{{ type:'bar', x:d.weekdays.name, y:d.weekdays.median_rate, marker:{{color:'#1f4e78'}} }}], {{ margin:{{l:50,r:20,t:15,b:45}}, yaxis:{{title:'Median Rate (%)'}} }}, {{responsive:true}});
      Plotly.newPlot('chart-hour', [{{ type:'scatter', mode:'lines+markers', x:d.hours.hour, y:d.hours.median_rate, line:{{color:'#2e86ab',width:2.5}} }}], {{ margin:{{l:50,r:20,t:15,b:45}}, xaxis:{{title:'Hour (UTC)',dtick:2}}, yaxis:{{title:'Median Rate (%)'}} }}, {{responsive:true}});
      Plotly.newPlot('chart-heat', [{{ type:'heatmap', x:d.heatmap.x, y:d.heatmap.y, z:d.heatmap.z, colorscale:'YlGnBu' }}], {{ margin:{{l:90,r:20,t:15,b:45}}, xaxis:{{title:'Hour (UTC)',dtick:1}}, yaxis:{{autorange:'reversed'}} }}, {{responsive:true}});
    }}
    document.getElementById('scopeFilter').addEventListener('change', renderAll);
    document.getElementById('outlierFilter').addEventListener('change', renderAll);
    renderAll();
  </script>
</body>
</html>"""
    OUT_HTML.write_text(html_content, encoding="utf-8")
    print(f"Generated clean 4-page dashboard: {OUT_HTML} ({OUT_HTML.stat().st_size:,} bytes)")
    return OUT_HTML


if __name__ == "__main__":
    build_dashboard()
