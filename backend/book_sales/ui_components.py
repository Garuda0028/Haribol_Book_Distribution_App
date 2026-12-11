"""Reusable presentation components that return HTML strings.

These helpers format values supplied by the caller; they never compute or
change application metrics. All dynamic text is HTML-escaped.
"""

from html import escape
import math

from .ui_theme import ACCENTS, CATEGORY_COLORS, READINESS_STYLES

_ICON_PATHS = {
    "book": (
        '<path d="M2 4h6a4 4 0 0 1 4 4v12a3 3 0 0 0-3-3H2z"/>'
        '<path d="M22 4h-6a4 4 0 0 0-4 4v12a3 3 0 0 1 3-3h7z"/>'
    ),
    "star": '<path d="M12 2.5l2.94 5.96 6.58.96-4.76 4.64 1.12 6.55L12 17.52 6.12 20.6l1.12-6.55L2.48 9.42l6.58-.96z"/>',
    "rupee": (
        '<path d="M6 3h12"/><path d="M6 8h12"/><path d="M6 13l8.5 8"/>'
        '<path d="M6 13h3"/><path d="M9 13c6.667 0 6.667-10 0-10"/>'
    ),
    "heart": '<path d="M20.84 4.61a5.5 5.5 0 0 0-7.78 0L12 5.67l-1.06-1.06a5.5 5.5 0 0 0-7.78 7.78L12 21.23l9-8.84a5.5 5.5 0 0 0-.16-7.78z"/>',
    "users": (
        '<path d="M17 21v-2a4 4 0 0 0-4-4H5a4 4 0 0 0-4 4v2"/><circle cx="9" cy="7" r="4"/>'
        '<path d="M23 21v-2a4 4 0 0 0-3-3.87"/><path d="M16 3.13a4 4 0 0 1 0 7.75"/>'
    ),
    "bars": '<path d="M18 20V10"/><path d="M12 20V4"/><path d="M6 20v-6"/>',
    "calendar": (
        '<rect x="3" y="4" width="18" height="18" rx="2"/><path d="M16 2v4"/>'
        '<path d="M8 2v4"/><path d="M3 10h18"/>'
    ),
    "trend": '<path d="M23 6l-9.5 9.5-5-5L1 18"/><path d="M17 6h6v6"/>',
    "award": '<circle cx="12" cy="8" r="6"/><path d="M8.21 13.89L7 23l5-3 5 3-1.21-9.12"/>',
}


def icon(name, size=20):
    return (
        f'<svg width="{size}" height="{size}" viewBox="0 0 24 24" fill="none" '
        'stroke="currentColor" stroke-width="1.9" stroke-linecap="round" '
        f'stroke-linejoin="round" aria-hidden="true">{_ICON_PATHS[name]}</svg>'
    )


def _tint(hex_color, amount=0.15):
    """Blend a #RRGGBB colour towards white for icon-chip backgrounds."""
    value = hex_color.lstrip("#")
    channels = [int(value[index:index + 2], 16) for index in (0, 2, 4)]
    blended = [round(channel + (255 - channel) * (1 - amount)) for channel in channels]
    return "#{:02X}{:02X}{:02X}".format(*blended)


def delta_tone(text):
    """Classify a comparison string such as '+14 vs prior day' as up/down/flat."""
    figure = str(text).split(" vs", 1)[0]
    sign = next((char for char in figure if char in "+-"), "")
    digits = [char for char in figure if char.isdigit()]
    if not sign or not any(char != "0" for char in digits):
        return "flat"
    return "up" if sign == "+" else "down"


def hero_quote_html(app_name, tagline, quote, attribution):
    return (
        '<div class="hbd-hero-brand">'
        f'<span class="hbd-hero-brand__name">{escape(app_name)}</span>'
        f'<span class="hbd-hero-brand__tag">{escape(tagline)}</span></div>'
        '<div class="hbd-quote">'
        f'<div class="hbd-quote__text">{escape(quote.strip())}</div>'
        f'<div class="hbd-quote__attr">{escape(attribution)}</div></div>'
    )


def mantra_html(lines_html):
    """`lines_html` is a trusted constant that already contains <br> separators."""
    return f'<div class="hbd-mantra">{lines_html}</div>'


def page_header_html(eyebrow, title, date_text, note=""):
    note_html = f"<span>{escape(note)}</span>" if note else ""
    return (
        f'<div class="hbd-eyebrow">{escape(eyebrow)}</div>'
        f'<h2 class="hbd-title">{escape(title)}</h2>'
        f'<div class="hbd-datechip">{icon("calendar", 15)}{escape(date_text)}{note_html}</div>'
    )


def kpi_card_html(label, value, icon_name, accent, delta=None, hint=None, stat=False):
    color = ACCENTS[accent]
    if delta:
        tone = delta_tone(delta)
        arrow = {"up": "▲", "down": "▼", "flat": "●"}[tone]
        figure, separator, comparison = str(delta).partition(" vs ")
        footer = f'<span class="hbd-delta hbd-delta--{tone}">{arrow} {escape(figure)}</span>'
        if separator:
            footer += f'<span class="hbd-vs">vs {escape(comparison)}</span>'
    elif hint:
        footer = escape(hint)
    else:
        footer = ""
    classes = "hbd-kpi hbd-kpi--stat" if stat else "hbd-kpi"
    return (
        f'<div class="{classes}" style="--accent:{color};--tint:{_tint(color)}">'
        f'<div class="hbd-kpi__top"><span class="hbd-kpi__icon">{icon(icon_name)}</span>'
        f'<span class="hbd-kpi__label">{escape(label)}</span></div>'
        f'<div class="hbd-kpi__value">{escape(value)}</div>'
        f'<div class="hbd-kpi__foot">{footer}</div></div>'
    )


def kpi_grid_html(cards, columns=None):
    modifier = f" hbd-kpi-grid--{columns}" if columns else ""
    return f'<div class="hbd-kpi-wrap"><div class="hbd-kpi-grid{modifier}">{"".join(cards)}</div></div>'


def _finite(value):
    try:
        number = float(value)
    except (TypeError, ValueError):
        return None
    return number if math.isfinite(number) else None


def _trim(value, places=2):
    return f"{float(value):,.{places}f}".rstrip("0").rstrip(".")


def leaderboard_html(rows):
    """Ranked devotee rows. `rows` are dicts keyed like the leaderboard frame."""
    head = (
        '<div class="hbd-lb__head"><span>Devotee</span><span class="hbd-num">Copies</span>'
        '<span class="hbd-num">Points</span><span class="hbd-num">Laxmi (₹)</span>'
        '<span class="hbd-num">Shastra Daan (₹)</span><span>Target progress</span></div>'
    )
    body = []
    for rank, row in enumerate(rows, start=1):
        progress = _finite(row.get("target_progress_pct"))
        target = _finite(row.get("target_points"))
        if progress is None:
            progress_html = '<span class="hbd-lb__sub">No target set</span>'
        else:
            tone = " hbd-bar--done" if progress >= 100 else ""
            progress_html = (
                f'<div class="hbd-lb__pct">{progress:,.1f}%'
                + (f'<small> of {_trim(target)} pts</small>' if target else "")
                + f'</div><div class="hbd-bar hbd-bar--sm{tone}"><i style="width:{min(progress, 100):.1f}%"></i></div>'
            )
        latest = escape(str(row.get("latest_sale_date") or "—"))
        body.append(
            '<div class="hbd-lb__row">'
            f'<div class="hbd-lb__who"><span class="hbd-rank hbd-rank--{min(rank, 4)}">{rank}</span>'
            f'<div><div class="hbd-lb__name">{escape(str(row["seller"]))}</div>'
            f'<div class="hbd-lb__sub">Latest distribution {latest}</div></div></div>'
            f'<div class="hbd-num"><small>Copies</small>{int(row["books_sold"]):,}</div>'
            f'<div class="hbd-num"><small>Points</small>{_trim(row["points"])}</div>'
            f'<div class="hbd-num"><small>Laxmi (₹)</small>{float(row["revenue"]):,.2f}</div>'
            f'<div class="hbd-num"><small>Shastra Daan (₹)</small>{float(row["shastra_daan"]):,.2f}</div>'
            f'<div class="hbd-lb__target">{progress_html}</div></div>'
        )
    return f'<div class="hbd-lb">{head}{"".join(body)}</div>'


def report_table_html(report):
    """Category table: today vs overall with each category's share of overall copies."""
    overall_by_category = {row["category"]: row for row in report["overall"]}
    overall_total = max(int(report["overall_total_copies"]), 0)
    rows = []
    for row in report["daily"]:
        overall = overall_by_category.get(row["category"], {"copies": 0, "points": 0})
        share = overall["copies"] / overall_total * 100 if overall_total else 0
        color = CATEGORY_COLORS.get(row["category"], CATEGORY_COLORS["Other"])
        rows.append(
            "<tr>"
            f'<td><i class="hbd-dot" style="background:{color}"></i>{escape(str(row["category"]))}</td>'
            f'<td class="hbd-num">{int(row["copies"]):,}</td>'
            f'<td class="hbd-num">{_trim(row["points"])}</td>'
            f'<td class="hbd-num hbd-rt__sep">{int(overall["copies"]):,}</td>'
            f'<td class="hbd-num">{_trim(overall["points"])}</td>'
            f'<td class="hbd-rt__share"><div class="hbd-rt__sharebox"><div class="hbd-low__bar"><i style="width:{share:.1f}%;background:{color}"></i></div>'
            f"<span>{share:.0f}%</span></div></td></tr>"
        )
    return (
        '<div class="hbd-rt-wrap"><table class="hbd-rt"><thead><tr><th>Category</th>'
        '<th class="hbd-num">Today books</th><th class="hbd-num">Today points</th>'
        '<th class="hbd-num hbd-rt__sep">Overall books</th><th class="hbd-num">Overall points</th>'
        '<th>Share of overall</th></tr></thead><tbody>'
        + "".join(rows)
        + '</tbody><tfoot><tr><td>Total</td>'
        f'<td class="hbd-num">{int(report["daily_total_copies"]):,}</td>'
        f'<td class="hbd-num">{_trim(report["daily_total_points"])}</td>'
        f'<td class="hbd-num hbd-rt__sep">{int(report["overall_total_copies"]):,}</td>'
        f'<td class="hbd-num">{_trim(report["overall_total_points"])}</td><td></td></tr></tfoot></table></div>'
    )


def readiness_summary_html(counts, lowest, limit=4):
    """Status tiles plus the lowest-availability titles.

    `counts` maps status -> number of titles; `lowest` is a sequence of dicts
    with book, language, available (display text), stock (number), status.
    """
    tiles = []
    for status, (background, text, accent) in READINESS_STYLES.items():
        tiles.append(
            f'<div class="hbd-status" style="background:{background};color:{text}">'
            f'<span class="hbd-status__label"><i class="hbd-dot" style="background:{accent}"></i>'
            f'{escape(status)}</span>'
            f'<span class="hbd-status__count">{int(counts.get(status, 0))}</span></div>'
        )
    shown = list(lowest)[:limit]
    if shown:
        peak = max(max(item["stock"] for item in shown), 1)
        rows = []
        for item in shown:
            accent = READINESS_STYLES.get(item["status"], ("", "", "#2C805A"))[2]
            width = max(4, min(100, item["stock"] / peak * 100))
            language = (
                f' <small>· {escape(str(item["language"]))}</small>' if item["language"] else ""
            )
            rows.append(
                '<div class="hbd-low">'
                f'<div class="hbd-low__name" title="{escape(str(item["book"]))}">'
                f'{escape(str(item["book"]))}{language}</div>'
                f'<div class="hbd-low__qty">{escape(str(item["available"]))}</div>'
                f'<div class="hbd-low__bar"><i style="width:{width:.0f}%;background:{accent}"></i></div>'
                "</div>"
            )
        lowest_html = (
            '<div class="hbd-lowlist"><div class="hbd-lowlist__title">Lowest availability</div>'
            + "".join(rows)
            + "</div>"
        )
    else:
        lowest_html = '<div class="hbd-empty">No titles currently need seva attention.</div>'
    return f'<div class="hbd-status-grid">{"".join(tiles)}</div>', lowest_html


def target_card_html(percent, achieved_text, target_text, period_text=None):
    percent = max(0.0, min(100.0, float(percent)))
    period = (
        f'<div class="hbd-period">{icon("calendar", 14)}{escape(period_text)}</div>'
        if period_text
        else ""
    )
    return (
        '<div class="hbd-target">'
        f'<div class="hbd-donut" style="--p:{percent:.1f}" role="img" '
        f'aria-label="Achievement {percent:.1f} percent">'
        f'<div class="hbd-donut__label"><div class="hbd-donut__pct">{percent:.1f}%</div>'
        '<div class="hbd-donut__cap">Achieved</div></div></div>'
        '<div class="hbd-target__body">'
        f"{period}"
        '<div class="hbd-stats">'
        f'<div><div class="hbd-stat__label">Points achieved</div>'
        f'<div class="hbd-stat__value">{escape(achieved_text)}</div></div>'
        f'<div><div class="hbd-stat__label">Total target</div>'
        f'<div class="hbd-stat__value">{escape(target_text)}</div></div>'
        f'<div><div class="hbd-stat__label">Achievement</div>'
        f'<div class="hbd-stat__value">{percent:.1f}%</div></div>'
        "</div>"
        '<div class="hbd-bar" role="presentation">'
        f'<i style="width:{percent:.1f}%"></i></div>'
        '<div class="hbd-bar__scale"><span>0</span>'
        f"<span>{escape(target_text)} points</span></div>"
        "</div></div>"
    )


def legend_html(label, color):
    return f'<div class="hbd-legend"><i class="hbd-dot" style="background:{color}"></i>{escape(label)}</div>'


def section_html(title, note=""):
    note_html = f'<span class="hbd-section__note">{escape(note)}</span>' if note else ""
    return (
        f'<div class="hbd-section"><span class="hbd-section__title">{escape(title)}</span>'
        f"{note_html}</div>"
    )
