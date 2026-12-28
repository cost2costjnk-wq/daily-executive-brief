# The Daily Ledger — Daily Executive Brief

An automated, single-language (**English**) high-grade daily briefing system scheduled for **8:00 AM Nepal Time (Asia/Kathmandu, UTC+5:45)** via GitHub Actions.

Every morning, it publishes a zero-repeat edition featuring:
1. **Book Pickup** — Curated executive book synthesis (or a custom edition built from your own uploaded book cover/page image), thesis, 3 core pillars, and a 15-minute daily action.
2. **Marketing Edge** — Behavioral psychology tactic, flow diagram, real-world breakdown, Before/After swipe copy, 3-step playbook, KPI, and ethics guardrail.
3. **Money From Money** — Capital compounding & cash-flow strategy with an illustrative 10-year SVG growth chart vs. 1% idle cash, risk meter, `$1,000` / `$10,000` projection table, and first practical step.
4. **High-Grade Visual Assets** — 4 custom PNG infographic cards (`hero-card.png`, `book-card.png`, `marketing-card.png`, `capital-card.png`) + printable A4 PDF (`report.pdf`) + interactive HTML report (`index.html`).
5. **Weekly Recap (Every Sunday)** — Automatically synthesizes the week's 7 daily editions into a comparison chart, standout highlights, core maxims, printable PDF, shareable poster PNG, and interactive Top-5 action checklist.
6. **Zero-Repeat Guarantee** — Every used book, marketing trick, capital strategy, and uploaded image SHA-256 hash is tracked in `state/history.json` across 36-item curated cycles (never repeats until an entire cycle completes).

---

## Project Structure

```text
daily-executive-brief/
├── .github/workflows/daily_brief.yml   # Automated 02:15 UTC (8:00 AM NPT) daily schedule
├── data/
│   ├── books.json                      # 36 curated book briefs
│   ├── marketing_tricks.json           # 36 behavioral marketing tactics
│   └── capital_strategies.json         # 36 money-from-money frameworks
├── uploads/
│   ├── incoming/                       # Drop your own book/page photos here
│   └── processed/                      # Automatically archived after featuring
├── state/history.json                  # Non-repeating ledger & cycle tracker
├── src/                                # Pure Python 3.12 engine + Chrome PDF/PNG renderer
├── docs/                               # Browsable static archive (GitHub Pages ready)
├── reports/
│   ├── daily/YYYY-MM-DD/               # HTML, PDF, data.json, and 4 PNG visual cards
│   └── weekly/YYYY-Www/                # Weekly recap HTML, PDF, data.json, and poster PNG
├── scripts/install_local_cron.sh       # Optional local 8:00 AM NPT cron installer
└── tests/test_engine.py                # Unit test suite
```

## Quick Commands

```bash
# Generate today's daily brief (and Sunday weekly recap automatically)
python3 -m src.generate_report --mode daily

# Generate a daily edition around your own uploaded book image
python3 -m src.generate_report --mode daily --image path/to/book.jpg --book-title "Your Book Title"

# Generate a weekly recap right now
python3 -m src.generate_report --mode weekly

# Preview next selection without writing files
python3 -m src.generate_report --mode daily --dry-run

# Run automated tests
python3 -m unittest discover -s tests -v
```

## Enabling GitHub Pages (Free Browsable Archive)

1. Open repository **Settings → Pages**.
2. Set **Source** to **Deploy from a branch**.
3. Select branch **`main`** and folder **`/docs`**, then click **Save**.

Every daily 8:00 AM NPT GitHub Actions run automatically commits the new edition and refreshes `/docs`.

## Autonomous Daily Agent Mode (Live, Not Static!)

Every morning at **02:15 UTC (8:00 AM NPT)**, `.github/workflows/daily_brief.yml` runs [`src/agent.py`](src/agent.py) through a full multi-step agent loop:

1. **Memory & Exclusion Check** — Reads `state/history.json` so the agent is forbidden from repeating any past book, marketing tactic, capital strategy, or uploaded image hash.
2. **Live Signal Collection** — Pulls fresh marketing, business, and investing RSS headlines plus verifies book metadata via the public **Open Library API**.
3. **AI Research & Synthesis** — When `GEMINI_API_KEY` is saved in repository secrets, uses **Gemini 2.5 Flash + Google Search grounding** to discover and author a **brand-new** daily edition (and Sunday executive narrative synthesis!).
4. **Self-Verification & Retry Loop** — Validates schema completeness, realistic capital return bounds, and runs **fuzzy duplicate detection** (retries up to 3× automatically if any topic is similar to a past edition).
5. **Visual Production & Delivery** — Generates 4 PNG infographic cards + printable A4 PDF + refreshes `/docs` Pages + saves `agent_trace.json`.
6. **8:00 AM Morning Notification** — Opens a fresh **GitHub Issue** titled `[Daily Brief] YYYY-MM-DD — <Book> | <Marketing> | <Capital>` embedding the cover poster and PDF download links so you receive an email/push notification every morning.

### Activate Live AI Agent Runs (2 Minutes)
1. Get a free or paid Gemini API key from Google AI Studio.
2. Go to this repo's **Settings → Secrets and variables → Actions → New repository secret**.
3. Name: `GEMINI_API_KEY`, Value: your key → click **Add secret**. *(Optional: add repository variable `GEMINI_MODEL`, default `gemini-2.5-flash`.)*
4. Click **Actions → Daily Executive Brief Agent (8:00 AM NPT) → Run workflow** to test immediately!

*(Without `GEMINI_API_KEY`, the workflow still runs daily using live RSS signals + the curated 36-day zero-repeat catalog so nothing breaks.)*

> **Disclaimer**: Capital and compounding sections are simplified educational illustrations of financial mechanics—not guaranteed returns or licensed financial advice.
