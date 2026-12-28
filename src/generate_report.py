"""CLI entry point for the autonomous Daily Executive Brief agent (8:00 AM NPT)."""

from __future__ import annotations

import argparse
from datetime import datetime, timedelta
from pathlib import Path

from . import agent, archive, config, renderer, selector, weekly


def today_npt() -> str:
    return datetime.now(config.TIMEZONE).strftime("%Y-%m-%d")


def is_sunday(date_str: str) -> bool:
    return datetime.strptime(date_str, "%Y-%m-%d").weekday() == config.WEEKLY_RECAP_WEEKDAY


def write_issue_digest(bundle: dict, weekly_recap: dict | None = None) -> None:
    """Write a rich markdown morning digest for automated GitHub Issue push delivery."""
    date_str = bundle["date"]
    repo = config.REPO_SLUG
    raw_base = f"https://raw.githubusercontent.com/{repo}/main/reports/daily/{date_str}"
    blob_base = f"https://github.com/{repo}/blob/main/reports/daily/{date_str}"
    pages_url = f"https://{repo.split('/')[0]}.github.io/{repo.split('/')[1]}/reports/daily/{date_str}/index.html"

    book = bundle["book"]
    mkt = bundle["marketing"]
    cap = bundle["capital"]
    mode = bundle.get("agent_mode", "curated-zero-repeat")

    lines = [
        f"## Good Morning — Edition #{bundle['edition_number']:03d} ({date_str})",
        f"**Agent Mode:** `{mode}` · **Language:** `{bundle['language']}` · **Schedule:** `{config.SCHEDULE_LABEL}`",
        "",
        f"![Daily Cover Poster]({raw_base}/hero-card.png)",
        "",
        f"### 01 · Book Pickup — **{book['title']}** (*{book['author']}*)",
        f"> {book['thesis']}",
        f"- **Today's 15-min Action:** {book['daily_action']}",
        "",
        f"### 02 · Marketing Edge — **{mkt['name']}** (`{mkt['impact_score']:.1f}/10`)",
        f"- **Mechanism:** {mkt['mechanism']}",
        f"- **Before:** “{mkt['swipe_before']}”",
        f"- **After:** “{mkt['swipe_after']}”",
        f"- **Track KPI:** {mkt['metric_to_track']}",
        "",
        f"### 03 · Money From Money — **{cap['name']}** (`{cap['risk_tier']}` · `{cap['annual_rate_pct']:.1f}%` illustrative)",
        f"- **Mechanism:** {cap['core_mechanism']}",
        f"- **First Step Today:** {cap['first_step']}",
        "",
        "### Downloads & Interactive View",
        f"- [Read Full Interactive Report]({pages_url})",
        f"- [Download Printable A4 PDF]({blob_base}/report.pdf)",
        f"- Visual Cards: [Book Card PNG]({blob_base}/book-card.png) · [Marketing Card PNG]({blob_base}/marketing-card.png) · [Capital Card PNG]({blob_base}/capital-card.png)",
    ]

    if weekly_recap:
        wk = weekly_recap["week_label"]
        lines += [
            "",
            "---",
            f"## Sunday Weekly Recap — `{wk}` ({weekly_recap['start_date']} → {weekly_recap['end_date']})",
            f"- **Unique Books:** {weekly_recap['metrics']['unique_books']} · **Avg Marketing Impact:** {weekly_recap['metrics']['avg_marketing_impact']:.1f}/10 · **Avg Capital Benchmark:** {weekly_recap['metrics']['avg_capital_rate_pct']:.1f}%",
            f"- [Open Weekly Recap PDF](https://github.com/{repo}/blob/main/reports/weekly/{wk}/weekly-recap.pdf)",
        ]
        if weekly_recap.get("executive_narrative"):
            lines.append(f"> {weekly_recap['executive_narrative']}")

    trace = bundle.get("agent_trace") or {}
    if trace.get("live_signals"):
        lines += ["", "### Live Market & Business Signals Checked"]
        for sig in trace["live_signals"][:5]:
            lines.append(f"- **[{sig['topic']}]** [{sig['title']}]({sig['url']})")

    lines += ["", "_Educational compounding illustrations only — not licensed financial advice._"]

    (config.REPORTS_DIR / "latest-summary.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    (config.REPORTS_DIR / "latest-title.txt").write_text(
        f"[Daily Brief] {date_str} — {book['title']} | {mkt['name']} | {cap['name']}\n",
        encoding="utf-8",
    )


def run_daily(
    date_str: str,
    explicit_image: Path | None = None,
    title_override: str | None = None,
    author_override: str | None = None,
    force: bool = False,
    dry_run: bool = False,
    agent_mode: str = "auto",
) -> dict:
    history_snapshot = selector.load_history()
    agent_bundle = None
    agent_trace = None

    # Only run autonomous topic discovery when the user hasn't forced a specific image or book title.
    if explicit_image is None and not title_override and agent_mode != "static":
        agent_bundle, agent_trace = agent.run_agentic_daily_cycle(
            edition_date=date_str,
            history=history_snapshot,
            mode=agent_mode,
        )

    bundle, history, chosen_image = selector.select_daily_bundle(
        edition_date=date_str,
        explicit_image=explicit_image,
        title_override=title_override,
        author_override=author_override,
        allow_existing_date=force,
        agent_bundle=agent_bundle,
        agent_trace=agent_trace,
    )
    if dry_run:
        print(
            f"[DRY RUN | {bundle['agent_mode']}] {date_str} | Book: {bundle['book']['title']} | "
            f"Marketing: {bundle['marketing']['name']} | Capital: {bundle['capital']['name']}"
        )
        return bundle

    out_dir = renderer.render_daily_edition(bundle, uploaded_image=chosen_image)
    selector.save_history(history)
    if chosen_image is not None:
        selector.archive_processed_image(chosen_image, date_str)
    print(f"Generated daily edition #{bundle['edition_number']:03d} ({bundle['agent_mode']}) for {date_str} -> {out_dir}")
    return bundle


def main() -> None:
    parser = argparse.ArgumentParser(description="Autonomous Daily Executive Brief Agent (8:00 AM NPT)")
    parser.add_argument(
        "--mode",
        choices=["daily", "weekly", "both", "seed-week", "rebuild-archive"],
        default="daily",
        help="Generation mode.",
    )
    parser.add_argument(
        "--agent-mode",
        choices=["auto", "gemini", "live-curated", "static"],
        default="auto",
        help="auto uses live Gemini + Search grounding when GEMINI_API_KEY is set, else live signals + zero-repeat catalog.",
    )
    parser.add_argument("--date", default=today_npt(), help="Edition date (YYYY-MM-DD, NPT).")
    parser.add_argument("--image", type=Path, default=None, help="Optional path to a custom book cover/page image.")
    parser.add_argument("--book-title", default=None, help="Optional custom book title override.")
    parser.add_argument("--book-author", default=None, help="Optional custom book author override.")
    parser.add_argument("--force", action="store_true", help="Regenerate an existing date edition.")
    parser.add_argument("--dry-run", action="store_true", help="Preview selected topics without writing files.")
    args = parser.parse_args()

    config.ensure_directories()
    recap = None

    if args.mode == "daily":
        bundle = run_daily(
            args.date,
            explicit_image=args.image,
            title_override=args.book_title,
            author_override=args.book_author,
            force=args.force,
            dry_run=args.dry_run,
            agent_mode=args.agent_mode,
        )
        if not args.dry_run and is_sunday(args.date):
            recap = weekly.generate_weekly_recap(end_date=args.date, limit=7)
            print(f"Sunday auto-recap generated: {recap['week_label']}")
        if not args.dry_run:
            write_issue_digest(bundle, weekly_recap=recap)

    elif args.mode == "weekly":
        recap = weekly.generate_weekly_recap(end_date=args.date, limit=7)
        print(f"Generated weekly recap {recap['week_label']} ({recap['start_date']} -> {recap['end_date']})")

    elif args.mode == "both":
        bundle = run_daily(
            args.date,
            explicit_image=args.image,
            title_override=args.book_title,
            author_override=args.book_author,
            force=args.force,
            dry_run=args.dry_run,
            agent_mode=args.agent_mode,
        )
        if not args.dry_run:
            recap = weekly.generate_weekly_recap(end_date=args.date, limit=7)
            write_issue_digest(bundle, weekly_recap=recap)
            print(f"Generated weekly recap {recap['week_label']} ({recap['start_date']} -> {recap['end_date']})")

    elif args.mode == "seed-week":
        end_dt = datetime.strptime(args.date, "%Y-%m-%d")
        last_bundle = None
        for offset in range(6, -1, -1):
            d = (end_dt - timedelta(days=offset)).strftime("%Y-%m-%d")
            last_bundle = run_daily(d, force=args.force, dry_run=args.dry_run, agent_mode="static")
        if not args.dry_run and last_bundle:
            recap = weekly.generate_weekly_recap(end_date=args.date, limit=7)
            write_issue_digest(last_bundle, weekly_recap=recap)
            print(f"Generated initial 7-day weekly recap: {recap['week_label']}")

    if not args.dry_run:
        index_path = archive.build_archive()
        print(f"Rebuilt browsable archive -> {index_path}")


if __name__ == "__main__":
    main()
