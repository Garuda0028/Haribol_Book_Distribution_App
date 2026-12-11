from datetime import date
from io import BytesIO
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

from .ui_theme import CATEGORY_COLORS


_WIDTH = 1080
_MARGIN = 40
_BANNER_HEIGHT = 170
_ROW_HEIGHT = 58
_FOOTER_HEIGHT = 88
_INK = "#24332C"
_MUTED = "#65776D"
_LINE = "#E3E9E4"
_WHITE = "#FFFFFF"
_FOREST = "#164B38"
_GOLD = "#D6AD58"
_GOLD_LIGHT = "#F6E7BE"
_PAGE = "#F7F8F5"
_TRACK = "#E9EEEA"
_GREEN = "#2C805A"
_RUPEE_SYMBOL = Path(__file__).resolve().parents[2] / "assets" / "Indian_Rupee_symbol.png"


def _font(size, bold=False):
    root = Path("C:/Windows/Fonts")
    candidates = (
        root / ("segoeuib.ttf" if bold else "segoeui.ttf"),
        root / ("arialbd.ttf" if bold else "arial.ttf"),
        Path("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf")
        if bold
        else Path("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"),
        Path("/usr/share/fonts/truetype/liberation2/LiberationSans-Bold.ttf")
        if bold
        else Path("/usr/share/fonts/truetype/liberation2/LiberationSans-Regular.ttf"),
        Path("/System/Library/Fonts/Supplemental/Arial Bold.ttf")
        if bold
        else Path("/System/Library/Fonts/Supplemental/Arial.ttf"),
    )
    for candidate in candidates:
        if candidate.is_file():
            return ImageFont.truetype(str(candidate), size=size)
    return ImageFont.load_default(size=size)


def _format_number(value):
    return f"{float(value):,.2f}".rstrip("0").rstrip(".")


def _draw_text(draw, position, text, font, fill=_INK, anchor=None):
    draw.text(position, str(text), font=font, fill=fill, anchor=anchor)


def _fit_font(draw, text, width, size, bold=False):
    while size > 12:
        font = _font(size, bold=bold)
        if draw.textbbox((0, 0), str(text), font=font)[2] <= width:
            return font
        size -= 1
    return _font(size, bold=bold)


def _draw_currency_cell(image, draw, bounds, amount, fill, font, symbol):
    left, top, right, bottom = bounds
    text = f"{float(amount):,.2f}"
    font = _fit_font(draw, text, right - left - 40, font.size, bold=True)
    text_bounds = draw.textbbox((0, 0), text, font=font)
    text_width = text_bounds[2] - text_bounds[0]
    text_height = text_bounds[3] - text_bounds[1]
    symbol_width = max(1, round(symbol.width * text_height / symbol.height))
    icon = symbol.resize((symbol_width, text_height), Image.Resampling.LANCZOS)
    x = round(left + (right - left - symbol_width - 4 - text_width) / 2)
    y = round(top + (bottom - top - text_height) / 2)
    draw.rounded_rectangle(bounds, radius=12, fill=fill)
    image.paste(icon, (x, y), icon)
    _draw_text(draw, (x + symbol_width + 4, y - text_bounds[1]), text, font)


def render_distribution_report_jpeg(report):
    rows = report["daily"]
    table_top = 420
    table_bottom = table_top + 122 + (len(rows) + 1) * _ROW_HEIGHT
    progress_top = table_bottom + 28
    currency_top = progress_top + 284
    height = currency_top + 170 + _FOOTER_HEIGHT
    image = Image.new("RGB", (_WIDTH, height), _PAGE)
    draw = ImageDraw.Draw(image)
    with Image.open(_RUPEE_SYMBOL) as source:
        rupee_symbol = source.convert("RGBA")

    try:
        report_day = date.fromisoformat(str(report["date"]))
        banner_date = f"{report_day:%A, %d %B %Y}"
    except ValueError:
        banner_date = str(report["date"])
    period = (
        f"Report period: {report['period_start_date'] or 'all time'}"
        f" through {report['period_end_date'] or report['date']}"
    )

    draw.rectangle((0, 0, _WIDTH, _BANNER_HEIGHT), fill=_FOREST)
    draw.rectangle((0, _BANNER_HEIGHT - 6, _WIDTH, _BANNER_HEIGHT), fill=_GOLD)
    _draw_text(draw, (_MARGIN, 22), "HARIBOL BOOK DISTRIBUTION", _font(23, True), _GOLD_LIGHT)
    _draw_text(draw, (_MARGIN, 54), "Daily Seva Report", _font(43, True), _WHITE)
    _draw_text(draw, (_MARGIN, 116), banner_date, _font(23), _GOLD_LIGHT)
    _draw_text(draw, (_WIDTH - _MARGIN, 122), "YOUR IMPACT AT A GLANCE", _font(19, True), _GOLD_LIGHT, "ra")

    _draw_text(draw, (_MARGIN, 192), period, _fit_font(draw, period, _WIDTH - 2 * _MARGIN, 22), _MUTED)
    cards = (
        ("BOOKS TODAY", f"{report['daily_total_copies']:,}", _GREEN),
        ("POINTS TODAY", f"{report['daily_total_points']:,.2f}", _GOLD),
        ("OVERALL BOOKS", f"{report['overall_total_copies']:,}", "#2A8F8A"),
        ("OVERALL POINTS", f"{report['overall_total_points']:,.2f}", "#8070B5"),
    )
    card_top, card_bottom, gap = 238, 370, 16
    card_width = (_WIDTH - 2 * _MARGIN - 3 * gap) // 4
    for index, (label, value, color) in enumerate(cards):
        left = _MARGIN + index * (card_width + gap)
        right = left + card_width
        draw.rounded_rectangle((left, card_top, right, card_bottom), radius=16, fill=_WHITE, outline=_LINE, width=2)
        draw.rounded_rectangle((left + 16, card_top + 18, left + 22, card_bottom - 18), radius=3, fill=color)
        _draw_text(draw, (left + 34, card_top + 20), label, _font(17, True), _MUTED)
        _draw_text(draw, (left + 34, card_top + 54), value, _fit_font(draw, value, card_width - 50, 36, True), _FOREST)

    draw.rounded_rectangle((_MARGIN, table_top, _WIDTH - _MARGIN, table_bottom), radius=16, fill=_WHITE, outline=_LINE, width=2)
    _draw_text(draw, (_MARGIN + 22, table_top + 18), "Category-wise distribution", _font(26, True), _FOREST)
    _draw_text(draw, (_MARGIN + 22, table_top + 55), "Daily totals are zero outside the configured target period.", _font(18), _MUTED)
    header_y = table_top + 90
    columns = (350, 480, 610, 740, 870)
    for x, label in zip(columns, ("TODAY", "POINTS", "OVERALL", "POINTS", "SHARE")):
        _draw_text(draw, (x, header_y), label, _font(16, True), _MUTED, "ma")
    draw.line((_MARGIN + 20, table_top + 120, _WIDTH - _MARGIN - 20, table_top + 120), fill=_LINE, width=2)
    overall = {row["category"]: row for row in report["overall"]}
    overall_total = max(int(report["overall_total_copies"]), 0)
    for index, row in enumerate(rows):
        top = table_top + 122 + index * _ROW_HEIGHT
        category = str(row["category"])
        total = overall.get(category, {"copies": 0, "points": 0})
        color = CATEGORY_COLORS.get(category, CATEGORY_COLORS["Other"])
        share = total["copies"] / overall_total * 100 if overall_total else 0
        draw.ellipse((_MARGIN + 22, top + 23, _MARGIN + 34, top + 35), fill=color)
        _draw_text(draw, (_MARGIN + 44, top + 15), category, _fit_font(draw, category, 230, 21), _INK)
        for x, value in zip(columns[:4], (f"{int(row['copies']):,}", _format_number(row["points"]), f"{int(total['copies']):,}", _format_number(total["points"]))):
            _draw_text(draw, (x, top + 16), value, _fit_font(draw, value, 110, 21), _INK, "ma")
        draw.rounded_rectangle((820, top + 23, 905, top + 33), radius=5, fill=_TRACK)
        if share > 0:
            draw.rounded_rectangle((820, top + 23, 820 + max(1, round(85 * min(share, 100) / 100)), top + 33), radius=5, fill=color)
        _draw_text(draw, (970, top + 15), f"{share:.0f}%", _font(20, True), _INK, "ra")
        draw.line((_MARGIN + 20, top + _ROW_HEIGHT, _WIDTH - _MARGIN - 20, top + _ROW_HEIGHT), fill=_LINE)

    total_top = table_top + 122 + len(rows) * _ROW_HEIGHT
    _draw_text(draw, (_MARGIN + 44, total_top + 15), "Total", _font(21, True), _FOREST)
    totals = (f"{report['daily_total_copies']:,}", _format_number(report["daily_total_points"]), f"{report['overall_total_copies']:,}", _format_number(report["overall_total_points"]))
    for x, value in zip(columns[:4], totals):
        _draw_text(draw, (x, total_top + 15), value, _fit_font(draw, value, 110, 21, True), _FOREST, "ma")

    draw.rounded_rectangle((_MARGIN, progress_top, _WIDTH - _MARGIN, progress_top + 258), radius=16, fill=_WHITE, outline=_LINE, width=2)
    _draw_text(draw, (_MARGIN + 22, progress_top + 18), "Marathon progress", _font(27, True), _FOREST)
    percent = report["target_progress_pct"]
    ring = (_MARGIN + 38, progress_top + 72, _MARGIN + 190, progress_top + 224)
    draw.ellipse(ring, fill=_TRACK)
    if percent is not None and percent > 0:
        draw.pieslice(ring, -90, -90 + 360 * min(percent, 100) / 100, fill=_GREEN)
    draw.ellipse((ring[0] + 19, ring[1] + 19, ring[2] - 19, ring[3] - 19), fill=_WHITE)
    percentage_text = f"{percent:.1f}%" if percent is not None else "N/A"
    _draw_text(draw, ((ring[0] + ring[2]) / 2, progress_top + 117), percentage_text, _fit_font(draw, percentage_text, 108, 27, True), _FOREST, "ma")
    _draw_text(draw, ((ring[0] + ring[2]) / 2, progress_top + 155), "ACHIEVED", _font(14, True), _MUTED, "ma")
    _draw_text(draw, (280, progress_top + 82), "POINTS ACHIEVED", _font(17, True), _MUTED)
    _draw_text(draw, (650, progress_top + 82), "TOTAL TARGET", _font(17, True), _MUTED)
    achieved = f"{report['total_book_points']:,.2f}"
    target = f"{report['target_points']:,.2f}"
    _draw_text(draw, (280, progress_top + 112), achieved, _fit_font(draw, achieved, 300, 32, True), _FOREST)
    _draw_text(draw, (650, progress_top + 112), target, _fit_font(draw, target, 300, 32, True), _FOREST)
    progress_note = "Set an overall points target in Settings to show marathon progress." if percent is None else "Achievement is capped at 100%."
    _draw_text(draw, (280, progress_top + 184), progress_note, _fit_font(draw, progress_note, 700, 19), _MUTED)

    _draw_text(draw, (_MARGIN, currency_top), "CONTRIBUTIONS", _font(18, True), _MUTED)
    for index, (label, amount, color) in enumerate((
        ("Shastra Daan collected", report["shastra_daan_collected"], "#F8E1C4"),
        ("Total Lakshmi collected", report["total_lakshmi_collected"], "#E3DFF0"),
    )):
        left = _MARGIN + index * 508
        draw.rounded_rectangle((left, currency_top + 34, left + 492, currency_top + 145), radius=16, fill=_WHITE, outline=_LINE, width=2)
        _draw_text(draw, (left + 18, currency_top + 46), label, _font(20, True), _INK)
        _draw_currency_cell(image, draw, (left + 18, currency_top + 76, left + 474, currency_top + 132), amount, color, _font(27, True), rupee_symbol)

    footer_top = height - _FOOTER_HEIGHT
    draw.rectangle((0, footer_top, _WIDTH, height), fill=_FOREST)
    draw.rectangle((0, footer_top, _WIDTH, footer_top + 4), fill=_GOLD)
    _draw_text(draw, (_WIDTH / 2, footer_top + 12), "Hare Krishna! Thank you for your seva", _font(25, True), _WHITE, "ma")
    _draw_text(draw, (_WIDTH / 2, footer_top + 49), "A thoughtful way to track every book shared.", _font(19), _GOLD_LIGHT, "ma")

    output = BytesIO()
    image.save(output, format="JPEG", quality=94, optimize=True)
    return output.getvalue()
