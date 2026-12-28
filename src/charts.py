"""Pure-SVG editorial charts, book cover art, flow diagrams, and compounding curves."""

from __future__ import annotations

import html
import math
from typing import Any


def esc(value: Any) -> str:
    return html.escape(str(value or ""))


def compounding_projection(principal: float, annual_rate_pct: float, years: int = 10) -> list[float]:
    r = annual_rate_pct / 100.0
    return [round(principal * ((1.0 + r) ** y), 2) for y in range(years + 1)]


def fmt_currency(amount: float) -> str:
    return f"${amount:,.0f}"


def book_cover_svg(book: dict[str, Any], width: int = 230, height: int = 315) -> str:
    """Render a minimalist architectural book cover illustration in pure SVG."""
    accent = esc(book.get("accent", "#1B5E43"))
    title = str(book.get("title", "Book Title"))
    author = esc(book.get("author", "Author"))
    year = esc(book.get("year", ""))
    category = esc(book.get("category", "")).upper()

    # Wrap title cleanly into up to 4 lines.
    words = title.split()
    lines: list[str] = []
    current = ""
    max_chars = 15
    for w in words:
        trial = f"{current} {w}".strip()
        if len(trial) <= max_chars or not current:
            current = trial
        else:
            lines.append(current)
            current = w
        if len(lines) == 3 and len(current) > max_chars:
            break
    if current and len(lines) < 4:
        lines.append(current[:18])

    title_tspans = "".join(
        f'<tspan x="26" dy="{0 if i == 0 else 25}">{esc(line)}</tspan>'
        for i, line in enumerate(lines)
    )

    return f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {width} {height}" width="{width}" height="{height}" role="img" aria-label="Book cover illustration for {esc(title)}">
  <defs>
    <linearGradient id="bkGrad" x1="0" y1="0" x2="1" y2="1">
      <stop offset="0%" stop-color="{accent}"/>
      <stop offset="100%" stop-color="#14181F"/>
    </linearGradient>
    <linearGradient id="spine" x1="0" y1="0" x2="1" y2="0">
      <stop offset="0%" stop-color="rgba(0,0,0,0.42)"/>
      <stop offset="100%" stop-color="rgba(255,255,255,0.08)"/>
    </linearGradient>
  </defs>
  <rect x="0" y="0" width="{width}" height="{height}" rx="8" fill="url(#bkGrad)"/>
  <rect x="0" y="0" width="14" height="{height}" rx="4" fill="url(#spine)"/>
  <circle cx="195" cy="70" r="68" fill="none" stroke="rgba(250,247,242,0.14)" stroke-width="1.5"/>
  <circle cx="195" cy="70" r="44" fill="none" stroke="rgba(250,247,242,0.22)" stroke-width="1"/>
  <rect x="26" y="34" width="38" height="3" fill="#D8B36A"/>
  <text x="26" y="54" fill="rgba(250,247,242,0.82)" font-family="Liberation Sans, Arial, sans-serif" font-size="7.6" letter-spacing="1.2" font-weight="700">{category[:28]}</text>
  <text x="26" y="122" fill="#FAF7F2" font-family="Bitstream Charter, Georgia, serif" font-size="21" font-weight="700">{title_tspans}</text>
  <line x1="26" y1="258" x2="204" y2="258" stroke="rgba(216,179,106,0.55)" stroke-width="1"/>
  <text x="26" y="279" fill="#FAF7F2" font-family="Liberation Sans, Arial, sans-serif" font-size="11" font-weight="600">{author[:26]}</text>
  <text x="26" y="296" fill="rgba(250,247,242,0.62)" font-family="Liberation Mono, monospace" font-size="9">{year} EDITION</text>
</svg>"""


def compounding_chart_svg(
    rate_pct: float,
    principal: float = 1000.0,
    years: int = 10,
    accent: str = "#1B5E43",
    width: int = 580,
    height: int = 230,
) -> str:
    """Compare strategy compounding growth curve vs. 1% idle checking baseline."""
    strategy_pts = compounding_projection(principal, rate_pct, years)
    idle_pts = compounding_projection(principal, 1.0, years)
    max_val = max(strategy_pts[-1], idle_pts[-1]) * 1.12

    pad_l, pad_r, pad_t, pad_b = 58, 72, 24, 34
    plot_w = width - pad_l - pad_r
    plot_h = height - pad_t - pad_b

    def x_pos(year_idx: int) -> float:
        return pad_l + (year_idx / years) * plot_w

    def y_pos(val: float) -> float:
        return pad_t + plot_h - (val / max_val) * plot_h

    strat_line = " ".join(f"{x_pos(i):.1f},{y_pos(v):.1f}" for i, v in enumerate(strategy_pts))
    strat_area = (
        f"M {x_pos(0):.1f},{pad_t + plot_h:.1f} "
        + " ".join(f"L {x_pos(i):.1f},{y_pos(v):.1f}" for i, v in enumerate(strategy_pts))
        + f" L {x_pos(years):.1f},{pad_t + plot_h:.1f} Z"
    )
    idle_line = " ".join(f"{x_pos(i):.1f},{y_pos(v):.1f}" for i, v in enumerate(idle_pts))

    # Y-axis ticks (0, 50%, 100%)
    y_ticks = ""
    for frac in (0.0, 0.5, 1.0):
        tv = max_val * frac
        yy = y_pos(tv)
        y_ticks += (
            f'<line x1="{pad_l}" y1="{yy:.1f}" x2="{pad_l + plot_w}" y2="{yy:.1f}" '
            f'stroke="#E2DDD3" stroke-dasharray="3,4" stroke-width="1"/>'
            f'<text x="{pad_l - 8}" y="{yy + 4:.1f}" text-anchor="end" fill="#5A606B" '
            f'font-family="Liberation Mono, monospace" font-size="10">{fmt_currency(tv)}</text>'
        )

    # X-axis labels
    x_ticks = ""
    for yr in (0, 2, 4, 6, 8, 10):
        xx = x_pos(yr)
        x_ticks += (
            f'<text x="{xx:.1f}" y="{height - 10}" text-anchor="middle" fill="#5A606B" '
            f'font-family="Liberation Mono, monospace" font-size="10">Y{yr}</text>'
        )

    end_strat = strategy_pts[-1]
    end_idle = idle_pts[-1]

    return f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {width} {height}" width="100%" height="{height}" role="img" aria-label="10-year illustrative compounding curve at {rate_pct:.1f}% vs 1% idle cash">
  <defs>
    <linearGradient id="capFill" x1="0" y1="0" x2="0" y2="1">
      <stop offset="0%" stop-color="{esc(accent)}" stop-opacity="0.24"/>
      <stop offset="100%" stop-color="{esc(accent)}" stop-opacity="0.02"/>
    </linearGradient>
  </defs>
  {y_ticks}
  {x_ticks}
  <path d="{strat_area}" fill="url(#capFill)"/>
  <polyline points="{idle_line}" fill="none" stroke="#9AA0A6" stroke-width="2" stroke-dasharray="5,4"/>
  <polyline points="{strat_line}" fill="none" stroke="{esc(accent)}" stroke-width="3" stroke-linecap="round" stroke-linejoin="round"/>
  <circle cx="{x_pos(years):.1f}" cy="{y_pos(end_strat):.1f}" r="5" fill="{esc(accent)}"/>
  <circle cx="{x_pos(years):.1f}" cy="{y_pos(end_idle):.1f}" r="3.5" fill="#7D8590"/>
  <text x="{x_pos(years) + 8:.1f}" y="{y_pos(end_strat) + 4:.1f}" fill="{esc(accent)}" font-family="Liberation Mono, monospace" font-size="11" font-weight="700">{fmt_currency(end_strat)}</text>
  <text x="{x_pos(years) + 8:.1f}" y="{y_pos(end_idle) + 4:.1f}" fill="#5A606B" font-family="Liberation Mono, monospace" font-size="10">{fmt_currency(end_idle)}</text>
  <text x="{pad_l}" y="14" fill="#14181F" font-family="Liberation Sans, Arial, sans-serif" font-size="10.5" font-weight="700">ILLUSTRATIVE ${principal:,.0f} → {rate_pct:.1f}%/YR VS. 1% IDLE CASH (10 YRS)</text>
</svg>"""


def risk_meter_svg(score: int, risk_tier: str, width: int = 260, height: int = 44) -> str:
    """Segmented 10-point risk bar for capital strategies."""
    score = max(1, min(10, int(score)))
    blocks = []
    for i in range(1, 11):
        x = (i - 1) * 25
        if i <= score:
            color = "#1B5E43" if i <= 3 else ("#B07D2B" if i <= 6 else "#A63D2F")
        else:
            color = "#E5DFD5"
        blocks.append(f'<rect x="{x}" y="18" width="21" height="14" rx="2.5" fill="{color}"/>')
    return f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {width} {height}" width="{width}" height="{height}" role="img" aria-label="Risk score {score} out of 10 ({esc(risk_tier)})">
  <text x="0" y="12" fill="#5A606B" font-family="Liberation Sans, Arial, sans-serif" font-size="9.5" font-weight="700" letter-spacing="0.8">RISK PROFILE · {esc(risk_tier).upper()} ({score}/10)</text>
  {''.join(blocks)}
</svg>"""


def marketing_flow_svg(trick: dict[str, Any], width: int = 860, height: int = 92) -> str:
    """Horizontal 4-node behavioral marketing flow diagram spanning full width."""
    accent = esc(trick.get("accent", "#A63D2F"))
    steps = [
        ("TRIGGER", str(trick.get("trigger", "Cue"))),
        ("MECHANISM", str(trick.get("category", "Reframe"))),
        ("EXECUTION", f"Difficulty: {trick.get('difficulty', 'Low')}"),
        ("KPI TARGET", str(trick.get("metric_to_track", "Conversion")).split("&")[0].strip()),
    ]
    gap = 28
    box_w = (width - gap * 3) / 4
    nodes = []
    for idx, (label, raw_val) in enumerate(steps):
        val = raw_val if len(raw_val) <= 24 else raw_val[:22].rsplit(" ", 1)[0] + "…"
        x = idx * (box_w + gap)
        fill = accent if idx == 0 else "#F4EFE6"
        txt = "#FAF7F2" if idx == 0 else "#14181F"
        sub = "rgba(250,247,242,0.82)" if idx == 0 else "#5A606B"
        stroke = accent if idx == 0 else "#D5CEC2"
        nodes.append(
            f'<rect x="{x:.1f}" y="12" width="{box_w:.1f}" height="68" rx="7" fill="{fill}" stroke="{stroke}" stroke-width="1.2"/>'
            f'<text x="{x + 16:.1f}" y="35" fill="{sub}" font-family="Liberation Sans, Arial, sans-serif" font-size="9.5" font-weight="700" letter-spacing="1.2">{esc(label)}</text>'
            f'<text x="{x + 16:.1f}" y="59" fill="{txt}" font-family="Liberation Sans, Arial, sans-serif" font-size="13" font-weight="700">{esc(val)}</text>'
        )
        if idx < 3:
            ax = x + box_w + 7
            nodes.append(
                f'<path d="M {ax:.1f} 46 L {ax + 14:.1f} 46 M {ax + 9:.1f} 41 L {ax + 14:.1f} 46 L {ax + 9:.1f} 51" '
                f'fill="none" stroke="{accent}" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"/>'
            )
    return f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {width} {height}" width="100%" height="{height}" role="img" aria-label="Marketing behavioral flow diagram">
  {''.join(nodes)}
</svg>"""


def weekly_diversity_bars_svg(daily_bundles: list[dict[str, Any]], width: int = 620, height: int = 210) -> str:
    """Bar chart comparing daily marketing impact score and illustrative capital return rate."""
    if not daily_bundles:
        return ""
    pad_l, pad_r, pad_t, pad_b = 42, 24, 28, 38
    plot_w = width - pad_l - pad_r
    plot_h = height - pad_t - pad_b
    n = len(daily_bundles)
    slot = plot_w / max(n, 1)
    bar_w = min(22, slot * 0.34)

    max_rate = max(float(b["capital"].get("annual_rate_pct", 10.0)) for b in daily_bundles)
    max_y = max(25.0, math.ceil(max_rate / 5.0) * 5.0)

    grid = ""
    for pct in (0.0, 0.5, 1.0):
        val = max_y * pct
        y = pad_t + plot_h - pct * plot_h
        grid += (
            f'<line x1="{pad_l}" y1="{y:.1f}" x2="{pad_l + plot_w}" y2="{y:.1f}" stroke="#E2DDD3" stroke-dasharray="3,4"/>'
            f'<text x="{pad_l - 8}" y="{y + 4:.1f}" text-anchor="end" fill="#5A606B" font-family="Liberation Mono, monospace" font-size="9.5">{val:.0f}</text>'
        )

    bars = ""
    for i, b in enumerate(daily_bundles):
        cx = pad_l + i * slot + slot / 2
        imp = float(b["marketing"].get("impact_score", 8.0)) * 2.0  # Scale 0-10 -> 0-20 for clean side-by-side display
        cap = float(b["capital"].get("annual_rate_pct", 8.0))

        h_imp = (imp / max_y) * plot_h
        h_cap = (cap / max_y) * plot_h
        y_imp = pad_t + plot_h - h_imp
        y_cap = pad_t + plot_h - h_cap
        short_date = b["date"][5:]

        bars += (
            f'<rect x="{cx - bar_w - 2:.1f}" y="{y_imp:.1f}" width="{bar_w:.1f}" height="{h_imp:.1f}" rx="2" fill="#A63D2F"/>'
            f'<rect x="{cx + 2:.1f}" y="{y_cap:.1f}" width="{bar_w:.1f}" height="{h_cap:.1f}" rx="2" fill="#1B5E43"/>'
            f'<text x="{cx:.1f}" y="{height - 16}" text-anchor="middle" fill="#14181F" font-family="Liberation Mono, monospace" font-size="9.5" font-weight="600">{esc(short_date)}</text>'
            f'<text x="{cx - bar_w/2 - 2:.1f}" y="{y_imp - 4:.1f}" text-anchor="middle" fill="#A63D2F" font-family="Liberation Mono, monospace" font-size="8.5">{imp/2:.1f}</text>'
            f'<text x="{cx + bar_w/2 + 2:.1f}" y="{y_cap - 4:.1f}" text-anchor="middle" fill="#1B5E43" font-family="Liberation Mono, monospace" font-size="8.5">{cap:.0f}%</text>'
        )

    return f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {width} {height}" width="100%" height="{height}" role="img" aria-label="Weekly marketing impact and capital return rate comparison">
  <rect x="{pad_l}" y="6" width="10" height="10" rx="2" fill="#A63D2F"/>
  <text x="{pad_l + 15}" y="15" fill="#14181F" font-family="Liberation Sans, Arial, sans-serif" font-size="9.5" font-weight="700">Marketing Impact (0–10)</text>
  <rect x="{pad_l + 165}" y="6" width="10" height="10" rx="2" fill="#1B5E43"/>
  <text x="{pad_l + 180}" y="15" fill="#14181F" font-family="Liberation Sans, Arial, sans-serif" font-size="9.5" font-weight="700">Illustrative Annual Capital Rate (%)</text>
  {grid}
  {bars}
</svg>"""
