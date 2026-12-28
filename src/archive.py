"""Builds the browsable static editorial archive in docs/ (GitHub Pages ready)."""

from __future__ import annotations

import json
import shutil
from datetime import datetime
from pathlib import Path
from typing import Any

from . import config, selector


def sync_reports_into_docs() -> None:
    """Mirror reports/ into docs/reports/ so GitHub Pages serves HTML, PNG, and PDF directly."""
    docs_reports = config.DOCS_DIR / "reports"
    if docs_reports.exists():
        shutil.rmtree(docs_reports)
    if config.REPORTS_DIR.exists():
        shutil.copytree(config.REPORTS_DIR, docs_reports)

    # Rewrite the archive back-link inside mirrored docs/reports HTML files so it points cleanly to ../../..
    for html_file in docs_reports.rglob("index.html"):
        text = html_file.read_text(encoding="utf-8")
        fixed = text.replace('href="../../../docs/index.html"', 'href="../../../index.html"')
        if fixed != text:
            html_file.write_text(fixed, encoding="utf-8")


ARCHIVE_CSS = """
:root {
  --paper: #FAF7F2;
  --card: #FFFFFF;
  --tint: #F3EFE7;
  --ink: #14181F;
  --muted: #525866;
  --rule: #DED8CC;
  --emerald: #1B5E43;
  --terracotta: #A63D2F;
  --brass: #B07D2B;
}
* { box-sizing: border-box; }
html, body {
  margin: 0;
  padding: 0;
  background: var(--paper);
  color: var(--ink);
  font-family: 'Inter', 'Liberation Sans', -apple-system, BlinkMacSystemFont, sans-serif;
  line-height: 1.55;
}
h1, h2, h3, .serif {
  font-family: 'Newsreader', 'Bitstream Charter', Georgia, 'Liberation Serif', serif;
}
.mono { font-family: 'JetBrains Mono', 'Liberation Mono', monospace; }
.shell { max-width: 1120px; margin: 0 auto; padding: 30px 24px 72px; }

.masthead {
  border-top: 6px solid var(--ink);
  border-bottom: 3px double var(--ink);
  padding: 20px 0 18px;
  display: flex;
  justify-content: space-between;
  align-items: flex-end;
  flex-wrap: wrap;
  gap: 16px;
}
.masthead h1 { margin: 0; font-size: clamp(32px, 5vw, 52px); letter-spacing: -0.8px; line-height: 1.02; }
.mast-sub { font-size: 13.5px; color: var(--muted); margin-top: 6px; }
.mast-meta { text-align: right; font-size: 12px; letter-spacing: 1px; text-transform: uppercase; color: var(--muted); }
.schedule-pill {
  display: inline-block;
  margin-top: 6px;
  padding: 4px 10px;
  border-radius: 4px;
  background: #E9F2EC;
  color: var(--emerald);
  font-weight: 700;
  font-size: 11px;
  letter-spacing: 0.8px;
}

.hero {
  display: grid;
  grid-template-columns: 1.25fr 1fr;
  gap: 28px;
  align-items: center;
  margin: 28px 0 32px;
  background: var(--card);
  border: 1px solid var(--rule);
  border-radius: 8px;
  padding: 26px;
}
.hero img {
  width: 100%;
  border-radius: 6px;
  border: 1px solid var(--rule);
  display: block;
}
.hero-kicker {
  font-size: 11px;
  font-weight: 700;
  letter-spacing: 1.6px;
  text-transform: uppercase;
  color: var(--brass);
}
.hero h2 { margin: 8px 0 10px; font-size: clamp(26px, 3vw, 34px); line-height: 1.15; }
.hero p { margin: 0 0 14px; font-size: 14.5px; color: #3D4451; }
.hero-actions { display: flex; gap: 10px; flex-wrap: wrap; }
.btn {
  display: inline-block;
  text-decoration: none;
  font-size: 13px;
  font-weight: 600;
  padding: 9px 16px;
  border-radius: 5px;
  border: 1px solid var(--ink);
  transition: transform .12s, background .15s;
}
.btn:hover { transform: translateY(-1px); }
.btn-primary { background: var(--ink); color: var(--paper); }
.btn-secondary { background: var(--card); color: var(--ink); border-color: var(--rule); }
.btn-secondary:hover { border-color: var(--ink); }

.kpi-strip {
  display: grid;
  grid-template-columns: repeat(4, 1fr);
  gap: 14px;
  margin-bottom: 28px;
}
.kpi {
  background: var(--card);
  border: 1px solid var(--rule);
  border-radius: 6px;
  padding: 16px 18px;
}
.kpi .label { font-size: 11px; text-transform: uppercase; letter-spacing: 1.2px; color: var(--muted); font-weight: 700; }
.kpi .value { font-size: 26px; font-weight: 700; margin-top: 4px; }
.bar-track { height: 6px; background: var(--tint); border-radius: 99px; margin-top: 8px; overflow: hidden; }
.bar-fill { height: 100%; background: var(--emerald); border-radius: 99px; }

.tabs {
  display: flex;
  gap: 8px;
  flex-wrap: wrap;
  border-bottom: 2px solid var(--ink);
  padding-bottom: 10px;
  margin-bottom: 22px;
}
.tab {
  background: transparent;
  border: 1px solid transparent;
  padding: 8px 16px;
  border-radius: 5px;
  font-size: 13.5px;
  font-weight: 600;
  color: var(--muted);
  cursor: pointer;
}
.tab.active { background: var(--ink); color: var(--paper); }
.tab:hover:not(.active) { color: var(--ink); border-color: var(--rule); }

.toolbar {
  display: flex;
  gap: 12px;
  flex-wrap: wrap;
  margin-bottom: 18px;
}
.toolbar input, .toolbar select {
  padding: 9px 13px;
  border: 1px solid var(--rule);
  border-radius: 5px;
  background: var(--card);
  color: var(--ink);
  font-size: 13.5px;
  min-width: 220px;
}
.grid {
  display: grid;
  grid-template-columns: repeat(auto-fill, minmax(310px, 1fr));
  gap: 18px;
}
.card {
  background: var(--card);
  border: 1px solid var(--rule);
  border-radius: 8px;
  overflow: hidden;
  display: flex;
  flex-direction: column;
  justify-content: space-between;
  transition: border-color .15s, transform .15s;
}
.card:hover { border-color: var(--ink); transform: translateY(-2px); }
.card img { width: 100%; aspect-ratio: 1200/630; object-fit: cover; border-bottom: 1px solid var(--rule); }
.card-body { padding: 18px; }
.card-date { font-size: 11.5px; color: var(--brass); font-weight: 700; letter-spacing: 1px; text-transform: uppercase; }
.card h3 { margin: 6px 0 10px; font-size: 21px; line-height: 1.2; }
.card-list { list-style: none; padding: 0; margin: 0 0 14px; font-size: 13px; color: #3A414D; }
.card-list li { padding: 4px 0; border-bottom: 1px dashed #E7E2D8; }
.card-list li:last-child { border-bottom: none; }
.card-foot { padding: 12px 18px; background: var(--tint); display: flex; justify-content: space-between; align-items: center; font-size: 12.5px; gap: 8px; }
.card-foot a { color: var(--emerald); font-weight: 700; text-decoration: none; }
.card-foot a:hover { text-decoration: underline; }

.panel { background: var(--card); border: 1px solid var(--rule); border-radius: 8px; padding: 24px; }
.ledger-table { width: 100%; border-collapse: collapse; font-size: 13.5px; }
.ledger-table th, .ledger-table td { text-align: left; padding: 10px 12px; border-bottom: 1px solid var(--rule); }
.ledger-table th { font-size: 11px; text-transform: uppercase; letter-spacing: 1px; color: var(--muted); background: var(--tint); }
.badge-used { display: inline-block; padding: 2px 8px; border-radius: 4px; background: #E9F2EC; color: var(--emerald); font-size: 11px; font-weight: 700; }
.code-box {
  background: #14181F;
  color: #FAF7F2;
  padding: 16px 20px;
  border-radius: 6px;
  font-size: 12.5px;
  overflow-x: auto;
}
.hidden { display: none !important; }
footer {
  margin-top: 44px;
  padding-top: 18px;
  border-top: 2px solid var(--ink);
  display: flex;
  justify-content: space-between;
  flex-wrap: wrap;
  gap: 12px;
  font-size: 12px;
  color: var(--muted);
}
@media (max-width: 820px) {
  .hero { grid-template-columns: 1fr; }
  .kpi-strip { grid-template-columns: repeat(2, 1fr); }
  .mast-meta { text-align: left; }
}
"""

ARCHIVE_JS = """
let archiveData = null;

function esc(str) {
  return String(str ?? '').replace(/[&<>"']/g, s => ({
    '&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'
  }[s]));
}

function setTab(tabName) {
  document.querySelectorAll('.tab').forEach(b => b.classList.toggle('active', b.dataset.tab === tabName));
  document.querySelectorAll('.tab-view').forEach(v => v.classList.toggle('hidden', v.id !== 'view-' + tabName));
}

function renderDaily() {
  const q = (document.getElementById('search-input')?.value || '').toLowerCase().trim();
  const riskFilter = document.getElementById('risk-filter')?.value || '';
  const container = document.getElementById('daily-grid');
  const items = [...(archiveData.editions || [])].reverse().filter(ed => {
    const hay = `${ed.date} ${ed.book_title} ${ed.book_category} ${ed.marketing_name} ${ed.capital_name} ${ed.capital_risk_tier}`.toLowerCase();
    const okQ = !q || hay.includes(q);
    const okR = !riskFilter || ed.capital_risk_tier.includes(riskFilter);
    return okQ && okR;
  });
  if (!items.length) {
    container.innerHTML = '<div class="panel"><p>No matching editions found.</p></div>';
    return;
  }
  container.innerHTML = items.map(ed => `
    <article class="card">
      <a href="reports/daily/${esc(ed.date)}/index.html">
        <img src="reports/daily/${esc(ed.date)}/hero-card.png" alt="Edition #${ed.edition_number} cover poster" loading="lazy" />
      </a>
      <div class="card-body">
        <div class="card-date mono">Edition #${String(ed.edition_number).padStart(3,'0')} · ${esc(ed.date)}</div>
        <h3>${esc(ed.book_title)}</h3>
        <ul class="card-list">
          <li><strong>Marketing:</strong> ${esc(ed.marketing_name)} (${Number(ed.marketing_impact).toFixed(1)}/10)</li>
          <li><strong>Capital:</strong> ${esc(ed.capital_name)} (${esc(ed.capital_risk_tier)})</li>
          <li><strong>Illustrative Rate:</strong> ${Number(ed.capital_rate_pct).toFixed(1)}% / yr</li>
        </ul>
      </div>
      <div class="card-foot">
        <a href="reports/daily/${esc(ed.date)}/index.html">Read Full Report →</a>
        <a href="reports/daily/${esc(ed.date)}/report.pdf" download>PDF</a>
      </div>
    </article>
  `).join('');
}

function renderWeekly() {
  const container = document.getElementById('weekly-grid');
  const weeks = [...(archiveData.weekly_recaps || [])].reverse();
  if (!weeks.length) {
    container.innerHTML = '<div class="panel"><p>No weekly recaps generated yet. Recaps publish automatically every Sunday at 8:00 AM NPT.</p></div>';
    return;
  }
  container.innerHTML = weeks.map(w => `
    <article class="card">
      <a href="reports/weekly/${esc(w.week_label)}/index.html">
        <img src="reports/weekly/${esc(w.week_label)}/weekly-card.png" alt="Weekly recap ${esc(w.week_label)}" loading="lazy" />
      </a>
      <div class="card-body">
        <div class="card-date mono">${esc(w.week_label)} · ${esc(w.days_covered)} Days</div>
        <h3>${esc(w.start_date)} → ${esc(w.end_date)}</h3>
        <ul class="card-list">
          <li><strong>Avg Marketing Impact:</strong> ${Number(w.avg_marketing_impact).toFixed(1)} / 10</li>
          <li><strong>Avg Capital Benchmark:</strong> ${Number(w.avg_capital_rate_pct).toFixed(1)}% / yr</li>
        </ul>
      </div>
      <div class="card-foot">
        <a href="reports/weekly/${esc(w.week_label)}/index.html">Open Weekly Recap →</a>
        <a href="reports/weekly/${esc(w.week_label)}/weekly-recap.pdf" download>PDF</a>
      </div>
    </article>
  `).join('');
}

function renderLedger() {
  const tbody = document.getElementById('ledger-body');
  const rows = [...(archiveData.editions || [])].reverse();
  tbody.innerHTML = rows.map(ed => `
    <tr>
      <td class="mono">${esc(ed.date)}</td>
      <td><strong>${esc(ed.book_title)}</strong> <span class="badge-used mono">${esc(ed.book_id)}</span></td>
      <td>${esc(ed.marketing_name)} <span class="badge-used mono">${esc(ed.marketing_id)}</span></td>
      <td>${esc(ed.capital_name)} <span class="badge-used mono">${esc(ed.capital_id)}</span></td>
    </tr>
  `).join('');
}

async function init() {
  if (window.__ARCHIVE_DATA__) {
    archiveData = window.__ARCHIVE_DATA__;
  } else {
    const res = await fetch('archive-data.json');
    archiveData = await res.json();
  }
  document.querySelectorAll('.tab').forEach(b => b.addEventListener('click', () => setTab(b.dataset.tab)));
  document.getElementById('search-input')?.addEventListener('input', renderDaily);
  document.getElementById('risk-filter')?.addEventListener('change', renderDaily);
  renderDaily();
  renderWeekly();
  renderLedger();
}
init();
"""


def build_archive() -> Path:
    """Generate docs/ GitHub Pages archive from state/history.json and reports/."""
    config.ensure_directories()
    sync_reports_into_docs()

    history = selector.load_history()
    books = selector.load_json(config.BOOKS_FILE, default=[])
    marketing = selector.load_json(config.MARKETING_FILE, default=[])
    capital = selector.load_json(config.CAPITAL_FILE, default=[])

    editions = sorted(history.get("editions", []), key=lambda e: e["date"])
    weekly_recaps = sorted(history.get("weekly_recaps", []), key=lambda w: w["week_label"])
    latest = editions[-1] if editions else None

    archive_payload = {
        "publication_name": config.PUBLICATION_NAME,
        "language": config.LANGUAGE_NAME,
        "timezone": config.TIMEZONE_NAME,
        "schedule": config.SCHEDULE_LABEL,
        "updated_at_npt": datetime.now(config.TIMEZONE).strftime("%Y-%m-%d %H:%M NPT"),
        "catalog_sizes": {
            "books": len(books),
            "marketing": len(marketing),
            "capital": len(capital),
        },
        "used_counts": {
            "books": len(history.get("used_books", [])),
            "marketing": len(history.get("used_marketing", [])),
            "capital": len(history.get("used_capital", [])),
        },
        "cycles": history.get("cycles", {"books": 1, "marketing": 1, "capital": 1}),
        "editions": editions,
        "weekly_recaps": weekly_recaps,
    }

    (config.DOCS_DIR / "archive-data.json").write_text(
        json.dumps(archive_payload, indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
    )
    (config.DOCS_DIR / "styles.css").write_text(ARCHIVE_CSS.strip() + "\n", encoding="utf-8")
    (config.DOCS_DIR / "app.js").write_text(ARCHIVE_JS.strip() + "\n", encoding="utf-8")

    # Prevent GitHub Pages Jekyll from ignoring folders.
    (config.DOCS_DIR / ".nojekyll").write_text("", encoding="utf-8")

    total_books = max(len(books), 1)
    used_books = len(history.get("used_books", []))
    pct = min(100, round((used_books / total_books) * 100))

    if latest:
        hero_html = f"""<section class="hero">
          <a href="reports/daily/{latest['date']}/index.html">
            <img src="reports/daily/{latest['date']}/hero-card.png" alt="Latest edition cover poster" />
          </a>
          <div>
            <div class="hero-kicker mono">Latest Edition · #{latest['edition_number']:03d} · {latest['date']}</div>
            <h2>{latest['book_title']}</h2>
            <p><strong>Marketing Edge:</strong> {latest['marketing_name']} ({latest['marketing_impact']:.1f}/10)<br/>
               <strong>Money From Money:</strong> {latest['capital_name']} ({latest['capital_risk_tier']} risk, {latest['capital_rate_pct']:.1f}% illustrative)</p>
            <div class="hero-actions">
              <a class="btn btn-primary" href="reports/daily/{latest['date']}/index.html">Open Today's Report</a>
              <a class="btn btn-secondary" href="reports/daily/{latest['date']}/report.pdf" download>Download PDF</a>
              <a class="btn btn-secondary" href="reports/daily/{latest['date']}/book-card.png" download>Book Card PNG</a>
            </div>
          </div>
        </section>"""
    else:
        hero_html = '<section class="panel"><p>No daily editions generated yet.</p></section>'

    index_html = f"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="utf-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1" />
  <title>{config.PUBLICATION_NAME} — Daily Book, Marketing & Capital Briefs</title>
  <meta name="description" content="Automated daily 8:00 AM NPT executive reports: non-repeating book pickups, marketing tactics, money-from-money strategies, visual cards, PDF exports, and weekly recaps." />
  <link rel="preconnect" href="https://fonts.googleapis.com" />
  <link rel="preconnect" href="https://fonts.gstatic.com" crossorigin />
  <link href="https://fonts.googleapis.com/css2?family=Newsreader:opsz,wght@6..72,600;6..72,700&family=Inter:wght@400;500;600;700&family=JetBrains+Mono:wght@500;700&display=swap" rel="stylesheet" />
  <link rel="stylesheet" href="styles.css" />
</head>
<body>
  <div class="shell">
    <header class="masthead">
      <div>
        <h1>{config.PUBLICATION_NAME}</h1>
        <div class="mast-sub">{config.PUBLICATION_TAGLINE}</div>
      </div>
      <div class="mast-meta mono">
        <div>Single Language: {config.LANGUAGE_NAME}</div>
        <div class="schedule-pill">● {config.SCHEDULE_LABEL}</div>
      </div>
    </header>

    {hero_html}

    <section class="kpi-strip">
      <div class="kpi">
        <div class="label">Daily Editions</div>
        <div class="value mono">{len(editions)}</div>
      </div>
      <div class="kpi">
        <div class="label">Weekly Recaps</div>
        <div class="value mono">{len(weekly_recaps)}</div>
      </div>
      <div class="kpi">
        <div class="label">Cycle 1 Coverage</div>
        <div class="value mono">{used_books}/{len(books)}</div>
        <div class="bar-track"><div class="bar-fill" style="width:{pct}%;"></div></div>
      </div>
      <div class="kpi">
        <div class="label">Duplicate Topics</div>
        <div class="value mono" style="color:var(--emerald);">0</div>
      </div>
    </section>

    <div class="tabs" role="tablist">
      <button class="tab active" data-tab="daily">Daily Editions</button>
      <button class="tab" data-tab="weekly">Weekly Recaps</button>
      <button class="tab" data-tab="ledger">Zero-Repeat Ledger</button>
      <button class="tab" data-tab="upload">Upload Book Image</button>
    </div>

    <div id="view-daily" class="tab-view">
      <div class="toolbar">
        <input id="search-input" type="search" placeholder="Search books, tactics, strategies, or dates…" />
        <select id="risk-filter">
          <option value="">All Capital Risk Tiers</option>
          <option value="Conservative">Conservative</option>
          <option value="Moderate">Moderate</option>
          <option value="Growth">Growth</option>
        </select>
      </div>
      <div id="daily-grid" class="grid"></div>
    </div>

    <div id="view-weekly" class="tab-view hidden">
      <div id="weekly-grid" class="grid"></div>
    </div>

    <div id="view-ledger" class="tab-view hidden">
      <div class="panel">
        <h2 style="margin-top:0;">Deduplication History Ledger</h2>
        <p style="font-size:14px;color:var(--muted);margin-top:-6px;">Every book, marketing tactic, and capital strategy below is locked inside <code>state/history.json</code> so the engine never repeats an entry within a cycle.</p>
        <div style="overflow-x:auto;">
          <table class="ledger-table">
            <thead><tr><th>Date</th><th>Book Pick</th><th>Marketing Edge</th><th>Capital Strategy</th></tr></thead>
            <tbody id="ledger-body"></tbody>
          </table>
        </div>
      </div>
    </div>

    <div id="view-upload" class="tab-view hidden">
      <div class="panel">
        <h2 style="margin-top:0;">Feature Your Own Book or Page Image</h2>
        <p style="font-size:14.5px;">Drop any <code>.jpg</code>, <code>.png</code>, or <code>.webp</code> photo of a book cover or page into <code>uploads/incoming/</code> and commit it to GitHub — the very next <strong>8:00 AM NPT</strong> automated run picks it up, embeds your photo directly into the visual report cards and PDF, records its SHA-256 hash so it never repeats, and archives it into <code>uploads/processed/</code>.</p>
        <pre class="code-box"><code># Or generate an edition right away with your own image:
python3 -m src.generate_report --mode daily --image path/to/book_cover.jpg --book-title "Your Book Title"

# Optional AI vision extraction (in GitHub Actions Secrets):
# Add GEMINI_API_KEY for automatic cover-text & framework extraction from photos.</code></pre>
      </div>
    </div>

    <footer class="mono">
      <span>{config.PUBLICATION_NAME} · {config.REPO_SLUG}</span>
      <span>Last rebuilt {archive_payload['updated_at_npt']}</span>
    </footer>
  </div>
  <script>window.__ARCHIVE_DATA__ = {json.dumps(archive_payload, ensure_ascii=False)};</script>
  <script src="app.js"></script>
</body>
</html>
"""
    index_path = config.DOCS_DIR / "index.html"
    index_path.write_text(index_html, encoding="utf-8")
    return index_path
