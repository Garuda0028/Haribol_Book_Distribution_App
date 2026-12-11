from datetime import date
from io import BytesIO
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont


_WIDTH = 1080
_MARGIN = 10
_COLUMN_WIDTHS = (560, 250, 250)
_HEADER_HEIGHT = 62
_ROW_HEIGHT = 56
_BANNER_HEIGHT = 150
_FOOTER_HEIGHT = 84
_INK = "#24332C"
_LINE = "#D5DED8"
_WHITE = "#FFFFFF"
_FOREST = "#164B38"
_DEEP = "#205C46"
_GOLD = "#D6AD58"
_GOLD_LIGHT = "#F6E7BE"
_CREAM = "#F7F3E6"
_PAGE = "#F7F8F5"
_MINT = "#DCEDE3"
_PEACH = "#F8E1C4"
_LAVENDER = "#E3DFF0"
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
    formatted = f"{float(value):,.2f}"
    return formatted.rstrip("0").rstrip(".")


def _draw_cell(draw, bounds, text, fill, font, align="center", padding=14, text_fill=_INK):
    left, top, right, bottom = bounds
    draw.rectangle(bounds, fill=fill, outline=_LINE, width=2)
    text = str(text)
    text_bounds = draw.textbbox((0, 0), text, font=font)
    text_width = text_bounds[2] - text_bounds[0]
    text_height = text_bounds[3] - text_bounds[1]
    if align == "right":
        x = right - padding - text_width
    elif align == "left":
        x = left + padding
    else:
        x = left + (right - left - text_width) / 2
    y = top + (bottom - top - text_height) / 2 - text_bounds[1]
    draw.text((x, y), text, fill=text_fill, font=font)


def _draw_currency_cell(image, draw, bounds, amount, fill, font, symbol):
    left, top, right, bottom = bounds
    text = f"{float(amount):,.2f}"
    text_bounds = draw.textbbox((0, 0), text, font=font)
    text_width = text_bounds[2] - text_bounds[0]
    text_height = text_bounds[3] - text_bounds[1]
    symbol_width = max(1, round(symbol.width * text_height / symbol.height))
    icon = symbol.resize((symbol_width, text_height), Image.Resampling.LANCZOS)
    x = round(left + (right - left - symbol_width - 4 - text_width) / 2)
    y = round(top + (bottom - top - text_height) / 2)
    draw.rectangle(bounds, fill=fill, outline=_LINE, width=2)
    image.paste(icon, (x, y), icon)
    draw.text((x + symbol_width + 4, y - text_bounds[1]), text, fill=_INK, font=font)


def _draw_centered(draw, box, text, fill, font):
    left, top, right, bottom = box
    text_bounds = draw.textbbox((0, 0), text, font=font)
    x = left + (right - left - (text_bounds[2] - text_bounds[0])) / 2
    y = top + (bottom - top - (text_bounds[3] - text_bounds[1])) / 2 - text_bounds[1]
    draw.text((x, y), text, fill=fill, font=font)


def render_distribution_report_jpeg(report):
    rows_per_table = len(report["daily"])
    data_rows = 2 * (rows_per_table + 1) + 4
    height = (
        _BANNER_HEIGHT
        + 2 * _MARGIN
        + 2 * _HEADER_HEIGHT
        + data_rows * _ROW_HEIGHT
        + _FOOTER_HEIGHT
    )
    image = Image.new("RGB", (_WIDTH, height), _PAGE)
    draw = ImageDraw.Draw(image)
    regular = _font(25)
    bold = _font(27, bold=True)
    small_bold = _font(23, bold=True)
    with Image.open(_RUPEE_SYMBOL) as source:
        rupee_symbol = source.convert("RGBA")

    x0 = _MARGIN
    x1 = x0 + _COLUMN_WIDTHS[0]
    x2 = x1 + _COLUMN_WIDTHS[1]
    x3 = x2 + _COLUMN_WIDTHS[2]
    y = _BANNER_HEIGHT + _MARGIN

    try:
        report_day = date.fromisoformat(str(report["date"]))
        date_title = f"{report_day:%A %B} {report_day.day}"
        banner_date = f"{report_day:%A, %d %B %Y}"
    except ValueError:
        date_title = str(report["date"])
        banner_date = date_title

    draw.rectangle((0, 0, _WIDTH, _BANNER_HEIGHT), fill=_FOREST)
    draw.rectangle((0, _BANNER_HEIGHT - 6, _WIDTH, _BANNER_HEIGHT), fill=_GOLD)
    _draw_centered(draw, (0, 18, _WIDTH, 78), "Haribol Book Distribution", _WHITE, _font(40, bold=True))
    _draw_centered(draw, (0, 76, _WIDTH, 112), "Daily Book Distribution Report", _GOLD_LIGHT, _font(26))
    _draw_centered(draw, (0, 108, _WIDTH, 140), banner_date, _GOLD, _font(24, bold=True))

    def table_header(title, color):
        nonlocal y
        for bounds, text in (
            ((x0, y, x1, y + _HEADER_HEIGHT), title),
            ((x1, y, x2, y + _HEADER_HEIGHT), "Book Count"),
            ((x2, y, x3, y + _HEADER_HEIGHT), "Points"),
        ):
            _draw_cell(draw, bounds, text, color, bold, text_fill=_WHITE)
        y += _HEADER_HEIGHT

    def category_table(rows, title, header_color, total_color, copies_total, points_total):
        nonlocal y
        table_header(title, header_color)
        for index, row in enumerate(rows):
            stripe = _WHITE if index % 2 == 0 else _PAGE
            _draw_cell(
                draw,
                (x0, y, x1, y + _ROW_HEIGHT),
                row["category"],
                stripe,
                regular,
                align="left",
            )
            _draw_cell(
                draw,
                (x1, y, x2, y + _ROW_HEIGHT),
                f'{int(row["copies"]):,}',
                _CREAM,
                regular,
            )
            _draw_cell(
                draw,
                (x2, y, x3, y + _ROW_HEIGHT),
                _format_number(row["points"]),
                stripe,
                regular,
            )
            y += _ROW_HEIGHT
        _draw_cell(
            draw,
            (x0, y, x1, y + _ROW_HEIGHT),
            "Total",
            total_color,
            bold,
            align="left",
        )
        _draw_cell(
            draw,
            (x1, y, x2, y + _ROW_HEIGHT),
            f"{int(copies_total):,}",
            total_color,
            bold,
        )
        _draw_cell(
            draw,
            (x2, y, x3, y + _ROW_HEIGHT),
            _format_number(points_total),
            total_color,
            bold,
        )
        y += _ROW_HEIGHT

    category_table(
        report["daily"],
        date_title,
        _FOREST,
        _MINT,
        report["daily_total_copies"],
        report["daily_total_points"],
    )
    category_table(
        report["overall"],
        "Overall Summary",
        _DEEP,
        _GOLD_LIGHT,
        report["overall_total_copies"],
        report["overall_total_points"],
    )

    _draw_cell(
        draw,
        (x0, y, x1, y + _ROW_HEIGHT),
        "Target Points",
        _GOLD_LIGHT,
        bold,
        align="left",
    )
    _draw_cell(
        draw,
        (x1, y, x3, y + _ROW_HEIGHT),
        _format_number(report["target_points"]),
        _GOLD_LIGHT,
        bold,
    )
    y += _ROW_HEIGHT

    _draw_cell(
        draw,
        (x0, y, x1, y + _ROW_HEIGHT),
        "Total Book Points",
        _MINT,
        bold,
        align="left",
    )
    _draw_cell(
        draw,
        (x1, y, x2, y + _ROW_HEIGHT),
        _format_number(report["total_book_points"]),
        _MINT,
        bold,
    )
    percentage = report["target_progress_pct"]
    percentage_text = f"{percentage:.2f} %" if percentage is not None else "N/A"
    _draw_cell(
        draw,
        (x2, y, x3, y + _ROW_HEIGHT),
        percentage_text,
        _MINT,
        bold,
    )
    y += _ROW_HEIGHT

    for label, amount, color in (
        (
            "Shastra Daan Collected",
            report["shastra_daan_collected"],
            _PEACH,
        ),
        (
            "Total Lakshmi Collected",
            report["total_lakshmi_collected"],
            _LAVENDER,
        ),
    ):
        _draw_cell(
            draw,
            (x0, y, x1, y + _ROW_HEIGHT),
            label,
            color,
            small_bold,
            align="left",
        )
        _draw_currency_cell(
            image,
            draw,
            (x1, y, x3, y + _ROW_HEIGHT),
            amount,
            color,
            regular,
            rupee_symbol,
        )
        y += _ROW_HEIGHT

    draw.rectangle((0, height - _FOOTER_HEIGHT, _WIDTH, height), fill=_FOREST)
    draw.rectangle((0, height - _FOOTER_HEIGHT, _WIDTH, height - _FOOTER_HEIGHT + 4), fill=_GOLD)
    _draw_centered(
        draw,
        (0, height - _FOOTER_HEIGHT + 4, _WIDTH, height - 34),
        "Hare Krishna! Thank you for your seva",
        _WHITE,
        _font(28, bold=True),
    )
    _draw_centered(
        draw,
        (0, height - 44, _WIDTH, height - 6),
        "A thoughtful way to track every book shared.",
        _GOLD_LIGHT,
        _font(20),
    )

    output = BytesIO()
    image.save(output, format="JPEG", quality=94, optimize=True)
    return output.getvalue()
