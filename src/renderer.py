"""High-grade editorial HTML report, printable A4 PDF, and PNG visual card renderer."""

from __future__ import annotations

import base64
import html
import mimetypes
import shutil
import subprocess
import tempfile
from pathlib import Path
from typing import Any

from . import charts, config

CHROME_CANDIDATES = [
    "google-chrome",
    "chromium",
    "chromium-browser",
    "/usr/bin/google-chrome",
    "/usr/bin/chromium",
    "/usr/bin/chromium-browser",
]


def esc(value: Any) -> str:
    return html.escape(str(value or ""))


def smart_truncate(text: str, limit: int = 128) -> str:
    text = str(text or "").strip()
    if len(text) <= limit:
        return text
    return text[:limit].rsplit(" ", 1)[0].rstrip(",;:-") + "…"


def find_chrome() -> str | None:
    for candidate in CHROME_CANDIDATES:
        resolved = shutil.which(candidate) if not candidate.startswith("/") else (
            candidate if Path(candidate).exists() else None
        )
        if resolved:
            return resolved
    return None


def image_to_data_uri(image_path: Path) -> str:
    mime, _ = mimetypes.guess_type(str(image_path))
    mime = mime or "image/jpeg"
    b64 = base64.b64encode(image_path.read_bytes()).decode("ascii")
    return f"data:{mime};base64,{b64}"


def copy_book_image_if_present(uploaded_image: Path | None, out_dir: Path) -> Path | None:
    if not uploaded_image or not uploaded_image.exists():
        return None
    ext = uploaded_image.suffix.lower() or ".jpg"
    dest = out_dir / f"source-book{ext}"
    shutil.copy2(uploaded_image, dest)
    return dest


def render_html_to_png(html_content: str, out_path: Path, width: int, height: int) -> bool:
    chrome = find_chrome()
    if chrome:
        with tempfile.NamedTemporaryFile("w", suffix=".html", delete=False, encoding="utf-8") as tmp:
            tmp.write(html_content)
            tmp_path = Path(tmp.name)
        try:
            cmd = [
                chrome,
                "--headless=new",
                "--disable-gpu",
                "--no-sandbox",
                "--disable-dev-shm-usage",
                "--hide-scrollbars",
                f"--window-size={width},{height}",
                "--force-device-scale-factor=1",
                f"--screenshot={out_path}",
                f"file://{tmp_path.resolve()}",
            ]
            subprocess.run(cmd, check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=45)
            return out_path.exists() and out_path.stat().st_size > 1000
        except Exception:
            pass
        finally:
            tmp_path.unlink(missing_ok=True)
    return _pillow_fallback_png(out_path, width, height, title="The Daily Ledger", subtitle=out_path.stem)


def render_html_to_pdf(html_file: Path, out_pdf: Path) -> bool:
    chrome = find_chrome()
    if not chrome:
        return False
    try:
        cmd = [
            chrome,
            "--headless=new",
            "--disable-gpu",
            "--no-sandbox",
            "--disable-dev-shm-usage",
            "--no-pdf-header-footer",
            f"--print-to-pdf={out_pdf}",
            f"file://{html_file.resolve()}",
        ]
        subprocess.run(cmd, check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=60)
        return out_pdf.exists() and out_pdf.stat().st_size > 1000
    except Exception:
        return False


def _pillow_fallback_png(out_path: Path, width: int, height: int, title: str, subtitle: str) -> bool:
    try:
        from PIL import Image, ImageDraw

        img = Image.new("RGB", (width, height), (250, 247, 242))
        draw = ImageDraw.Draw(img)
        draw.rectangle([(36, 36), (width - 36, height - 36)], outline=(27, 94, 67), width=4)
        draw.text((72, 90), title.upper(), fill=(20, 24, 31))
        draw.text((72, 136), subtitle.replace("-", " ").title(), fill=(166, 61, 47))
        img.save(out_path, format="PNG")
        return True
    except Exception:
        return False


BASE_CARD_CSS = """
  * { box-sizing: border-box; margin: 0; padding: 0; }
  body {
    background: #FAF7F2;
    color: #14181F;
    font-family: 'Liberation Sans', -apple-system, BlinkMacSystemFont, 'Segoe UI', Arial, sans-serif;
    -webkit-font-smoothing: antialiased;
    overflow: hidden;
  }
  .serif { font-family: 'Bitstream Charter', Georgia, 'Liberation Serif', serif; }
  .mono { font-family: 'Liberation Mono', ui-monospace, Menlo, monospace; }
  .frame {
    width: 100vw;
    height: 100vh;
    padding: 52px;
    display: flex;
    flex-direction: column;
    justify-content: space-between;
    border-top: 10px solid #14181F;
    background:
      radial-gradient(circle at 96% 4%, rgba(176,125,43,0.10), transparent 38%),
      #FAF7F2;
  }
  .eyebrow {
    font-size: 13px;
    font-weight: 700;
    letter-spacing: 2px;
    text-transform: uppercase;
    color: #B07D2B;
  }
  .rule { height: 1px; background: #DED8CC; width: 100%; }
  .footer {
    display: flex;
    justify-content: space-between;
    align-items: center;
    padding-top: 18px;
    border-top: 2px solid #14181F;
    font-size: 13px;
    color: #525866;
  }
"""


def build_hero_card_html(bundle: dict[str, Any]) -> str:
    book = bundle["book"]
    mkt = bundle["marketing"]
    cap = bundle["capital"]
    end_10k = charts.compounding_projection(10000, float(cap["annual_rate_pct"]), 10)[-1]
    return f"""<!DOCTYPE html><html lang="en"><head><meta charset="utf-8"><style>
{BASE_CARD_CSS}
.frame {{ padding: 44px 56px; border-top: 12px solid #1B5E43; }}
.mast {{ display:flex; justify-content:space-between; align-items:baseline; padding-bottom:14px; border-bottom:3px double #14181F; }}
.mast-title {{ font-size: 46px; font-weight:700; letter-spacing:-0.8px; line-height:1; }}
.meta {{ font-size:13px; letter-spacing:1.2px; text-transform:uppercase; color:#525866; }}
.sub-bar {{ display:flex; justify-content:space-between; padding:10px 0; font-size:12px; text-transform:uppercase; letter-spacing:1.4px; color:#525866; border-bottom:1px solid #DED8CC; }}
.cols {{ display:grid; grid-template-columns: repeat(3, 1fr); gap:28px; margin: 22px 0; flex:1; align-items:stretch; }}
.col {{ background:#FFFFFF; border:1px solid #DED8CC; border-radius:6px; padding:24px; display:flex; flex-direction:column; justify-content:space-between; }}
.tag {{ font-size:11px; font-weight:700; letter-spacing:1.8px; text-transform:uppercase; margin-bottom:10px; }}
.col h2 {{ font-size:25px; line-height:1.18; margin-bottom:10px; }}
.col p {{ font-size:14.5px; line-height:1.5; color:#3F4652; }}
.kpi {{ margin-top:16px; padding-top:12px; border-top:1px solid #EDE8DE; font-size:13px; font-weight:700; }}
</style></head><body><div class="frame">
  <div>
    <div class="mast">
      <div class="mast-title serif">{esc(config.PUBLICATION_NAME)}</div>
      <div class="meta mono">Edition #{bundle['edition_number']:03d} · {esc(bundle['date'])}</div>
    </div>
    <div class="sub-bar">
      <span>{esc(config.PUBLICATION_TAGLINE)}</span>
      <span>Single Language: {esc(bundle['language'])} · {esc(config.SCHEDULE_LABEL)}</span>
    </div>
  </div>
  <div class="cols">
    <div class="col">
      <div>
        <div class="tag" style="color:#1B5E43;">01 · Book Pickup</div>
        <h2 class="serif">{esc(book['title'])}</h2>
        <p>{esc(smart_truncate(book['thesis'], 135))}</p>
      </div>
      <div class="kpi mono" style="color:#1B5E43;">{esc(book['author'])} · {esc(book['category'])}</div>
    </div>
    <div class="col">
      <div>
        <div class="tag" style="color:#A63D2F;">02 · Marketing Edge</div>
        <h2 class="serif">{esc(mkt['name'])}</h2>
        <p>{esc(smart_truncate(mkt['mechanism'], 135))}</p>
      </div>
      <div class="kpi mono" style="color:#A63D2F;">Impact {mkt['impact_score']:.1f}/10 · {esc(mkt['trigger'])}</div>
    </div>
    <div class="col">
      <div>
        <div class="tag" style="color:#B07D2B;">03 · Money From Money</div>
        <h2 class="serif">{esc(cap['name'])}</h2>
        <p>{esc(smart_truncate(cap['core_mechanism'], 135))}</p>
      </div>
      <div class="kpi mono" style="color:#1B5E43;">$10k → {charts.fmt_currency(end_10k)} (10 yrs @ {cap['annual_rate_pct']:.1f}%)</div>
    </div>
  </div>
  <div class="footer mono">
    <span>ZERO-REPEAT LEDGER · CYCLE {bundle['cycles']['books']}</span>
    <span>{esc(config.REPO_SLUG)}</span>
  </div>
</div></body></html>"""


def build_book_card_html(bundle: dict[str, Any], book_image_uri: str | None = None) -> str:
    book = bundle["book"]
    cover_html = (
        f'<img src="{book_image_uri}" alt="Uploaded book cover" style="width:240px;height:328px;object-fit:cover;border-radius:8px;border:1px solid #DED8CC;box-shadow:0 16px 36px rgba(20,24,31,0.16);"/>'
        if book_image_uri
        else charts.book_cover_svg(book, width=240, height=328)
    )
    pillars_html = "".join(
        f"""<div class="pillar">
              <div class="p-num mono">0{i + 1}</div>
              <div>
                <div class="p-title">{esc(p['title'])}</div>
                <div class="p-detail">{esc(p['detail'])}</div>
              </div>
            </div>"""
        for i, p in enumerate(book["pillars"][:3])
    )
    return f"""<!DOCTYPE html><html lang="en"><head><meta charset="utf-8"><style>
{BASE_CARD_CSS}
.frame {{ border-top: 12px solid {esc(book.get('accent', '#1B5E43'))}; padding: 56px; }}
.top {{ display:flex; justify-content:space-between; align-items:center; padding-bottom:18px; border-bottom:2px solid #14181F; }}
.hero {{ display:grid; grid-template-columns: 245px 1fr; gap:36px; align-items:center; margin-top:26px; }}
.title {{ font-size:48px; line-height:1.08; letter-spacing:-0.8px; margin:12px 0; }}
.author {{ font-size:20px; color:#525866; margin-bottom:18px; }}
.thesis {{ font-size:19px; line-height:1.5; color:#24292F; padding-left:18px; border-left:4px solid #B07D2B; }}
.pillars {{ display:flex; flex-direction:column; gap:16px; margin-top:28px; }}
.pillar {{ display:flex; gap:18px; background:#FFFFFF; border:1px solid #DED8CC; border-radius:8px; padding:20px 24px; align-items:flex-start; }}
.p-num {{ font-size:18px; font-weight:700; color:#B07D2B; min-width:34px; }}
.p-title {{ font-size:18px; font-weight:700; margin-bottom:4px; }}
.p-detail {{ font-size:15.5px; line-height:1.45; color:#454C59; }}
.action {{ margin-top:22px; background:#14181F; color:#FAF7F2; padding:18px 24px; border-radius:8px; font-size:15.5px; line-height:1.45; }}
.action strong {{ color:#D8B36A; text-transform:uppercase; font-size:12px; letter-spacing:1.5px; display:block; margin-bottom:4px; }}
</style></head><body><div class="frame">
  <div>
    <div class="top">
      <div class="eyebrow">01 · Daily Book Brief</div>
      <div class="mono" style="font-size:14px;color:#525866;">{esc(bundle['date'])} · #{bundle['edition_number']:03d}</div>
    </div>
    <div class="hero">
      <div>{cover_html}</div>
      <div>
        <div class="mono" style="font-size:12px;letter-spacing:1.5px;text-transform:uppercase;color:{esc(book.get('accent', '#1B5E43'))};font-weight:700;">{esc(book['category'])} · {esc(book['reading_time'])}</div>
        <h1 class="title serif">{esc(book['title'])}</h1>
        <div class="author">{esc(book['author'])} ({esc(book['year'])})</div>
        <div class="thesis serif">{esc(book['thesis'])}</div>
      </div>
    </div>
    <div class="pillars">{pillars_html}</div>
    <div class="action">
      <strong>Today's 15-Minute Action</strong>
      {esc(book['daily_action'])}
    </div>
  </div>
  <div class="footer mono">
    <span>{esc(config.PUBLICATION_NAME.upper())} · BOOK PICKUP</span>
    <span>SINGLE LANGUAGE: {esc(bundle['language'].upper())}</span>
  </div>
</div></body></html>"""


def build_marketing_card_html(bundle: dict[str, Any]) -> str:
    mkt = bundle["marketing"]
    steps_html = "".join(
        f'<div class="step"><span class="s-idx mono">{i + 1}</span><span>{esc(s)}</span></div>'
        for i, s in enumerate(mkt["playbook_steps"][:3])
    )
    flow_svg = charts.marketing_flow_svg(mkt, width=960, height=96)
    return f"""<!DOCTYPE html><html lang="en"><head><meta charset="utf-8"><style>
{BASE_CARD_CSS}
.frame {{ border-top: 12px solid #A63D2F; padding: 56px; }}
.top {{ display:flex; justify-content:space-between; align-items:center; padding-bottom:18px; border-bottom:2px solid #14181F; }}
.head {{ display:flex; justify-content:space-between; align-items:flex-end; margin-top:26px; gap:24px; }}
.title {{ font-size:50px; line-height:1.06; letter-spacing:-0.8px; margin-top:8px; }}
.score-box {{ background:#A63D2F; color:#FAF7F2; padding:16px 24px; border-radius:8px; text-align:center; min-width:142px; }}
.score-val {{ font-size:38px; font-weight:700; line-height:1; }}
.score-lbl {{ font-size:11px; letter-spacing:1.5px; text-transform:uppercase; opacity:0.85; margin-top:4px; }}
.mech {{ font-size:19px; line-height:1.5; color:#24292F; margin:20px 0; }}
.swipe {{ display:grid; grid-template-columns: 1fr 1fr; gap:18px; margin:18px 0; }}
.sw-box {{ border-radius:8px; padding:22px; border:1px solid #DED8CC; }}
.sw-before {{ background:#F3ECE8; }}
.sw-after {{ background:#EBF3EE; border-color:#1B5E43; }}
.sw-label {{ font-size:11.5px; font-weight:700; letter-spacing:1.6px; text-transform:uppercase; margin-bottom:8px; }}
.sw-text {{ font-size:17px; line-height:1.45; font-weight:600; color:#14181F; }}
.steps {{ display:flex; flex-direction:column; gap:12px; margin-top:16px; }}
.step {{ display:flex; gap:16px; align-items:center; background:#FFFFFF; border:1px solid #DED8CC; border-radius:8px; padding:16px 20px; font-size:16px; line-height:1.4; }}
.s-idx {{ width:30px; height:30px; border-radius:50%; background:#14181F; color:#FAF7F2; display:flex; align-items:center; justify-content:center; font-size:13px; font-weight:700; flex-shrink:0; }}
.kpi {{ margin-top:16px; font-size:14.5px; color:#525866; background:#F4EFE6; padding:14px 20px; border-radius:6px; }}
</style></head><body><div class="frame">
  <div>
    <div class="top">
      <div class="eyebrow" style="color:#A63D2F;">02 · Daily Marketing Trick</div>
      <div class="mono" style="font-size:14px;color:#525866;">{esc(bundle['date'])} · #{bundle['edition_number']:03d}</div>
    </div>
    <div class="head">
      <div>
        <div class="mono" style="font-size:12px;letter-spacing:1.5px;text-transform:uppercase;color:#A63D2F;font-weight:700;">{esc(mkt['category'])} · {esc(mkt['trigger'])}</div>
        <h1 class="title serif">{esc(mkt['name'])}</h1>
      </div>
      <div class="score-box">
        <div class="score-val mono">{mkt['impact_score']:.1f}</div>
        <div class="score-lbl">Impact / 10</div>
      </div>
    </div>
    <p class="mech">{esc(mkt['mechanism'])}</p>
    <div style="margin:14px 0 20px;">{flow_svg}</div>
    <div class="swipe">
      <div class="sw-box sw-before">
        <div class="sw-label" style="color:#A63D2F;">Before (Weak Copy)</div>
        <div class="sw-text">“{esc(mkt['swipe_before'])}”</div>
      </div>
      <div class="sw-box sw-after">
        <div class="sw-label" style="color:#1B5E43;">After (High-Converting)</div>
        <div class="sw-text">“{esc(mkt['swipe_after'])}”</div>
      </div>
    </div>
    <div class="steps">{steps_html}</div>
    <div class="kpi"><strong>Primary KPI:</strong> {esc(mkt['metric_to_track'])} &nbsp;·&nbsp; <strong>Ethics Check:</strong> {esc(mkt['ethics_guardrail'])}</div>
  </div>
  <div class="footer mono">
    <span>{esc(config.PUBLICATION_NAME.upper())} · MARKETING EDGE</span>
    <span>DIFFICULTY: {esc(mkt['difficulty'].upper())}</span>
  </div>
</div></body></html>"""


def build_capital_card_html(bundle: dict[str, Any]) -> str:
    cap = bundle["capital"]
    rate = float(cap["annual_rate_pct"])
    p1k_5 = charts.compounding_projection(1000, rate, 5)[-1]
    p1k_10 = charts.compounding_projection(1000, rate, 10)[-1]
    p10k_10 = charts.compounding_projection(10000, rate, 10)[-1]
    p10k_idle = charts.compounding_projection(10000, 1.0, 10)[-1]

    chart_svg = charts.compounding_chart_svg(rate, principal=10000.0, years=10, accent=cap.get("accent", "#1B5E43"), width=920, height=270)
    risk_svg = charts.risk_meter_svg(int(cap["risk_score"]), cap["risk_tier"], width=300, height=44)

    return f"""<!DOCTYPE html><html lang="en"><head><meta charset="utf-8"><style>
{BASE_CARD_CSS}
.frame {{ border-top: 12px solid #1B5E43; padding: 56px; }}
.top {{ display:flex; justify-content:space-between; align-items:center; padding-bottom:18px; border-bottom:2px solid #14181F; }}
.title {{ font-size:46px; line-height:1.08; letter-spacing:-0.8px; margin:10px 0 12px; }}
.mech {{ font-size:18.5px; line-height:1.5; color:#24292F; margin-bottom:18px; }}
.chart-box {{ background:#FFFFFF; border:1px solid #DED8CC; border-radius:8px; padding:22px 24px; margin:14px 0 20px; }}
.stats {{ display:grid; grid-template-columns: repeat(3, 1fr); gap:16px; margin-bottom:18px; }}
.stat {{ background:#FFFFFF; border:1px solid #DED8CC; border-radius:8px; padding:18px 20px; }}
.st-lbl {{ font-size:11px; letter-spacing:1.4px; text-transform:uppercase; color:#525866; font-weight:700; }}
.st-val {{ font-size:30px; font-weight:700; color:#1B5E43; margin-top:4px; }}
.st-sub {{ font-size:12.5px; color:#525866; margin-top:4px; }}
.meta-row {{ display:flex; justify-content:space-between; align-items:center; background:#F4EFE6; padding:16px 22px; border-radius:8px; margin-bottom:16px; }}
.action {{ background:#14181F; color:#FAF7F2; padding:18px 24px; border-radius:8px; font-size:15.5px; line-height:1.45; }}
.action strong {{ color:#D8B36A; text-transform:uppercase; font-size:12px; letter-spacing:1.5px; display:block; margin-bottom:4px; }}
.disc {{ font-size:11.5px; color:#6B7280; margin-top:10px; }}
</style></head><body><div class="frame">
  <div>
    <div class="top">
      <div class="eyebrow" style="color:#1B5E43;">03 · Money From Money Strategy</div>
      <div class="mono" style="font-size:14px;color:#525866;">{esc(bundle['date'])} · #{bundle['edition_number']:03d}</div>
    </div>
    <div class="mono" style="font-size:12px;letter-spacing:1.5px;text-transform:uppercase;color:#1B5E43;font-weight:700;margin-top:22px;">{esc(cap['category'])} · HORIZON: {esc(cap['time_horizon'])}</div>
    <h1 class="title serif">{esc(cap['name'])}</h1>
    <p class="mech">{esc(cap['core_mechanism'])}</p>
    <div class="chart-box">{chart_svg}</div>
    <div class="stats">
      <div class="stat">
        <div class="st-lbl">$1,000 in 5 Years</div>
        <div class="st-val mono">{charts.fmt_currency(p1k_5)}</div>
        <div class="st-sub">At {rate:.1f}% illustrative annual rate</div>
      </div>
      <div class="stat">
        <div class="st-lbl">$1,000 in 10 Years</div>
        <div class="st-val mono">{charts.fmt_currency(p1k_10)}</div>
        <div class="st-sub">Compounded annually</div>
      </div>
      <div class="stat">
        <div class="st-lbl">Edge Over 1% Cash ($10k)</div>
        <div class="st-val mono">+{charts.fmt_currency(p10k_10 - p10k_idle)}</div>
        <div class="st-sub">10-year illustrative surplus</div>
      </div>
    </div>
    <div class="meta-row">
      <div>{risk_svg}</div>
      <div style="text-align:right;font-size:13.5px;color:#24292F;"><strong>Liquidity:</strong> {esc(cap['liquidity'])}</div>
    </div>
    <div class="action">
      <strong>First Practical Step</strong>
      {esc(cap['first_step'])}
    </div>
    <div class="disc">Educational framework only — illustrative compounding assumptions are not guaranteed returns or licensed financial advice.</div>
  </div>
  <div class="footer mono">
    <span>{esc(config.PUBLICATION_NAME.upper())} · CAPITAL STRATEGY</span>
    <span>{esc(cap['risk_tier'].upper())} RISK · {rate:.1f}% BENCHMARK</span>
  </div>
</div></body></html>"""


def build_daily_report_html(bundle: dict[str, Any], copied_book_image: str | None = None) -> str:
    book = bundle["book"]
    mkt = bundle["marketing"]
    cap = bundle["capital"]
    rate = float(cap["annual_rate_pct"])

    p1k_5 = charts.compounding_projection(1000, rate, 5)[-1]
    p1k_10 = charts.compounding_projection(1000, rate, 10)[-1]
    p10k_5 = charts.compounding_projection(10000, rate, 5)[-1]
    p10k_10 = charts.compounding_projection(10000, rate, 10)[-1]

    cover_html = (
        f'<img src="{esc(copied_book_image)}" alt="Uploaded cover for {esc(book["title"])}" class="uploaded-cover"/>'
        if copied_book_image
        else charts.book_cover_svg(book, width=210, height=288)
    )
    comp_svg = charts.compounding_chart_svg(rate, principal=10000.0, years=10, accent=cap.get("accent", "#1B5E43"))
    flow_svg = charts.marketing_flow_svg(mkt)
    risk_svg = charts.risk_meter_svg(int(cap["risk_score"]), cap["risk_tier"])

    pillars_html = "".join(
        f"""<div class="pillar-card">
              <div class="pillar-idx mono">0{i + 1}</div>
              <h3>{esc(p['title'])}</h3>
              <p>{esc(p['detail'])}</p>
            </div>"""
        for i, p in enumerate(book["pillars"])
    )
    steps_html = "".join(
        f'<li><strong>Step {i + 1}:</strong> {esc(step)}</li>'
        for i, step in enumerate(mkt["playbook_steps"])
    )

    return f"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="utf-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1" />
  <title>{esc(config.PUBLICATION_NAME)} — Edition #{bundle['edition_number']:03d} ({esc(bundle['date'])})</title>
  <meta name="description" content="Daily executive brief: {esc(book['title'])}, {esc(mkt['name'])}, and {esc(cap['name'])}." />
  <link rel="preconnect" href="https://fonts.googleapis.com" />
  <link rel="preconnect" href="https://fonts.gstatic.com" crossorigin />
  <link href="https://fonts.googleapis.com/css2?family=Newsreader:ital,opsz,wght@0,6..72,500;0,6..72,700;1,6..72,400&family=Inter:wght@400;500;600;700&family=JetBrains+Mono:wght@500;700&display=swap" rel="stylesheet" />
  <style>
    :root {{
      --paper: #FAF7F2;
      --card: #FFFFFF;
      --tint: #F3EFE7;
      --ink: #14181F;
      --muted: #525866;
      --rule: #DED8CC;
      --emerald: #1B5E43;
      --terracotta: #A63D2F;
      --brass: #B07D2B;
    }}
    * {{ box-sizing: border-box; }}
    html, body {{ margin: 0; padding: 0; background: var(--paper); color: var(--ink); font-family: 'Inter', 'Liberation Sans', -apple-system, sans-serif; line-height: 1.6; }}
    h1, h2, h3, .serif {{ font-family: 'Newsreader', 'Bitstream Charter', Georgia, 'Liberation Serif', serif; }}
    .mono {{ font-family: 'JetBrains Mono', 'Liberation Mono', monospace; }}
    .page {{ max-width: 980px; margin: 0 auto; padding: 36px 28px 64px; }}
    .topbar {{ display: flex; justify-content: space-between; align-items: center; gap: 12px; flex-wrap: wrap; margin-bottom: 24px; font-size: 13px; }}
    .topbar a {{ color: var(--ink); text-decoration: none; font-weight: 600; border: 1px solid var(--rule); padding: 7px 14px; border-radius: 5px; background: var(--card); }}
    .topbar a:hover {{ border-color: var(--ink); }}
    .btn-print {{ background: var(--ink); color: var(--paper) !important; border-color: var(--ink) !important; }}
    .masthead {{ border-top: 6px solid var(--ink); border-bottom: 3px double var(--ink); padding: 22px 0 18px; display: flex; justify-content: space-between; align-items: baseline; flex-wrap: wrap; gap: 12px; }}
    .masthead h1 {{ margin: 0; font-size: clamp(32px, 5vw, 48px); letter-spacing: -0.6px; line-height: 1.05; }}
    .edition-meta {{ font-size: 12.5px; text-transform: uppercase; letter-spacing: 1.4px; color: var(--muted); }}
    .substrip {{ display: flex; justify-content: space-between; flex-wrap: wrap; gap: 8px; padding: 10px 0; border-bottom: 1px solid var(--rule); font-size: 12px; letter-spacing: 1px; text-transform: uppercase; color: var(--muted); }}
    .toc {{ display: grid; grid-template-columns: repeat(3, 1fr); gap: 14px; margin: 26px 0 34px; }}
    .toc a {{ text-decoration: none; color: inherit; background: var(--card); border: 1px solid var(--rule); border-radius: 6px; padding: 16px; transition: border-color .15s, transform .15s; }}
    .toc a:hover {{ border-color: var(--ink); transform: translateY(-2px); }}
    .toc .k {{ font-size: 11px; font-weight: 700; text-transform: uppercase; letter-spacing: 1.4px; margin-bottom: 6px; }}
    .toc .v {{ font-family: 'Newsreader', 'Bitstream Charter', Georgia, serif; font-size: 18px; font-weight: 700; line-height: 1.25; }}
    section.chapter {{ background: var(--card); border: 1px solid var(--rule); border-radius: 8px; padding: 34px; margin-bottom: 30px; page-break-inside: avoid; }}
    .chapter-head {{ display: flex; justify-content: space-between; align-items: center; padding-bottom: 12px; margin-bottom: 22px; border-bottom: 2px solid var(--ink); font-size: 12px; font-weight: 700; text-transform: uppercase; letter-spacing: 1.6px; }}
    .book-grid {{ display: grid; grid-template-columns: 215px 1fr; gap: 30px; align-items: center; margin-bottom: 26px; }}
    .uploaded-cover {{ width: 210px; height: 288px; object-fit: cover; border-radius: 8px; border: 1px solid var(--rule); box-shadow: 0 12px 26px rgba(20,24,31,0.12); }}
    .chapter h2 {{ font-size: clamp(26px, 3.6vw, 36px); margin: 6px 0 8px; line-height: 1.12; letter-spacing: -0.4px; }}
    .thesis {{ font-family: 'Newsreader', 'Bitstream Charter', Georgia, serif; font-size: 19px; line-height: 1.5; border-left: 4px solid var(--brass); padding-left: 16px; margin: 16px 0; color: #222730; }}
    .pillars {{ display: grid; grid-template-columns: repeat(3, 1fr); gap: 14px; margin: 22px 0; }}
    .pillar-card {{ background: var(--tint); border-radius: 6px; padding: 18px; border: 1px solid #E5DFD3; }}
    .pillar-idx {{ font-size: 12px; font-weight: 700; color: var(--brass); margin-bottom: 6px; }}
    .pillar-card h3 {{ font-size: 18px; margin: 0 0 6px; line-height: 1.25; }}
    .pillar-card p {{ margin: 0; font-size: 14px; color: #3A414D; }}
    .callout {{ background: var(--ink); color: var(--paper); padding: 18px 22px; border-radius: 6px; margin-top: 20px; font-size: 14.5px; }}
    .callout strong {{ color: #D8B36A; font-size: 11px; letter-spacing: 1.5px; text-transform: uppercase; display: block; margin-bottom: 4px; }}
    .swipe-grid {{ display: grid; grid-template-columns: 1fr 1fr; gap: 16px; margin: 20px 0; }}
    .swipe-box {{ padding: 18px; border-radius: 6px; border: 1px solid var(--rule); }}
    .swipe-before {{ background: #F6EEEA; }}
    .swipe-after {{ background: #ECF4EF; border-color: var(--emerald); }}
    .swipe-tag {{ font-size: 11px; font-weight: 700; letter-spacing: 1.4px; text-transform: uppercase; margin-bottom: 6px; }}
    .copy-btn {{ margin-top: 10px; font-size: 11.5px; font-weight: 600; background: var(--emerald); color: #fff; border: none; border-radius: 4px; padding: 6px 12px; cursor: pointer; }}
    .play-list {{ padding-left: 20px; margin: 16px 0; }}
    .play-list li {{ margin-bottom: 8px; font-size: 14.5px; }}
    .chart-wrap {{ background: #FDFBF7; border: 1px solid var(--rule); border-radius: 6px; padding: 18px; margin: 20px 0; }}
    table.proj {{ width: 100%; border-collapse: collapse; margin: 18px 0; font-size: 14px; }}
    table.proj th, table.proj td {{ text-align: left; padding: 10px 12px; border-bottom: 1px solid var(--rule); }}
    table.proj th {{ font-size: 11px; text-transform: uppercase; letter-spacing: 1px; color: var(--muted); background: var(--tint); }}
    .gallery {{ display: grid; grid-template-columns: repeat(2, 1fr); gap: 16px; margin-top: 14px; }}
    .gallery figure {{ margin: 0; border: 1px solid var(--rule); border-radius: 6px; overflow: hidden; background: var(--card); }}
    .gallery img {{ width: 100%; display: block; }}
    .gallery figcaption {{ padding: 8px 12px; font-size: 12px; color: var(--muted); display: flex; justify-content: space-between; }}
    .gallery a {{ color: var(--emerald); font-weight: 600; text-decoration: none; }}
    .disclaimer {{ font-size: 12px; color: var(--muted); margin-top: 14px; font-style: italic; }}
    .foot {{ border-top: 2px solid var(--ink); padding-top: 16px; margin-top: 32px; display: flex; justify-content: space-between; flex-wrap: wrap; gap: 10px; font-size: 12px; color: var(--muted); }}
    @media (max-width: 760px) {{
      .book-grid, .pillars, .swipe-grid, .toc, .gallery {{ grid-template-columns: 1fr; }}
      section.chapter {{ padding: 22px; }}
    }}
    @media print {{
      body {{ background: #FFFFFF; }}
      .topbar, .no-print {{ display: none !important; }}
      .page {{ max-width: none; padding: 0; }}
      section.chapter {{ border: none; border-bottom: 1px solid var(--rule); border-radius: 0; padding: 18px 0; break-inside: avoid; }}
      @page {{ size: A4; margin: 14mm; }}
    }}
  </style>
</head>
<body>
  <div class="page">
    <nav class="topbar no-print">
      <div><a href="../../../docs/index.html">← Archive Home</a></div>
      <div style="display:flex;gap:8px;flex-wrap:wrap;">
        <a href="hero-card.png" download>Cover PNG</a>
        <a href="report.pdf" class="btn-print" download>Download PDF</a>
      </div>
    </nav>

    <header class="masthead">
      <h1>{esc(config.PUBLICATION_NAME)}</h1>
      <div class="edition-meta mono">Edition #{bundle['edition_number']:03d} · {esc(bundle['date'])}</div>
    </header>
    <div class="substrip">
      <span>{esc(config.PUBLICATION_TAGLINE)}</span>
      <span>Single Language: {esc(bundle['language'])} · Scheduled {esc(config.SCHEDULE_LABEL)}</span>
    </div>

    <div class="toc">
      <a href="#book"><div class="k" style="color:var(--emerald);">01 · Book Pickup</div><div class="v">{esc(book['title'])}</div></a>
      <a href="#marketing"><div class="k" style="color:var(--terracotta);">02 · Marketing Edge</div><div class="v">{esc(mkt['name'])}</div></a>
      <a href="#capital"><div class="k" style="color:var(--brass);">03 · Money From Money</div><div class="v">{esc(cap['name'])}</div></a>
    </div>

    <section class="chapter" id="book">
      <div class="chapter-head">
        <span style="color:var(--emerald);">Chapter 01 · Book Pickup</span>
        <span class="mono">{esc(book['category'])} · Cycle {bundle['cycles']['books']}</span>
      </div>
      <div class="book-grid">
        <div>{cover_html}</div>
        <div>
          <h2>{esc(book['title'])}</h2>
          <div style="font-size:15px;color:var(--muted);margin-bottom:8px;">{esc(book['author'])} · {esc(book['year'])} · {esc(book['reading_time'])} read</div>
          <blockquote class="thesis">{esc(book['thesis'])}</blockquote>
          <p style="font-size:14px;color:var(--muted);margin:0;"><strong>Core Maxim:</strong> “{esc(book['key_idea'])}”</p>
          <p style="font-size:13.5px;color:var(--muted);margin:8px 0 0;"><strong>When to use:</strong> {esc(book['decision_context'])}</p>
        </div>
      </div>
      <div class="pillars">{pillars_html}</div>
      <div class="callout">
        <strong>Today's 15-Minute Execution</strong>
        {esc(book['daily_action'])}
      </div>
    </section>

    <section class="chapter" id="marketing">
      <div class="chapter-head">
        <span style="color:var(--terracotta);">Chapter 02 · Marketing Trick</span>
        <span class="mono">Impact {mkt['impact_score']:.1f}/10 · {esc(mkt['difficulty'])} Effort</span>
      </div>
      <h2>{esc(mkt['name'])}</h2>
      <p style="font-size:13px;color:var(--terracotta);font-weight:700;text-transform:uppercase;letter-spacing:1px;margin:0 0 12px;">{esc(mkt['category'])} · Psychological Trigger: {esc(mkt['trigger'])}</p>
      <p style="font-size:15.5px;">{esc(mkt['mechanism'])}</p>
      <div class="chart-wrap">{flow_svg}</div>
      <p style="font-size:14.5px;background:var(--tint);padding:14px 18px;border-radius:6px;border-left:3px solid var(--terracotta);"><strong>Real-World Breakdown:</strong> {esc(mkt['real_world_example'])}</p>
      <div class="swipe-grid">
        <div class="swipe-box swipe-before">
          <div class="swipe-tag" style="color:var(--terracotta);">Before (Weak Framing)</div>
          <div>“{esc(mkt['swipe_before'])}”</div>
        </div>
        <div class="swipe-box swipe-after">
          <div class="swipe-tag" style="color:var(--emerald);">After (High-Converting Copy)</div>
          <div id="swipe-copy-text">“{esc(mkt['swipe_after'])}”</div>
          <button class="copy-btn no-print" onclick="navigator.clipboard?.writeText(document.getElementById('swipe-copy-text').innerText);this.innerText='Copied!';">Copy Swipe</button>
        </div>
      </div>
      <h3 style="margin-top:20px;margin-bottom:6px;font-size:20px;">3-Step Execution Playbook</h3>
      <ol class="play-list">{steps_html}</ol>
      <div style="font-size:13.5px;color:var(--muted);padding-top:10px;border-top:1px solid var(--rule);">
        <strong>Metric to track:</strong> {esc(mkt['metric_to_track'])} &nbsp;|&nbsp; <strong>Ethics guardrail:</strong> {esc(mkt['ethics_guardrail'])}
      </div>
    </section>

    <section class="chapter" id="capital">
      <div class="chapter-head">
        <span style="color:var(--emerald);">Chapter 03 · How to Earn Money From Money</span>
        <span class="mono">{esc(cap['risk_tier'])} Risk · {rate:.1f}% Illustrative Rate</span>
      </div>
      <h2>{esc(cap['name'])}</h2>
      <p style="font-size:15.5px;">{esc(cap['core_mechanism'])}</p>
      <p style="font-size:14.5px;color:#333A46;"><strong>Why capital compounds here:</strong> {esc(cap['why_money_grows'])}</p>
      <div class="chart-wrap">{comp_svg}</div>
      <div style="display:flex;justify-content:space-between;align-items:center;flex-wrap:wrap;gap:14px;background:var(--tint);padding:14px 18px;border-radius:6px;">
        <div>{risk_svg}</div>
        <div style="font-size:13.5px;"><strong>Liquidity:</strong> {esc(cap['liquidity'])} &nbsp;·&nbsp; <strong>Horizon:</strong> {esc(cap['time_horizon'])}</div>
      </div>
      <table class="proj">
        <thead>
          <tr><th>Starting Capital</th><th>Illustrative Rate</th><th>Value in 5 Years</th><th>Value in 10 Years</th><th>Net 10-Yr Gain</th></tr>
        </thead>
        <tbody>
          <tr><td class="mono">$1,000</td><td class="mono">{rate:.1f}% / yr</td><td class="mono">{charts.fmt_currency(p1k_5)}</td><td class="mono"><strong>{charts.fmt_currency(p1k_10)}</strong></td><td class="mono" style="color:var(--emerald);">+{charts.fmt_currency(p1k_10 - 1000)}</td></tr>
          <tr><td class="mono">$10,000</td><td class="mono">{rate:.1f}% / yr</td><td class="mono">{charts.fmt_currency(p10k_5)}</td><td class="mono"><strong>{charts.fmt_currency(p10k_10)}</strong></td><td class="mono" style="color:var(--emerald);">+{charts.fmt_currency(p10k_10 - 10000)}</td></tr>
        </tbody>
      </table>
      <p style="font-size:14px;color:#333A46;"><strong>Risk Controls:</strong> {esc(cap['risk_controls'])}</p>
      <div class="callout">
        <strong>First Small Step Today</strong>
        {esc(cap['first_step'])}
      </div>
      <p class="disclaimer">Disclaimer: All return rates and dollar projections are simplified educational illustrations of compounding—not guaranteed outcomes or personalized financial advice.</p>
    </section>

    <section class="chapter no-print">
      <div class="chapter-head">
        <span>Shareable Visual Cards</span>
        <span class="mono">High-Resolution PNG Gallery</span>
      </div>
      <div class="gallery">
        <figure><img src="hero-card.png" alt="Daily cover poster" /><figcaption><span>Daily Cover Poster (1200×630)</span><a href="hero-card.png" download>Download</a></figcaption></figure>
        <figure><img src="book-card.png" alt="Book brief visual card" /><figcaption><span>Book Brief Card (1080×1080)</span><a href="book-card.png" download>Download</a></figcaption></figure>
        <figure><img src="marketing-card.png" alt="Marketing trick visual card" /><figcaption><span>Marketing Trick Card (1080×1080)</span><a href="marketing-card.png" download>Download</a></figcaption></figure>
        <figure><img src="capital-card.png" alt="Capital strategy visual card" /><figcaption><span>Capital Strategy Card (1080×1080)</span><a href="capital-card.png" download>Download</a></figcaption></figure>
      </div>
    </section>

    {build_agent_trace_html(bundle)}

    <footer class="foot mono">
      <span>{esc(config.PUBLICATION_NAME)} · Edition #{bundle['edition_number']:03d} · {esc(bundle.get('agent_mode', 'curated-zero-repeat'))}</span>
      <span>Generated {esc(bundle['generated_at_npt'])} · Zero-Repeat Ledger ({bundle['used_counts']['books']}/{bundle['catalog_sizes']['books']} books)</span>
    </footer>
  </div>
</body>
</html>"""


def build_agent_trace_html(bundle: dict[str, Any]) -> str:
    trace = bundle.get("agent_trace") or {}
    mode = trace.get("agent_mode", bundle.get("agent_mode", "curated-zero-repeat"))
    signals = trace.get("live_signals") or []
    sources = trace.get("grounding_sources") or []
    if not signals and not sources and mode == "curated-zero-repeat":
        return ""
    sig_items = "".join(
        f'<li><span class="mono" style="font-size:11px;color:var(--brass);">[{esc(s.get("topic","News"))}]</span> '
        f'<a href="{esc(s.get("url","#"))}" target="_blank" rel="noopener noreferrer" style="color:var(--ink);">{esc(s.get("title",""))}</a></li>'
        for s in signals[:6]
    )
    src_items = "".join(
        f'<li><a href="{esc(s.get("url","#"))}" target="_blank" rel="noopener noreferrer" style="color:var(--emerald);">{esc(s.get("title",""))}</a></li>'
        for s in sources[:6]
    )
    blocks = []
    if sig_items:
        blocks.append(f'<h3 style="font-size:17px;margin:10px 0 6px;">Live Signals Collected</h3><ul style="padding-left:18px;font-size:13.5px;margin:0;">{sig_items}</ul>')
    if src_items:
        blocks.append(f'<h3 style="font-size:17px;margin:14px 0 6px;">Research Grounding Sources</h3><ul style="padding-left:18px;font-size:13.5px;margin:0;">{src_items}</ul>')
    return f"""<section class="chapter no-print" style="padding:22px 28px;">
      <div class="chapter-head" style="margin-bottom:10px;">
        <span>Autonomous Agent Run Trace</span>
        <span class="mono">{esc(mode)}</span>
      </div>
      {''.join(blocks) if blocks else '<p style="font-size:13.5px;color:var(--muted);margin:0;">Verified unique edition recorded in state/history.json.</p>'}
    </section>"""


def render_daily_edition(bundle: dict[str, Any], uploaded_image: Path | None = None) -> Path:
    """Write data.json, agent_trace.json, index.html, report.pdf, and 4 editorial PNG visual cards."""
    out_dir = config.DAILY_REPORTS_DIR / bundle["date"]
    out_dir.mkdir(parents=True, exist_ok=True)

    copied_img = copy_book_image_if_present(uploaded_image, out_dir)
    img_uri = image_to_data_uri(copied_img) if copied_img else None
    copied_img_name = copied_img.name if copied_img else None

    # Save structured edition data & autonomous agent run trace.
    import json

    (out_dir / "data.json").write_text(
        json.dumps(bundle, indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
    )
    if bundle.get("agent_trace"):
        (out_dir / "agent_trace.json").write_text(
            json.dumps(bundle["agent_trace"], indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
        )

    # Render standalone HTML report.
    html_file = out_dir / "index.html"
    html_file.write_text(build_daily_report_html(bundle, copied_book_image=copied_img_name), encoding="utf-8")

    # Render 4 high-grade PNG infographic cards.
    render_html_to_png(build_hero_card_html(bundle), out_dir / "hero-card.png", 1200, 630)
    render_html_to_png(build_book_card_html(bundle, book_image_uri=img_uri), out_dir / "book-card.png", 1080, 1080)
    render_html_to_png(build_marketing_card_html(bundle), out_dir / "marketing-card.png", 1080, 1080)
    render_html_to_png(build_capital_card_html(bundle), out_dir / "capital-card.png", 1080, 1080)

    # Render printable A4 PDF.
    render_html_to_pdf(html_file, out_dir / "report.pdf")
    return out_dir
