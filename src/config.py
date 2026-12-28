"""Configuration for Daily Executive Brief (single-language, NPT scheduled)."""

from pathlib import Path
from zoneinfo import ZoneInfo

ROOT_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = ROOT_DIR / "data"
STATE_DIR = ROOT_DIR / "state"
REPORTS_DIR = ROOT_DIR / "reports"
DAILY_REPORTS_DIR = REPORTS_DIR / "daily"
WEEKLY_REPORTS_DIR = REPORTS_DIR / "weekly"
DOCS_DIR = ROOT_DIR / "docs"
UPLOADS_DIR = ROOT_DIR / "uploads"
INCOMING_UPLOADS_DIR = UPLOADS_DIR / "incoming"
PROCESSED_UPLOADS_DIR = UPLOADS_DIR / "processed"

HISTORY_FILE = STATE_DIR / "history.json"
BOOKS_FILE = DATA_DIR / "books.json"
MARKETING_FILE = DATA_DIR / "marketing_tricks.json"
CAPITAL_FILE = DATA_DIR / "capital_strategies.json"

# Single-language edition setting (strictly consistent across daily, weekly, visuals, and archive).
LANGUAGE_CODE = "en"
LANGUAGE_NAME = "English"

# Daily delivery schedule: 8:00 AM Nepal Time (UTC+5:45) -> 02:15 UTC.
TIMEZONE_NAME = "Asia/Kathmandu"
TIMEZONE = ZoneInfo(TIMEZONE_NAME)
SCHEDULE_LABEL = "8:00 AM NPT Daily (02:15 UTC)"

PUBLICATION_NAME = "The Daily Ledger"
PUBLICATION_TAGLINE = "One Book. One Marketing Edge. One Capital Strategy."
REPO_SLUG = "cost2costjnk-wq/daily-executive-brief"

# Weekly recap triggers automatically on Sunday (weekday == 6) or when explicitly invoked.
WEEKLY_RECAP_WEEKDAY = 6

SUPPORTED_IMAGE_EXTENSIONS = {".png", ".jpg", ".jpeg", ".webp"}


def ensure_directories() -> None:
    """Ensure all required output and state directories exist."""
    for path in (
        DATA_DIR,
        STATE_DIR,
        DAILY_REPORTS_DIR,
        WEEKLY_REPORTS_DIR,
        DOCS_DIR,
        INCOMING_UPLOADS_DIR,
        PROCESSED_UPLOADS_DIR,
    ):
        path.mkdir(parents=True, exist_ok=True)
