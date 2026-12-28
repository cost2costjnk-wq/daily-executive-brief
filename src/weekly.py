"""Weekly recap synthesizer combining up to 7 actual daily editions."""

from __future__ import annotations

import json
from collections import Counter
from datetime import datetime
from pathlib import Path
from typing import Any

from . import agent, charts, config, renderer, selector


def iso_week_label(date_str: str) -> str:
    dt = datetime.strptime(date_str, "%Y-%m-%d")
    iso_year, iso_week, _ = dt.isocalendar()
    return f"{iso_year}-W{iso_week:02d}"


def load_recent_daily_bundles(limit: int = 7, end_date: str | None = None) -> list[dict[str, Any]]:
    if not config.DAILY_REPORTS_DIR.exists():
        return []
    dirs = sorted(p for p in config.DAILY_REPORTS_DIR.iterdir() if p.is_dir() and (p / "data.json").exists())
    if end_date:
        dirs = [p for p in dirs if p.name <= end_date]
    selected = dirs[-limit:]
    return [selector.load_json(p / "data.json") for p in selected]


def build_weekly_payload(daily_bundles: list[dict[str, Any]], week_label: str) -> dict[str, Any]:
    if not daily_bundles:
        raise ValueError("Cannot build a weekly recap without at least one daily report.")

    start_date = daily_bundles[0]["date"]
    end_date = daily_bundles[-1]["date"]

    avg_mkt_impact = round(
        sum(float(b["marketing"]["impact_score"]) for b in daily_bundles) / len(daily_bundles), 2
    )
    avg_cap_rate = round(
        sum(float(b["capital"]["annual_rate_pct"]) for b in daily_bundles) / len(daily_bundles), 2
    )
    best_mkt = max(daily_bundles, key=lambda b: float(b["marketing"]["impact_score"]))
    highest_cap = max(daily_bundles, key=lambda b: float(b["capital"]["annual_rate_pct"]))
    safest_cap = min(daily_bundles, key=lambda b: int(b["capital"]["risk_score"]))

    book_cats = Counter(b["book"]["category"] for b in daily_bundles)
    risk_mix = Counter(b["capital"]["risk_tier"] for b in daily_bundles)

    top_actions = [
        f"Apply '{best_mkt['marketing']['name']}' to one live headline, email, or pricing page and track {best_mkt['marketing']['metric_to_track']}.",
        f"Complete the 15-minute action from {best_mkt['book']['title']}: {best_mkt['book']['daily_action']}",
        f"Review '{safest_cap['capital']['name']}' ({safest_cap['capital']['risk_tier']} risk): {safest_cap['capital']['first_step']}",
        f"Evaluate one small bounded test for '{highest_cap['capital']['name']}' ({highest_cap['capital']['annual_rate_pct']:.1f}% illustrative benchmark).",
        "Audit your weekly wins every Sunday at 8:00 AM NPT and drop the lowest-return task next week.",
    ]

    return {
        "week_label": week_label,
        "start_date": start_date,
        "end_date": end_date,
        "days_covered": len(daily_bundles),
        "language": config.LANGUAGE_NAME,
        "timezone": config.TIMEZONE_NAME,
        "generated_at_npt": datetime.now(config.TIMEZONE).strftime("%Y-%m-%d %H:%M NPT"),
        "metrics": {
            "avg_marketing_impact": avg_mkt_impact,
            "avg_capital_rate_pct": avg_cap_rate,
            "unique_books": len({b["book"]["id"] for b in daily_bundles}),
            "unique_marketing": len({b["marketing"]["id"] for b in daily_bundles}),
            "unique_capital": len({b["capital"]["id"] for b in daily_bundles}),
            "book_categories": dict(book_cats),
            "risk_mix": dict(risk_mix),
        },
        "highlights": {
            "top_marketing": {
                "date": best_mkt["date"],
                "name": best_mkt["marketing"]["name"],
                "score": best_mkt["marketing"]["impact_score"],
                "swipe_after": best_mkt["marketing"]["swipe_after"],
            },
            "highest_capital": {
                "date": highest_cap["date"],
                "name": highest_cap["capital"]["name"],
                "rate_pct": highest_cap["capital"]["annual_rate_pct"],
            },
            "safest_capital": {
                "date": safest_cap["date"],
                "name": safest_cap["capital"]["name"],
                "risk_score": safest_cap["capital"]["risk_score"],
                "risk_tier": safest_cap["capital"]["risk_tier"],
            },
        },
        "top_actions": top_actions,
        "days": [
            {
                "date": b["date"],
                "edition_number": b["edition_number"],
                "book_title": b["book"]["title"],
                "book_author": b["book"]["author"],
                "book_key_idea": b["book"]["key_idea"],
                "marketing_name": b["marketing"]["name"],
                "marketing_impact": b["marketing"]["impact_score"],
                "capital_name": b["capital"]["name"],
                "capital_risk_tier": b["capital"]["risk_tier"],
                "capital_rate_pct": b["capital"]["annual_rate_pct"],
            }
            for b in daily_bundles
        ],
    }


def build_weekly_card_html(weekly: dict[str, Any], daily_bundles: list[dict[str, Any]]) -> str:
    bar_svg = charts.weekly_diversity_bars_svg(daily_bundles, width=960, height=250)
    rows = "".join(
        f"<tr><td class='mono'>{renderer.esc(d['date'][5:])}</td><td><strong>{renderer.esc(d['book_title'])}</strong></td><td>{renderer.esc(d['marketing_name'])}</td><td>{renderer.esc(d['capital_name'])}</td><td class='mono'>{d['capital_rate_pct']:.1f}%</td></tr>"
        for d in weekly["days"]
    )
    return f"""<!DOCTYPE html><html lang="en"><head><meta charset="utf-8"><style>
{renderer.BASE_CARD_CSS}
.frame {{ border-top: 12px solid #B07D2B; padding: 50px 54px; }}
.top {{ display:flex; justify-content:space-between; align-items:center; padding-bottom:14px; border-bottom:3px double #14181F; }}
.title {{ font-size:44px; line-height:1.05; letter-spacing:-0.8px; margin-top:14px; }}
.stats {{ display:grid; grid-template-columns: repeat(4, 1fr); gap:14px; margin:18px 0; }}
.st {{ background:#FFFFFF; border:1px solid #DED8CC; border-radius:8px; padding:16px; }}
.st-l {{ font-size:10.5px; text-transform:uppercase; letter-spacing:1.3px; color:#525866; font-weight:700; }}
.st-v {{ font-size:28px; font-weight:700; margin-top:4px; }}
.chart {{ background:#FFFFFF; border:1px solid #DED8CC; border-radius:8px; padding:16px; margin-bottom:16px; }}
table {{ width:100%; border-collapse:collapse; background:#FFFFFF; border:1px solid #DED8CC; font-size:13px; }}
th, td {{ text-align:left; padding:9px 12px; border-bottom:1px solid #EDE8DE; }}
th {{ background:#F4EFE6; font-size:10.5px; letter-spacing:1px; text-transform:uppercase; color:#525866; }}
</style></head><body><div class="frame">
  <div>
    <div class="top">
      <div class="eyebrow">Weekly Recap · {renderer.esc(weekly['week_label'])}</div>
      <div class="mono" style="font-size:13px;color:#525866;">{renderer.esc(weekly['start_date'])} → {renderer.esc(weekly['end_date'])}</div>
    </div>
    <h1 class="title serif">Seven Days of Zero-Repeat Edge</h1>
    <div class="stats">
      <div class="st"><div class="st-l">Unique Books</div><div class="st-v mono" style="color:#1B5E43;">{weekly['metrics']['unique_books']}</div></div>
      <div class="st"><div class="st-l">Marketing Tricks</div><div class="st-v mono" style="color:#A63D2F;">{weekly['metrics']['unique_marketing']}</div></div>
      <div class="st"><div class="st-l">Avg Impact</div><div class="st-v mono" style="color:#B07D2B;">{weekly['metrics']['avg_marketing_impact']:.1f}/10</div></div>
      <div class="st"><div class="st-l">Avg Capital Rate</div><div class="st-v mono" style="color:#1B5E43;">{weekly['metrics']['avg_capital_rate_pct']:.1f}%</div></div>
    </div>
    <div class="chart">{bar_svg}</div>
    <table>
      <thead><tr><th>Date</th><th>Book Pickup</th><th>Marketing Edge</th><th>Capital Strategy</th><th>Rate</th></tr></thead>
      <tbody>{rows}</tbody>
    </table>
  </div>
  <div class="footer mono">
    <span>{renderer.esc(config.PUBLICATION_NAME.upper())} · WEEKLY DIGEST</span>
    <span>{weekly['days_covered']} EDITIONS SYNTHESIZED</span>
  </div>
</div></body></html>"""


def build_weekly_html(weekly: dict[str, Any], daily_bundles: list[dict[str, Any]]) -> str:
    bar_svg = charts.weekly_diversity_bars_svg(daily_bundles)
    rows = "".join(
        f"""<tr>
              <td class="mono"><a href="../../daily/{renderer.esc(d['date'])}/index.html">{renderer.esc(d['date'])}</a></td>
              <td><strong>{renderer.esc(d['book_title'])}</strong><br><span style="font-size:12px;color:#525866;">{renderer.esc(d['book_author'])}</span></td>
              <td>{renderer.esc(d['marketing_name'])}<br><span class="mono" style="font-size:11.5px;color:#A63D2F;">Impact {d['marketing_impact']:.1f}/10</span></td>
              <td>{renderer.esc(d['capital_name'])}<br><span class="mono" style="font-size:11.5px;color:#1B5E43;">{renderer.esc(d['capital_risk_tier'])} · {d['capital_rate_pct']:.1f}%</span></td>
            </tr>"""
        for d in weekly["days"]
    )
    key_ideas = "".join(
        f'<div class="idea"><span class="mono" style="color:#B07D2B;font-size:11.5px;">{renderer.esc(d["date"])} · {renderer.esc(d["book_title"])}</span><p>“{renderer.esc(d["book_key_idea"])}”</p></div>'
        for d in weekly["days"]
    )
    checklist = "".join(
        f'<label class="check-row"><input type="checkbox" data-key="{renderer.esc(weekly["week_label"])}-a{i}" /><span>{renderer.esc(act)}</span></label>'
        for i, act in enumerate(weekly["top_actions"])
    )
    return f"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="utf-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1" />
  <title>Weekly Recap {renderer.esc(weekly['week_label'])} — {renderer.esc(config.PUBLICATION_NAME)}</title>
  <style>
    :root {{ --paper:#FAF7F2; --card:#FFFFFF; --tint:#F3EFE7; --ink:#14181F; --muted:#525866; --rule:#DED8CC; --emerald:#1B5E43; --terracotta:#A63D2F; --brass:#B07D2B; }}
    * {{ box-sizing:border-box; }}
    body {{ margin:0; background:var(--paper); color:var(--ink); font-family:'Inter','Liberation Sans',Arial,sans-serif; line-height:1.6; }}
    h1, h2, h3 {{ font-family:'Newsreader','Bitstream Charter',Georgia,serif; }}
    .mono {{ font-family:'JetBrains Mono','Liberation Mono',monospace; }}
    .page {{ max-width:980px; margin:0 auto; padding:34px 26px 64px; }}
    .topbar {{ display:flex; justify-content:space-between; flex-wrap:wrap; gap:10px; margin-bottom:22px; font-size:13px; }}
    .topbar a {{ text-decoration:none; color:var(--ink); border:1px solid var(--rule); padding:7px 14px; border-radius:5px; background:var(--card); font-weight:600; }}
    .btn-dark {{ background:var(--ink) !important; color:var(--paper) !important; border-color:var(--ink) !important; }}
    header {{ border-top:6px solid var(--brass); border-bottom:3px double var(--ink); padding:20px 0; }}
    header h1 {{ margin:6px 0 4px; font-size:clamp(30px,5vw,44px); line-height:1.08; }}
    .stats {{ display:grid; grid-template-columns:repeat(4,1fr); gap:14px; margin:24px 0; }}
    .stat {{ background:var(--card); border:1px solid var(--rule); border-radius:8px; padding:18px; }}
    .stat .l {{ font-size:11px; text-transform:uppercase; letter-spacing:1.2px; color:var(--muted); font-weight:700; }}
    .stat .v {{ font-size:30px; font-weight:700; margin-top:4px; }}
    section {{ background:var(--card); border:1px solid var(--rule); border-radius:8px; padding:28px; margin-bottom:24px; }}
    table {{ width:100%; border-collapse:collapse; font-size:14px; }}
    th, td {{ padding:11px 12px; text-align:left; border-bottom:1px solid var(--rule); vertical-align:top; }}
    th {{ background:var(--tint); font-size:11px; text-transform:uppercase; letter-spacing:1px; color:var(--muted); }}
    td a {{ color:var(--emerald); font-weight:700; text-decoration:none; }}
    .highlights {{ display:grid; grid-template-columns:repeat(3,1fr); gap:14px; }}
    .hl {{ background:var(--tint); border-radius:6px; padding:18px; border-left:4px solid var(--brass); }}
    .idea {{ padding:12px 0; border-bottom:1px solid var(--rule); }}
    .idea p {{ margin:4px 0 0; font-family:'Newsreader','Bitstream Charter',Georgia,serif; font-size:18px; }}
    .check-row {{ display:flex; gap:12px; align-items:flex-start; padding:12px 14px; border:1px solid var(--rule); border-radius:6px; margin-bottom:10px; background:#FDFBF7; cursor:pointer; }}
    .check-row input {{ margin-top:5px; transform:scale(1.15); accent-color:var(--emerald); }}
    .poster {{ width:100%; border-radius:6px; border:1px solid var(--rule); }}
    @media (max-width:760px) {{ .stats, .highlights {{ grid-template-columns:1fr; }} }}
    @media print {{ .topbar, .no-print {{ display:none !important; }} body {{ background:#fff; }} @page {{ size:A4; margin:14mm; }} }}
  </style>
</head>
<body>
  <div class="page">
    <nav class="topbar no-print">
      <a href="../../../docs/index.html">← Archive Home</a>
      <div style="display:flex;gap:8px;">
        <a href="weekly-card.png" download>Recap PNG</a>
        <a href="weekly-recap.pdf" class="btn-dark" download>Download PDF</a>
      </div>
    </nav>
    <header>
      <div class="mono" style="font-size:12px;color:var(--brass);font-weight:700;letter-spacing:1.6px;text-transform:uppercase;">Weekly Recap · {renderer.esc(weekly['week_label'])}</div>
      <h1>{renderer.esc(weekly['start_date'])} to {renderer.esc(weekly['end_date'])}</h1>
      <div style="font-size:13.5px;color:var(--muted);">Synthesized from {weekly['days_covered']} unique daily editions · Single Language: {renderer.esc(weekly['language'])}</div>
    </header>

    <div class="stats">
      <div class="stat"><div class="l">Unique Books</div><div class="v mono" style="color:var(--emerald);">{weekly['metrics']['unique_books']}</div></div>
      <div class="stat"><div class="l">Marketing Tactics</div><div class="v mono" style="color:var(--terracotta);">{weekly['metrics']['unique_marketing']}</div></div>
      <div class="stat"><div class="l">Avg Marketing Impact</div><div class="v mono" style="color:var(--brass);">{weekly['metrics']['avg_marketing_impact']:.1f}/10</div></div>
      <div class="stat"><div class="l">Avg Capital Rate</div><div class="v mono" style="color:var(--emerald);">{weekly['metrics']['avg_capital_rate_pct']:.1f}%</div></div>
    </div>

    <section>
      <h2 style="margin-top:0;">Standout Signals of the Week</h2>
      {f'<p style="font-family:Newsreader,Bitstream Charter,Georgia,serif;font-size:18px;border-left:4px solid var(--emerald);padding:8px 16px;background:var(--tint);margin:0 0 18px;">{renderer.esc(weekly["executive_narrative"])}</p>' if weekly.get("executive_narrative") else ''}
      <div class="highlights">
        <div class="hl" style="border-color:var(--terracotta);">
          <div class="mono" style="font-size:11px;color:var(--terracotta);font-weight:700;">HIGHEST-IMPACT TACTIC</div>
          <h3 style="margin:6px 0;">{renderer.esc(weekly['highlights']['top_marketing']['name'])}</h3>
          <p style="font-size:13px;margin:0;">Score {weekly['highlights']['top_marketing']['score']:.1f}/10 ({renderer.esc(weekly['highlights']['top_marketing']['date'])})</p>
        </div>
        <div class="hl" style="border-color:var(--emerald);">
          <div class="mono" style="font-size:11px;color:var(--emerald);font-weight:700;">HIGHEST ILLUSTRATIVE RATE</div>
          <h3 style="margin:6px 0;">{renderer.esc(weekly['highlights']['highest_capital']['name'])}</h3>
          <p style="font-size:13px;margin:0;">{weekly['highlights']['highest_capital']['rate_pct']:.1f}%/yr benchmark ({renderer.esc(weekly['highlights']['highest_capital']['date'])})</p>
        </div>
        <div class="hl" style="border-color:var(--brass);">
          <div class="mono" style="font-size:11px;color:var(--brass);font-weight:700;">LOWEST-RISK ANCHOR</div>
          <h3 style="margin:6px 0;">{renderer.esc(weekly['highlights']['safest_capital']['name'])}</h3>
          <p style="font-size:13px;margin:0;">Risk {weekly['highlights']['safest_capital']['risk_score']}/10 · {renderer.esc(weekly['highlights']['safest_capital']['risk_tier'])}</p>
        </div>
      </div>
    </section>

    <section>
      <h2 style="margin-top:0;">Weekly Comparison Chart</h2>
      {bar_svg}
    </section>

    <section>
      <h2 style="margin-top:0;">Edition-by-Edition Matrix</h2>
      <table>
        <thead><tr><th>Date</th><th>Book Pickup</th><th>Marketing Edge</th><th>Capital Strategy</th></tr></thead>
        <tbody>{rows}</tbody>
      </table>
    </section>

    <section>
      <h2 style="margin-top:0;">Core Maxims Worth Keeping</h2>
      {key_ideas}
    </section>

    <section>
      <h2 style="margin-top:0;">Next Week's Top 5 Action Commitments</h2>
      <p style="font-size:13.5px;color:var(--muted);margin-top:-6px;">Checkboxes save automatically in your browser.</p>
      {checklist}
    </section>

    <section class="no-print">
      <h2 style="margin-top:0;">Shareable Weekly Poster</h2>
      <img src="weekly-card.png" alt="Weekly recap poster" class="poster" />
    </section>
  </div>
  <script>
    document.querySelectorAll('input[data-key]').forEach((box) => {{
      const k = 'ledger-check-' + box.dataset.key;
      box.checked = localStorage.getItem(k) === '1';
      box.addEventListener('change', () => localStorage.setItem(k, box.checked ? '1' : '0'));
    }});
  </script>
</body>
</html>"""


def generate_weekly_recap(end_date: str | None = None, limit: int = 7) -> dict[str, Any]:
    daily_bundles = load_recent_daily_bundles(limit=limit, end_date=end_date)
    if not daily_bundles:
        raise RuntimeError("No daily editions found to synthesize into a weekly recap.")

    ref_date = end_date or daily_bundles[-1]["date"]
    week_label = iso_week_label(ref_date)
    payload = build_weekly_payload(daily_bundles, week_label)
    ai_narrative = agent.try_gemini_weekly_narrative(payload)
    if ai_narrative:
        payload["executive_narrative"] = ai_narrative

    out_dir = config.WEEKLY_REPORTS_DIR / week_label
    out_dir.mkdir(parents=True, exist_ok=True)
    (out_dir / "data.json").write_text(json.dumps(payload, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")

    html_file = out_dir / "index.html"
    html_file.write_text(build_weekly_html(payload, daily_bundles), encoding="utf-8")

    renderer.render_html_to_png(build_weekly_card_html(payload, daily_bundles), out_dir / "weekly-card.png", 1080, 1080)
    renderer.render_html_to_pdf(html_file, out_dir / "weekly-recap.pdf")

    history = selector.load_history()
    history["weekly_recaps"] = [w for w in history.get("weekly_recaps", []) if w["week_label"] != week_label]
    history["weekly_recaps"].append(
        {
            "week_label": week_label,
            "start_date": payload["start_date"],
            "end_date": payload["end_date"],
            "days_covered": payload["days_covered"],
            "avg_marketing_impact": payload["metrics"]["avg_marketing_impact"],
            "avg_capital_rate_pct": payload["metrics"]["avg_capital_rate_pct"],
        }
    )
    history["weekly_recaps"].sort(key=lambda w: w["week_label"])
    selector.save_history(history)
    return payload
