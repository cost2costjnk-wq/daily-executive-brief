"""Non-repeating topic selector, history ledger, image ingestion, and optional Gemini helper."""

from __future__ import annotations

import base64
import hashlib
import json
import mimetypes
import os
import re
import shutil
import subprocess
import urllib.error
import urllib.request
from datetime import datetime
from pathlib import Path
from typing import Any

from . import config


def load_json(path: Path, default: Any = None) -> Any:
    if not path.exists():
        return default
    with path.open("r", encoding="utf-8") as f:
        return json.load(f)


def save_json(path: Path, payload: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8") as f:
        json.dump(payload, f, indent=2, ensure_ascii=False)
        f.write("\n")


def default_history() -> dict[str, Any]:
    return {
        "schema_version": 1,
        "language": config.LANGUAGE_CODE,
        "timezone": config.TIMEZONE_NAME,
        "used_books": [],
        "used_marketing": [],
        "used_capital": [],
        "used_image_hashes": [],
        "cycles": {"books": 1, "marketing": 1, "capital": 1},
        "editions": [],
        "weekly_recaps": [],
    }


def load_history() -> dict[str, Any]:
    history = load_json(config.HISTORY_FILE, default=default_history())
    base = default_history()
    for key, val in base.items():
        history.setdefault(key, val)
    for key, val in base["cycles"].items():
        history["cycles"].setdefault(key, val)
    return history


def save_history(history: dict[str, Any]) -> None:
    save_json(config.HISTORY_FILE, history)


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def humanize_filename(stem: str) -> str:
    cleaned = re.sub(r"[_\-\.]+", " ", stem)
    cleaned = re.sub(r"\s+", " ", cleaned).strip()
    return cleaned.title() if cleaned else "Uploaded Book Feature"


def try_tesseract_ocr(image_path: Path) -> str:
    if shutil.which("tesseract") is None:
        return ""
    try:
        out = subprocess.check_output(
            ["tesseract", str(image_path), "stdout", "--psm", "6"],
            stderr=subprocess.DEVNULL,
            timeout=20,
        )
        text = out.decode("utf-8", errors="ignore").strip()
        return re.sub(r"\s+", " ", text)[:800]
    except Exception:
        return ""


def try_gemini_book_from_image(image_path: Path, ocr_hint: str = "") -> dict[str, Any] | None:
    """Optional Gemini Vision extraction when GEMINI_API_KEY is configured."""
    api_key = os.environ.get("GEMINI_API_KEY", "").strip()
    if not api_key:
        return None
    mime_type, _ = mimetypes.guess_type(str(image_path))
    if not mime_type:
        mime_type = "image/jpeg"
    img_b64 = base64.b64encode(image_path.read_bytes()).decode("ascii")

    prompt = (
        "Analyze this book cover or page image and return ONLY valid JSON in English with keys: "
        "title, author, year (integer or 2026), category, reading_time (e.g. '5 hr'), "
        "thesis (1-2 crisp sentences), pillars (array of 3 objects with title and detail), "
        "key_idea (1 memorable sentence), daily_action (1 concrete 15-min action), "
        "decision_context (1 sentence). "
        f"Optional OCR hint: {ocr_hint[:300]}"
    )
    payload = {
        "contents": [
            {
                "parts": [
                    {"text": prompt},
                    {"inline_data": {"mime_type": mime_type, "data": img_b64}},
                ]
            }
        ],
        "generationConfig": {"responseMimeType": "application/json", "temperature": 0.4},
    }
    url = (
        "https://generativelanguage.googleapis.com/v1beta/models/"
        f"gemini-2.0-flash:generateContent?key={api_key}"
    )
    req = urllib.request.Request(
        url,
        data=json.dumps(payload).encode("utf-8"),
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    try:
        with urllib.request.urlopen(req, timeout=30) as resp:
            body = json.loads(resp.read().decode("utf-8"))
        text = body["candidates"][0]["content"]["parts"][0]["text"]
        parsed = json.loads(text)
        if parsed.get("title") and parsed.get("pillars"):
            return parsed
    except (urllib.error.URLError, KeyError, json.JSONDecodeError, TimeoutError):
        return None
    return None


def discover_incoming_image(explicit_image: Path | None, history: dict[str, Any]) -> Path | None:
    """Return an unseen uploaded image path if supplied explicitly or sitting in uploads/incoming."""
    used_hashes = set(history.get("used_image_hashes", []))
    if explicit_image is not None:
        if not explicit_image.exists():
            raise FileNotFoundError(f"Uploaded image not found: {explicit_image}")
        if sha256_file(explicit_image) in used_hashes:
            raise ValueError(
                f"This image was already featured in an earlier edition (duplicate SHA-256): {explicit_image}"
            )
        return explicit_image

    if not config.INCOMING_UPLOADS_DIR.exists():
        return None
    candidates = sorted(
        p
        for p in config.INCOMING_UPLOADS_DIR.iterdir()
        if p.is_file() and p.suffix.lower() in config.SUPPORTED_IMAGE_EXTENSIONS
    )
    for cand in candidates:
        if sha256_file(cand) not in used_hashes:
            return cand
    return None


def build_book_from_image(
    image_path: Path,
    edition_date: str,
    title_override: str | None = None,
    author_override: str | None = None,
) -> tuple[dict[str, Any], str]:
    """Create a structured book entry anchored to a custom uploaded image."""
    file_hash = sha256_file(image_path)
    short_hash = file_hash[:10]
    ocr_text = try_tesseract_ocr(image_path)
    ai_entry = try_gemini_book_from_image(image_path, ocr_hint=ocr_text)

    if ai_entry:
        book = {
            "id": f"img-{short_hash}",
            "title": title_override or ai_entry.get("title", humanize_filename(image_path.stem)),
            "author": author_override or ai_entry.get("author", "Featured Author"),
            "year": int(ai_entry.get("year") or datetime.now(config.TIMEZONE).year),
            "category": ai_entry.get("category", "Uploaded Feature"),
            "reading_time": ai_entry.get("reading_time", "5 hr"),
            "accent": "#8C5A2B",
            "thesis": ai_entry.get("thesis", ""),
            "pillars": ai_entry.get("pillars", [])[:3],
            "key_idea": ai_entry.get("key_idea", "Turn reading into one measured daily experiment."),
            "daily_action": ai_entry.get("daily_action", "Apply one chapter insight inside today's key work block."),
            "decision_context": ai_entry.get("decision_context", "Custom edition generated from your uploaded image."),
            "source_image_filename": image_path.name,
            "source_image_sha256": file_hash,
            "source_origin": "uploaded-image-gemini",
        }
        return book, file_hash

    inferred_title = title_override or humanize_filename(image_path.stem)
    snippet = ocr_text[:240] if ocr_text else (
        "Custom book image queued for this edition. Configure GEMINI_API_KEY or install "
        "tesseract for automatic cover-text extraction; otherwise the image filename sets the title."
    )
    book = {
        "id": f"img-{short_hash}",
        "title": inferred_title,
        "author": author_override or "Reader Selection",
        "year": int(edition_date[:4]),
        "category": "Uploaded Feature",
        "reading_time": "Self-paced",
        "accent": "#8C5A2B",
        "thesis": snippet,
        "pillars": [
            {
                "title": "Core Observation",
                "detail": "Extract the single sharpest claim or diagram visible on the featured page or cover and restate it in one sentence.",
            },
            {
                "title": "Marketing Cross-Link",
                "detail": "Connect the book's central idea to today's marketing tactic—ask how the insight alters buyer perception or trust.",
            },
            {
                "title": "Capital Application",
                "detail": "Translate the lesson into one measurable money or time allocation rule you can test for 7 days.",
            },
        ],
        "key_idea": "One photographed page turned into action beats a shelf of unread summaries.",
        "daily_action": f"Write 3 bullet takeaways from '{inferred_title}' next to this edition before 9:00 AM.",
        "decision_context": "Custom edition created from your uploaded book or page image.",
        "source_image_filename": image_path.name,
        "source_image_sha256": file_hash,
        "source_origin": "uploaded-image-local",
    }
    return book, file_hash


def pick_unique_item(
    catalog: list[dict[str, Any]],
    history: dict[str, Any],
    used_key: str,
    cycle_key: str,
    last_category: str | None = None,
    preferred_id: str | None = None,
) -> tuple[dict[str, Any], int]:
    """Select an unused item strictly preventing repeats within each cycle.

    Prefers an item whose category differs from the previous edition for richer variety.
    Once every item in the catalog has been used, increments the cycle counter cleanly.
    """
    if preferred_id:
        for item in catalog:
            if item["id"] == preferred_id:
                cycle = int(history["cycles"].get(cycle_key, 1))
                if item["id"] not in history[used_key]:
                    history[used_key].append(item["id"])
                return dict(item), cycle

    used_ids = set(history.get(used_key, []))
    cycle = int(history["cycles"].get(cycle_key, 1))
    remaining = [item for item in catalog if item["id"] not in used_ids]

    if not remaining:
        # Start a new cycle cleanly; avoid immediately repeating the very last edition's item.
        last_used = history[used_key][-1] if history[used_key] else None
        cycle += 1
        history["cycles"][cycle_key] = cycle
        history[used_key] = []
        remaining = [item for item in catalog if item["id"] != last_used] or list(catalog)

    # Encourage cross-category diversity vs. previous day.
    diverse_pool = [item for item in remaining if item.get("category") != last_category]
    pool = diverse_pool if diverse_pool else remaining

    # Deterministic selection based on total history length + cycle for reproducible tests.
    chosen = pool[0]
    history[used_key].append(chosen["id"])
    return dict(chosen), cycle


def select_daily_bundle(
    edition_date: str,
    explicit_image: Path | None = None,
    title_override: str | None = None,
    author_override: str | None = None,
    allow_existing_date: bool = False,
    agent_bundle: dict[str, Any] | None = None,
    agent_trace: dict[str, Any] | None = None,
) -> tuple[dict[str, Any], dict[str, Any], Path | None]:
    """Pick a completely non-repeating (book, marketing_trick, capital_strategy) bundle."""
    config.ensure_directories()
    history = load_history()

    books = load_json(config.BOOKS_FILE, default=[])
    marketing = load_json(config.MARKETING_FILE, default=[])
    capital = load_json(config.CAPITAL_FILE, default=[])

    if not books or not marketing or not capital:
        raise RuntimeError("Catalog files in data/ must all be non-empty.")

    existing_dates = {e["date"] for e in history.get("editions", [])}
    if edition_date in existing_dates and not allow_existing_date:
        raise ValueError(
            f"Edition for {edition_date} already exists in state/history.json. "
            "Use --force to regenerate or pass a different --date."
        )

    last_edition = history["editions"][-1] if history.get("editions") else {}
    last_book_cat = last_edition.get("book_category")
    last_mkt_cat = last_edition.get("marketing_category")
    last_cap_cat = last_edition.get("capital_category")

    chosen_image = discover_incoming_image(explicit_image, history)
    if agent_bundle is not None and chosen_image is None and not title_override:
        book = dict(agent_bundle["book"])
        trick = dict(agent_bundle["marketing"])
        strategy = dict(agent_bundle["capital"])
        book_cycle = int(history["cycles"].get("books", 1))
        mkt_cycle = int(history["cycles"].get("marketing", 1))
        cap_cycle = int(history["cycles"].get("capital", 1))
        for key, item_id in (("used_books", book["id"]), ("used_marketing", trick["id"]), ("used_capital", strategy["id"])):
            if item_id not in history[key]:
                history[key].append(item_id)
    else:
        if chosen_image is not None:
            book, image_hash = build_book_from_image(
                chosen_image,
                edition_date=edition_date,
                title_override=title_override,
                author_override=author_override,
            )
            book_cycle = int(history["cycles"].get("books", 1))
            history["used_image_hashes"].append(image_hash)
        elif title_override:
            slug = re.sub(r"[^a-z0-9]+", "-", title_override.lower()).strip("-")[:24]
            book = {
                "id": f"custom-{slug}-{edition_date}",
                "title": title_override,
                "author": author_override or "Custom Request",
                "year": int(edition_date[:4]),
                "category": "Custom Selection",
                "reading_time": "Self-paced",
                "accent": "#1B5E43",
                "thesis": f"Focused executive synthesis around '{title_override}', paired with behavioral marketing and compounding capital execution.",
                "pillars": [
                    {"title": "Distill the Thesis", "detail": "Capture the central argument of this book in two crisp sentences without jargon."},
                    {"title": "Extract One Play", "detail": "Convert the strongest chapter into an immediate experiment you can finish within 48 hours."},
                    {"title": "Measure the Outcome", "detail": "Track whether this idea improves conversion, decision speed, or net capital return."},
                ],
                "key_idea": "Reading creates potential energy; immediate execution converts it into compounding results.",
                "daily_action": f"Write one practical takeaway from '{title_override}' and schedule it on today's calendar.",
                "decision_context": "Custom edition requested via CLI or GitHub Actions input.",
                "source_origin": "manual-title",
            }
            book_cycle = int(history["cycles"].get("books", 1))
        else:
            book, book_cycle = pick_unique_item(books, history, "used_books", "books", last_book_cat)

        trick, mkt_cycle = pick_unique_item(marketing, history, "used_marketing", "marketing", last_mkt_cat)
        strategy, cap_cycle = pick_unique_item(capital, history, "used_capital", "capital", last_cap_cat)

    edition_number = len(history.get("editions", [])) + 1
    if allow_existing_date and edition_date in existing_dates:
        history["editions"] = [e for e in history["editions"] if e["date"] != edition_date]
        edition_number = len(history["editions"]) + 1

    trace = agent_trace or {
        "agent_mode": "curated-zero-repeat",
        "live_signals": [],
        "grounding_sources": [],
        "attempts": 0,
        "steps": [],
    }

    bundle = {
        "edition_number": edition_number,
        "date": edition_date,
        "language": config.LANGUAGE_NAME,
        "language_code": config.LANGUAGE_CODE,
        "timezone": config.TIMEZONE_NAME,
        "schedule": config.SCHEDULE_LABEL,
        "generated_at_npt": datetime.now(config.TIMEZONE).strftime("%Y-%m-%d %H:%M NPT"),
        "agent_mode": trace.get("agent_mode", "curated-zero-repeat"),
        "agent_trace": trace,
        "cycles": {
            "books": book_cycle,
            "marketing": mkt_cycle,
            "capital": cap_cycle,
        },
        "catalog_sizes": {
            "books": len(books),
            "marketing": len(marketing),
            "capital": len(capital),
        },
        "used_counts": {
            "books": len(history["used_books"]),
            "marketing": len(history["used_marketing"]),
            "capital": len(history["used_capital"]),
        },
        "book": book,
        "marketing": trick,
        "capital": strategy,
    }

    history["editions"].append(
        {
            "edition_number": edition_number,
            "date": edition_date,
            "agent_mode": trace.get("agent_mode", "curated-zero-repeat"),
            "book_id": book["id"],
            "book_title": book["title"],
            "book_category": book["category"],
            "marketing_id": trick["id"],
            "marketing_name": trick["name"],
            "marketing_category": trick["category"],
            "marketing_impact": trick["impact_score"],
            "capital_id": strategy["id"],
            "capital_name": strategy["name"],
            "capital_category": strategy["category"],
            "capital_risk_tier": strategy["risk_tier"],
            "capital_rate_pct": strategy["annual_rate_pct"],
            "has_uploaded_image": chosen_image is not None,
        }
    )
    history["editions"].sort(key=lambda e: e["date"])

    return bundle, history, chosen_image


def archive_processed_image(image_path: Path, edition_date: str) -> None:
    """Move an incoming image from uploads/incoming into uploads/processed after success."""
    try:
        resolved = image_path.resolve()
        if resolved.parent == config.INCOMING_UPLOADS_DIR.resolve():
            config.PROCESSED_UPLOADS_DIR.mkdir(parents=True, exist_ok=True)
            dest = config.PROCESSED_UPLOADS_DIR / f"{edition_date}_{image_path.name}"
            shutil.move(str(image_path), str(dest))
    except Exception:
        pass
