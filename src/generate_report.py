"""CLI entry point for generating daily briefs, weekly recaps, and the archive."""

from __future__ import annotations

import argparse
from datetime import datetime, timedelta
from pathlib import Path

from . import archive, config, renderer, selector, weekly


def today_npt() -> str:
    return datetime.now(config.TIMEZONE).strftime("%Y-%m-%d")


def is_sunday(date_str: str) -> bool:
    return datetime.strptime(date_str, "%Y-%m-%d").weekday() == config.WEEKLY_RECAP_WEEKDAY


def run_daily(
    date_str: str,
    explicit_image: Path | None = None,
    title_override: str | None = None,
    author_override: str | None = None,
    force: bool = False,
    dry_run: bool = False,
) -> dict:
    bundle, history, chosen_image = selector.select_daily_bundle(
        edition_date=date_str,
        explicit_image=explicit_image,
        title_override=title_override,
        author_override=author_override,
        allow_existing_date=force,
    )
    if dry_run:
        print(
            f"[DRY RUN] {date_str} | Book: {bundle['book']['title']} | "
            f"Marketing: {bundle['marketing']['name']} | Capital: {bundle['capital']['name']}"
        )
        return bundle

    out_dir = renderer.render_daily_edition(bundle, uploaded_image=chosen_image)
    selector.save_history(history)
    if chosen_image is not None:
        selector.archive_processed_image(chosen_image, date_str)
    print(f"Generated daily edition #{bundle['edition_number']:03d} for {date_str} -> {out_dir}")
    return bundle


def main() -> None:
    parser = argparse.ArgumentParser(description="Daily Executive Brief Generator (8:00 AM NPT)")
    parser.add_argument(
        "--mode",
        choices=["daily", "weekly", "both", "seed-week", "rebuild-archive"],
        default="daily",
        help="Generation mode.",
    )
    parser.add_argument("--date", default=today_npt(), help="Edition date (YYYY-MM-DD, NPT).")
    parser.add_argument("--image", type=Path, default=None, help="Optional path to a custom book cover/page image.")
    parser.add_argument("--book-title", default=None, help="Optional custom book title override.")
    parser.add_argument("--book-author", default=None, help="Optional custom book author override.")
    parser.add_argument("--force", action="store_true", help="Regenerate an existing date edition.")
    parser.add_argument("--dry-run", action="store_true", help="Preview selected topics without writing files.")
    args = parser.parse_args()

    config.ensure_directories()

    if args.mode == "daily":
        run_daily(
            args.date,
            explicit_image=args.image,
            title_override=args.book_title,
            author_override=args.book_author,
            force=args.force,
            dry_run=args.dry_run,
        )
        if not args.dry_run and is_sunday(args.date):
            recap = weekly.generate_weekly_recap(end_date=args.date, limit=7)
            print(f"Sunday auto-recap generated: {recap['week_label']}")

    elif args.mode == "weekly":
        recap = weekly.generate_weekly_recap(end_date=args.date, limit=7)
        print(f"Generated weekly recap {recap['week_label']} ({recap['start_date']} -> {recap['end_date']})")

    elif args.mode == "both":
        run_daily(
            args.date,
            explicit_image=args.image,
            title_override=args.book_title,
            author_override=args.book_author,
            force=args.force,
            dry_run=args.dry_run,
        )
        if not args.dry_run:
            recap = weekly.generate_weekly_recap(end_date=args.date, limit=7)
            print(f"Generated weekly recap {recap['week_label']} ({recap['start_date']} -> {recap['end_date']})")

    elif args.mode == "seed-week":
        end_dt = datetime.strptime(args.date, "%Y-%m-%d")
        for offset in range(6, -1, -1):
            d = (end_dt - timedelta(days=offset)).strftime("%Y-%m-%d")
            run_daily(d, force=args.force, dry_run=args.dry_run)
        if not args.dry_run:
            recap = weekly.generate_weekly_recap(end_date=args.date, limit=7)
            print(f"Generated initial 7-day weekly recap: {recap['week_label']}")

    if not args.dry_run:
        index_path = archive.build_archive()
        print(f"Rebuilt browsable archive -> {index_path}")


if __name__ == "__main__":
    main()
