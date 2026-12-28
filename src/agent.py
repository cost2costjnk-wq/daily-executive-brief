"""Autonomous multi-step daily research agent (live signals + Gemini Search grounding + self-verification)."""

from __future__ import annotations

import json
import os
import re
import urllib.error
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET
from datetime import datetime
from typing import Any

from . import config

RSS_FEEDS = [
    ("Marketing", "https://feeds.feedburner.com/SearchEngineLand"),
    ("Business", "https://hbr.org/resources/pdfs/rss/all"),
    ("Investing", "https://www.investopedia.com/feedbuilder/feed/getfeed?feedName=rss_headline"),
    ("Finance News", "https://feeds.bbci.co.uk/news/business/rss.xml"),
]

REQUIRED_BOOK_KEYS = {"title", "author", "category", "thesis", "pillars", "key_idea", "daily_action"}
REQUIRED_MKT_KEYS = {"name", "category", "trigger", "mechanism", "swipe_before", "swipe_after", "playbook_steps"}
REQUIRED_CAP_KEYS = {"name", "category", "risk_tier", "risk_score", "annual_rate_pct", "core_mechanism", "first_step"}


def normalize_text(text: str) -> str:
    return re.sub(r"[^a-z0-9]+", " ", str(text or "").lower()).strip()


def token_set(text: str) -> set[str]:
    stop = {"the", "a", "an", "of", "for", "to", "in", "and", "or", "with", "on", "your", "how"}
    return {t for t in normalize_text(text).split() if t and t not in stop and len(t) > 1}


def is_duplicate_topic(candidate: str, history_items: list[str], threshold: float = 0.72) -> bool:
    """Detect exact or fuzzy duplicate topic names against previously published editions."""
    norm_cand = normalize_text(candidate)
    if not norm_cand:
        return True
    cand_tokens = token_set(candidate)
    for past in history_items:
        norm_past = normalize_text(past)
        if not norm_past:
            continue
        if norm_cand == norm_past:
            return True
        if len(norm_cand) > 8 and (norm_cand in norm_past or norm_past in norm_cand):
            return True
        past_tokens = token_set(past)
        if cand_tokens and past_tokens:
            overlap = len(cand_tokens & past_tokens) / max(len(cand_tokens), len(past_tokens))
            containment = len(cand_tokens & past_tokens) / min(len(cand_tokens), len(past_tokens))
            if overlap >= threshold or (min(len(cand_tokens), len(past_tokens)) >= 2 and containment >= 0.99):
                return True
    return False


def slug_id(prefix: str, text: str) -> str:
    slug = re.sub(r"[^a-z0-9]+", "-", str(text).lower()).strip("-")[:28]
    return f"{prefix}-ai-{slug or 'entry'}"


def fetch_rss_headlines(limit_per_feed: int = 3, timeout: int = 8) -> list[dict[str, str]]:
    """Fetch fresh real-world business, marketing, and investing headlines from public RSS feeds."""
    signals: list[dict[str, str]] = []
    for topic, url in RSS_FEEDS:
        req = urllib.request.Request(
            url,
            headers={"User-Agent": "DailyLedgerAgent/1.0 (+https://github.com/cost2costjnk-wq/daily-executive-brief)"},
        )
        try:
            with urllib.request.urlopen(req, timeout=timeout) as resp:
                xml_bytes = resp.read()
            root = ET.fromstring(xml_bytes)
            items = root.findall(".//item")[:limit_per_feed]
            for item in items:
                title = (item.findtext("title") or "").strip()
                link = (item.findtext("link") or "").strip()
                if title:
                    signals.append({"topic": topic, "title": re.sub(r"\s+", " ", title)[:160], "url": link})
        except Exception:
            continue
    return signals


def fetch_openlibrary_book_meta(title: str, timeout: int = 8) -> dict[str, Any] | None:
    """Verify real book author, publication year, and ISBN metadata via Open Library API."""
    query = urllib.parse.urlencode({"title": title, "limit": 1})
    url = f"https://openlibrary.org/search.json?{query}"
    req = urllib.request.Request(url, headers={"User-Agent": "DailyLedgerAgent/1.0"})
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            data = json.loads(resp.read().decode("utf-8"))
        docs = data.get("docs") or []
        if not docs:
            return None
        doc = docs[0]
        return {
            "verified_title": doc.get("title"),
            "verified_author": (doc.get("author_name") or [None])[0],
            "first_publish_year": doc.get("first_publish_year"),
            "edition_count": doc.get("edition_count"),
        }
    except Exception:
        return None


def _call_gemini_json(prompt: str, api_key: str, use_search: bool = True, timeout: int = 55) -> tuple[dict[str, Any], list[dict[str, str]]]:
    """Call Gemini API returning parsed JSON and grounding source citations if available."""
    model = os.environ.get("GEMINI_MODEL", "gemini-2.5-flash")
    payload: dict[str, Any] = {
        "contents": [{"parts": [{"text": prompt}]}],
        "generationConfig": {"temperature": 0.65},
    }
    if use_search:
        payload["tools"] = [{"google_search": {}}]
    else:
        payload["generationConfig"]["responseMimeType"] = "application/json"

    url = f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent?key={api_key}"
    req = urllib.request.Request(
        url,
        data=json.dumps(payload).encode("utf-8"),
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        body = json.loads(resp.read().decode("utf-8"))

    candidate = body["candidates"][0]
    parts = candidate.get("content", {}).get("parts", [])
    raw_text = "".join(p.get("text", "") for p in parts).strip()

    # Extract JSON even when grounded response wraps output in markdown code fences.
    fenced = re.search(r"```(?:json)?\s*(\{.*\})\s*```", raw_text, flags=re.DOTALL)
    json_str = fenced.group(1) if fenced else raw_text
    if not json_str.startswith("{"):
        brace = re.search(r"(\{.*\})", raw_text, flags=re.DOTALL)
        if brace:
            json_str = brace.group(1)
    parsed = json.loads(json_str)

    sources: list[dict[str, str]] = []
    grounding = candidate.get("groundingMetadata") or {}
    for chunk in grounding.get("groundingChunks") or []:
        web = chunk.get("web") or {}
        if web.get("uri"):
            sources.append({"title": web.get("title", web["uri"]), "url": web["uri"]})
    return parsed, sources[:6]


def validate_agent_bundle(
    payload: dict[str, Any],
    past_books: list[str],
    past_mkt: list[str],
    past_cap: list[str],
) -> list[str]:
    """Verify schema completeness, non-repetition, and realistic bounds."""
    errors: list[str] = []
    book = payload.get("book") or {}
    mkt = payload.get("marketing") or {}
    cap = payload.get("capital") or {}

    if not REQUIRED_BOOK_KEYS.issubset(book.keys()):
        errors.append(f"book missing keys: {sorted(REQUIRED_BOOK_KEYS - set(book.keys()))}")
    if not isinstance(book.get("pillars"), list) or len(book.get("pillars", [])) < 3:
        errors.append("book.pillars must contain 3 items")
    if not REQUIRED_MKT_KEYS.issubset(mkt.keys()):
        errors.append(f"marketing missing keys: {sorted(REQUIRED_MKT_KEYS - set(mkt.keys()))}")
    if not isinstance(mkt.get("playbook_steps"), list) or len(mkt.get("playbook_steps", [])) < 3:
        errors.append("marketing.playbook_steps must contain 3 items")
    if not REQUIRED_CAP_KEYS.issubset(cap.keys()):
        errors.append(f"capital missing keys: {sorted(REQUIRED_CAP_KEYS - set(cap.keys()))}")

    if book.get("title") and is_duplicate_topic(book["title"], past_books):
        errors.append(f"DUPLICATE book title rejected: '{book['title']}'")
    if mkt.get("name") and is_duplicate_topic(mkt["name"], past_mkt):
        errors.append(f"DUPLICATE marketing tactic rejected: '{mkt['name']}'")
    if cap.get("name") and is_duplicate_topic(cap["name"], past_cap):
        errors.append(f"DUPLICATE capital strategy rejected: '{cap['name']}'")

    try:
        rate = float(cap.get("annual_rate_pct", 0))
        if not (1.0 <= rate <= 35.0):
            errors.append(f"capital.annual_rate_pct out of realistic educational bounds: {rate}")
    except (TypeError, ValueError):
        errors.append("capital.annual_rate_pct must be numeric")

    return errors


def _normalize_agent_bundle(payload: dict[str, Any], edition_date: str) -> dict[str, Any]:
    book = dict(payload["book"])
    mkt = dict(payload["marketing"])
    cap = dict(payload["capital"])

    book.setdefault("id", slug_id("bk", book["title"]))
    book.setdefault("year", int(edition_date[:4]))
    book.setdefault("reading_time", "5 hr")
    book.setdefault("accent", "#1B5E43")
    book.setdefault("decision_context", "Selected dynamically by the daily morning research agent.")
    book["pillars"] = book["pillars"][:3]
    book["source_origin"] = "autonomous-gemini-agent"

    mkt.setdefault("id", slug_id("mk", mkt["name"]))
    mkt.setdefault("difficulty", "Medium")
    mkt["impact_score"] = round(max(6.0, min(9.8, float(mkt.get("impact_score", 8.8)))), 1)
    mkt.setdefault("accent", "#A63D2F")
    mkt.setdefault("real_world_example", "Apply directly to a current campaign or offer page.")
    mkt.setdefault("ethics_guardrail", "Use transparent facts and real customer value—never dark patterns.")
    mkt.setdefault("metric_to_track", "Conversion Rate & Average Order Value")
    mkt["playbook_steps"] = mkt["playbook_steps"][:3]

    cap.setdefault("id", slug_id("cp", cap["name"]))
    cap["risk_score"] = max(1, min(10, int(cap.get("risk_score", 5))))
    cap["annual_rate_pct"] = round(float(cap.get("annual_rate_pct", 8.5)), 1)
    cap.setdefault("liquidity", "Medium")
    cap.setdefault("time_horizon", "3–10 years")
    cap.setdefault("accent", "#1B5E43")
    cap.setdefault("why_money_grows", "Reinvested returns compound on top of prior gains over time.")
    cap.setdefault("risk_controls", "Size positions conservatively and preserve an emergency cash buffer.")

    return {"book": book, "marketing": mkt, "capital": cap}


def _build_research_prompt(
    edition_date: str,
    past_books: list[str],
    past_mkt: list[str],
    past_cap: list[str],
    live_signals: list[dict[str, str]],
    feedback: list[str] | None = None,
) -> str:
    signals_txt = (
        "\n".join(f"- [{s['topic']}] {s['title']}" for s in live_signals[:8])
        if live_signals
        else "- No live RSS signals fetched; use current real-world business, marketing, and finance context."
    )
    feedback_txt = (
        "\nCORRECTION REQUIRED FROM PREVIOUS ATTEMPT:\n" + "\n".join(f"- {e}" for e in feedback)
        if feedback
        else ""
    )
    return f"""You are an autonomous executive research analyst preparing Edition for {edition_date} (8:00 AM Nepal Time) in STRICT SINGLE-LANGUAGE ENGLISH.

TODAY'S LIVE MARKET & BUSINESS SIGNALS (use subtly where relevant):
{signals_txt}

STRICT ZERO-REPEAT EXCLUSION LIST (NEVER pick any item matching or similar to these):
- Excluded Books ({len(past_books)}): {json.dumps(past_books[-60:])}
- Excluded Marketing Tricks ({len(past_mkt)}): {json.dumps(past_mkt[-60:])}
- Excluded Capital Strategies ({len(past_cap)}): {json.dumps(past_cap[-60:])}
{feedback_txt}

TASK:
Research and produce a brand-new, high-grade, deeply insightful executive briefing JSON object with three top-level keys: "book", "marketing", "capital".
1. "book": A real, respected non-fiction book (business, marketing, investing, strategy, psychology, or execution) NOT on the excluded list.
   Required keys: title, author, year (int), category, reading_time, thesis (1-2 crisp sentences), pillars (3 objects each with title and detail), key_idea (1 memorable sentence), daily_action (1 concrete 15-min task), decision_context (1 sentence).
2. "marketing": A sharp, actionable behavioral marketing trick or real-world growth tactic NOT on the excluded list. Ground real_world_example in a real recognizable brand or campaign.
   Required keys: name, category, trigger, difficulty ("Low"|"Medium"|"High"), impact_score (float 7.0-9.6), mechanism, real_world_example, swipe_before, swipe_after, playbook_steps (3 concrete strings), ethics_guardrail, metric_to_track.
3. "capital": A practical, educational "money from money" compounding, cash-flow, or capital-efficiency strategy NOT on the excluded list. Be realistic (annual_rate_pct strictly between 3.0 and 25.0).
   Required keys: name, category, risk_tier ("Conservative"|"Moderate"|"Growth"), risk_score (int 1-9), liquidity, time_horizon, annual_rate_pct (float), core_mechanism, why_money_grows, risk_controls, first_step.

Return ONLY valid JSON — no extra commentary outside the JSON object."""


def run_agentic_daily_cycle(
    edition_date: str,
    history: dict[str, Any],
    mode: str = "auto",
) -> tuple[dict[str, Any] | None, dict[str, Any]]:
    """Run autonomous daily research cycle.

    Returns (generated_bundle_or_None, agent_trace_dict).
    If GEMINI_API_KEY is absent (or mode == 'live-curated'), returns (None, trace) with live signals attached.
    """
    started_at = datetime.now(config.TIMEZONE).strftime("%Y-%m-%d %H:%M:%S NPT")
    steps: list[dict[str, str]] = []

    past_books = [e.get("book_title", "") for e in history.get("editions", [])]
    past_mkt = [e.get("marketing_name", "") for e in history.get("editions", [])]
    past_cap = [e.get("capital_name", "") for e in history.get("editions", [])]
    steps.append(
        {
            "step": "load_memory",
            "status": "ok",
            "detail": f"Loaded exclusion memory: {len(past_books)} books, {len(past_mkt)} marketing tactics, {len(past_cap)} capital strategies.",
        }
    )

    live_signals = fetch_rss_headlines(limit_per_feed=2)
    steps.append(
        {
            "step": "fetch_live_signals",
            "status": "ok" if live_signals else "degraded",
            "detail": f"Collected {len(live_signals)} live RSS headlines across marketing, business, and investing.",
        }
    )

    api_key = os.environ.get("GEMINI_API_KEY", "").strip()
    if mode == "live-curated" or (mode == "auto" and not api_key):
        steps.append(
            {
                "step": "llm_research",
                "status": "skipped",
                "detail": "GEMINI_API_KEY not configured; falling back to curated zero-repeat catalog enriched with live signals.",
            }
        )
        return None, {
            "agent_mode": "live-signals-curated" if live_signals else "curated-fallback",
            "started_at_npt": started_at,
            "completed_at_npt": datetime.now(config.TIMEZONE).strftime("%Y-%m-%d %H:%M:%S NPT"),
            "live_signals": live_signals,
            "grounding_sources": [],
            "attempts": 0,
            "steps": steps,
        }

    if mode == "gemini" and not api_key:
        raise RuntimeError("GEMINI_API_KEY environment variable is required when --agent-mode gemini is set.")

    feedback: list[str] | None = None
    last_error = ""
    for attempt in range(1, 4):
        prompt = _build_research_prompt(edition_date, past_books, past_mkt, past_cap, live_signals, feedback)
        try:
            # Try Search-grounded synthesis first, fall back to JSON-mode Gemini if Search tool unavailable.
            try:
                raw_bundle, sources = _call_gemini_json(prompt, api_key, use_search=True)
                grounding_used = True
            except Exception:
                raw_bundle, sources = _call_gemini_json(prompt, api_key, use_search=False)
                grounding_used = False

            errors = validate_agent_bundle(raw_bundle, past_books, past_mkt, past_cap)
            if errors:
                feedback = errors
                steps.append(
                    {
                        "step": f"verify_attempt_{attempt}",
                        "status": "retry",
                        "detail": "; ".join(errors),
                    }
                )
                continue

            normalized = _normalize_agent_bundle(raw_bundle, edition_date)

            # Enrich book metadata from Open Library when reachable.
            meta = fetch_openlibrary_book_meta(normalized["book"]["title"])
            if meta:
                if meta.get("verified_author"):
                    normalized["book"]["author"] = meta["verified_author"]
                if meta.get("first_publish_year"):
                    normalized["book"]["year"] = int(meta["first_publish_year"])
                normalized["book"]["openlibrary_verified"] = True
                steps.append(
                    {
                        "step": "verify_book_metadata",
                        "status": "ok",
                        "detail": f"Verified '{normalized['book']['title']}' via Open Library.",
                    }
                )

            steps.append(
                {
                    "step": f"verify_attempt_{attempt}",
                    "status": "ok",
                    "detail": f"Passed schema + fuzzy zero-repeat check (grounding={'on' if grounding_used else 'off'}).",
                }
            )
            return normalized, {
                "agent_mode": "gemini-search-agent" if grounding_used else "gemini-json-agent",
                "started_at_npt": started_at,
                "completed_at_npt": datetime.now(config.TIMEZONE).strftime("%Y-%m-%d %H:%M:%S NPT"),
                "live_signals": live_signals,
                "grounding_sources": sources,
                "attempts": attempt,
                "steps": steps,
            }
        except (urllib.error.URLError, json.JSONDecodeError, KeyError, TimeoutError, ValueError) as exc:
            last_error = str(exc)
            steps.append({"step": f"gemini_attempt_{attempt}", "status": "error", "detail": last_error[:200]})
            feedback = [f"Previous call failed: {last_error[:150]}. Return strict valid JSON."]

    steps.append(
        {
            "step": "fallback",
            "status": "ok",
            "detail": f"All 3 AI attempts failed ({last_error[:120]}); falling back gracefully to curated zero-repeat catalog.",
        }
    )
    return None, {
        "agent_mode": "curated-fallback-after-error",
        "started_at_npt": started_at,
        "completed_at_npt": datetime.now(config.TIMEZONE).strftime("%Y-%m-%d %H:%M:%S NPT"),
        "live_signals": live_signals,
        "grounding_sources": [],
        "attempts": 3,
        "steps": steps,
    }


def try_gemini_weekly_narrative(weekly_payload: dict[str, Any]) -> str | None:
    """Optionally synthesize a crisp 3-sentence executive weekly insight via Gemini."""
    api_key = os.environ.get("GEMINI_API_KEY", "").strip()
    if not api_key:
        return None
    summary_input = json.dumps(weekly_payload.get("days", []), ensure_ascii=False)
    prompt = (
        "You are an executive strategist reviewing the last 7 daily briefings below (strictly English). "
        "Write a concise JSON object with key 'executive_narrative' (3 sharp sentences connecting common "
        "themes across the books, marketing tactics, and capital strategies, plus one strategic warning).\n"
        f"WEEK DATA:\n{summary_input}"
    )
    try:
        parsed, _ = _call_gemini_json(prompt, api_key, use_search=False, timeout=30)
        narrative = str(parsed.get("executive_narrative", "")).strip()
        return narrative if len(narrative) > 30 else None
    except Exception:
        return None
