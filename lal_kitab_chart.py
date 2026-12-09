"""
ধ্ৰুৱতৰা AI - Lal Kitab Chart Generator
Generates Lal Kitab kundli charts in 3 styles (Bengali, North Indian, South Indian)
with 4 language support (Assamese, Bengali, Hindi, English).

Key difference from Vedic charts: In Lal Kitab, 1st House is ALWAYS Aries (Mesh).
Planets are placed in houses based on their actual rashi positions.
"""

import io
import os
from PIL import Image, ImageDraw, ImageFont

# ═══════════════════════════════════════════════════════════════════════════════
# CONSTANTS
# ═══════════════════════════════════════════════════════════════════════════════

_FONTS_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "fonts")

# Planet short codes in 4 languages
PLANET_SHORT_I18N = {
    'as': {
        'Sun': 'ৰ', 'Moon': 'চ', 'Mars': 'ম', 'Mercury': 'বু',
        'Jupiter': 'বৃ', 'Venus': 'শু', 'Saturn': 'শ',
        'Rahu': 'ৰা', 'Ketu': 'কে',
    },
    'bn': {
        'Sun': 'র', 'Moon': 'চ', 'Mars': 'ম', 'Mercury': 'বু',
        'Jupiter': 'বৃ', 'Venus': 'শু', 'Saturn': 'শ',
        'Rahu': 'রা', 'Ketu': 'কে',
    },
    'hi': {
        'Sun': 'सू', 'Moon': 'चं', 'Mars': 'मं', 'Mercury': 'बु',
        'Jupiter': 'बृ', 'Venus': 'शु', 'Saturn': 'श',
        'Rahu': 'रा', 'Ketu': 'के',
    },
    'en': {
        'Sun': 'Su', 'Moon': 'Mo', 'Mars': 'Ma', 'Mercury': 'Me',
        'Jupiter': 'Ju', 'Venus': 'Ve', 'Saturn': 'Sa',
        'Rahu': 'Ra', 'Ketu': 'Ke',
    },
}

# Rashi names in 4 languages
RASHI_NAMES_I18N = {
    'as': ['মেষ', 'বৃষ', 'মিথুন', 'কৰ্কট', 'সিংহ', 'কন্যা', 'তুলা', 'বৃশ্চিক', 'ধনু', 'মকৰ', 'কুম্ভ', 'মীন'],
    'bn': ['মেষ', 'বৃষ', 'মিথুন', 'কর্কট', 'সিংহ', 'কন্যা', 'তুলা', 'বৃশ্চিক', 'ধনু', 'মকর', 'কুম্ভ', 'মীন'],
    'hi': ['मेष', 'वृष', 'मिथुन', 'कर्क', 'सिंह', 'कन्या', 'तुला', 'वृश्चिक', 'धनु', 'मकर', 'कुंभ', 'मीन'],
    'en': ['Aries', 'Taurus', 'Gemini', 'Cancer', 'Leo', 'Virgo', 'Libra', 'Scorpio', 'Sagittarius', 'Capricorn', 'Aquarius', 'Pisces'],
}

# Rashi numbers for North Indian chart
RASHI_NUMBERS_I18N = {
    'as': ['১', '২', '৩', '৪', '৫', '৬', '৭', '৮', '৯', '১০', '১১', '১২'],
    'bn': ['১', '২', '৩', '৪', '৫', '৬', '৭', '৮', '৯', '১০', '১১', '১২'],
    'hi': ['१', '२', '३', '४', '५', '६', '७', '८', '९', '१०', '११', '१२'],
    'en': ['1', '2', '3', '4', '5', '6', '7', '8', '9', '10', '11', '12'],
}

# Colors
BG_COLOR = "#FFF8F0"
LINE_COLOR = "#2c3e50"
RASI_COLOR = "#C62828"
PLANET_COLOR = "#1a237e"
ASC_HIGHLIGHT = "#FF6600"
LK_ACCENT = "#B71C1C"  # Lal Kitab red accent


# ═══════════════════════════════════════════════════════════════════════════════
# FONT LOADING (reusing same logic as kundli_chart.py)
# ═══════════════════════════════════════════════════════════════════════════════

def _find_font_path(lang: str = "as") -> str:
    if lang == "hi":
        primary = [
            os.path.join(_FONTS_DIR, "Nirmala.ttf"),
            "C:/Windows/Fonts/Nirmala.ttf",
            "C:/Windows/Fonts/Mangal.ttf",
            "/usr/share/fonts/truetype/noto/NotoSansDevanagari-Regular.ttf",
        ]
    elif lang == "en":
        primary = [
            "C:/Windows/Fonts/arial.ttf",
            "C:/Windows/Fonts/segoeui.ttf",
            "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
        ]
    else:
        primary = [
            os.path.join(_FONTS_DIR, "kalpurush.ttf"),
            os.path.join(_FONTS_DIR, "NotoSansBengali-Regular.ttf"),
            "C:/Windows/Fonts/kalpurush.ttf",
            "C:/Windows/Fonts/Nirmala.ttf",
            "/usr/share/fonts/truetype/noto/NotoSansBengali-Regular.ttf",
        ]
    for path in primary:
        if os.path.exists(path):
            return path
    return "C:/Windows/Fonts/arial.ttf" if os.name == "nt" else "DejaVuSans.ttf"


def _find_bold_font_path(lang: str = "as") -> str:
    if lang == "hi":
        primary = [
            os.path.join(_FONTS_DIR, "NirmalaB.ttf"),
            "C:/Windows/Fonts/NirmalaB.ttf",
            "C:/Windows/Fonts/MangalB.ttf",
        ]
    elif lang == "en":
        primary = [
            "C:/Windows/Fonts/arialbd.ttf",
            "C:/Windows/Fonts/segoeuib.ttf",
        ]
    else:
        primary = [
            os.path.join(_FONTS_DIR, "NotoSansBengali-Bold.ttf"),
            os.path.join(_FONTS_DIR, "NirmalaB.ttf"),
            "C:/Windows/Fonts/NirmalaB.ttf",
            "C:/Windows/Fonts/kalpurush.ttf",
        ]
    for path in primary:
        if os.path.exists(path):
            return path
    return _find_font_path(lang)


def _load_fonts(scale=1.0, lang: str = "as"):
    font_path = _find_font_path(lang)
    bold_path = _find_bold_font_path(lang)

    def _fs(base):
        return max(8, int(base * scale))

    return {
        "rasi": ImageFont.truetype(font_path, _fs(25)),
        "rasi_sm": ImageFont.truetype(font_path, _fs(20)),
        "planet": ImageFont.truetype(bold_path, _fs(28)),
        "planet_sm": ImageFont.truetype(bold_path, _fs(23)),
        "title": ImageFont.truetype(bold_path, _fs(30)),
        "title_sm": ImageFont.truetype(bold_path, _fs(25)),
        "number": ImageFont.truetype(bold_path, _fs(28)),
        "number_sm": ImageFont.truetype(bold_path, _fs(20)),
        "label": ImageFont.truetype(font_path, _fs(18)),
    }


# ═══════════════════════════════════════════════════════════════════════════════
# DRAWING HELPERS
# ═══════════════════════════════════════════════════════════════════════════════

def _draw_text_centered(draw, xy, text, font, fill):
    if not text:
        return
    bbox = draw.textbbox((0, 0), text, font=font)
    tw, th = bbox[2] - bbox[0], bbox[3] - bbox[1]
    x, y = xy
    draw.text((x - tw // 2, y - th // 2), text, font=font, fill=fill)


def _draw_text_centered_multi(draw, cx, cy, lines, font, fill, line_spacing=2):
    if not lines:
        return
    n = len(lines)
    if n <= 3:
        total_h = sum([draw.textbbox((0, 0), line, font=font)[3] - draw.textbbox((0, 0), line, font=font)[1] for line in lines])
        total_h += line_spacing * (n - 1)
        y = cy - total_h // 2
        for line in lines:
            bbox = draw.textbbox((0, 0), line, font=font)
            tw, th = bbox[2] - bbox[0], bbox[3] - bbox[1]
            draw.text((cx - tw // 2, y), line, font=font, fill=fill)
            y += th + line_spacing
    else:
        mid = (n + 1) // 2
        left_col = lines[:mid]
        right_col = lines[mid:]

        def _line_h(line):
            b = draw.textbbox((0, 0), line, font=font)
            return b[3] - b[1], b[2] - b[0]

        left_heights = [_line_h(l) for l in left_col]
        right_heights = [_line_h(l) for l in right_col]
        left_total = sum(h for h, _ in left_heights) + line_spacing * (len(left_col) - 1)
        right_total = sum(h for h, _ in right_heights) + line_spacing * (len(right_col) - 1)
        total_h = max(left_total, right_total)
        avg_w = sum(w for _, w in left_heights + right_heights) / max(1, len(left_heights) + len(right_heights))
        col_gap = int(avg_w * 0.8)
        ly = cy - total_h // 2
        for line, (th, tw) in zip(left_col, left_heights):
            draw.text((cx - col_gap // 2 - tw, ly), line, font=font, fill=fill)
            ly += th + line_spacing
        ry = cy - total_h // 2
        for line, (th, tw) in zip(right_col, right_heights):
            draw.text((cx + col_gap // 2, ry), line, font=font, fill=fill)
            ry += th + line_spacing


# ═══════════════════════════════════════════════════════════════════════════════
# BENGALI (EAST INDIAN) CHART
# ═══════════════════════════════════════════════════════════════════════════════

def _draw_bengali_chart(draw, W, H, planet_data, fonts, scale, rasi_names, planet_short):
    M = int(40 * scale)
    cell = (min(W, H) - 2 * M) / 3
    X0, Y0 = M, M + (H - min(W, H)) // 2
    lw = max(1, int(3 * scale))

    # Base grid
    draw.rectangle([X0, Y0, X0 + cell * 3, Y0 + cell * 3], outline=LINE_COLOR, width=lw)
    draw.line([(X0 + cell, Y0), (X0 + cell, Y0 + cell * 3)], fill=LINE_COLOR, width=lw)
    draw.line([(X0 + cell * 2, Y0), (X0 + cell * 2, Y0 + cell * 3)], fill=LINE_COLOR, width=lw)
    draw.line([(X0, Y0 + cell), (X0 + cell * 3, Y0 + cell)], fill=LINE_COLOR, width=lw)
    draw.line([(X0, Y0 + cell * 2), (X0 + cell * 3, Y0 + cell * 2)], fill=LINE_COLOR, width=lw)

    # Corner Diagonals
    draw.line([(X0, Y0 + cell * 3), (X0 + cell, Y0 + cell * 2)], fill=LINE_COLOR, width=lw)
    draw.line([(X0 + cell * 3, Y0 + cell * 3), (X0 + cell * 2, Y0 + cell * 2)], fill=LINE_COLOR, width=lw)
    draw.line([(X0, Y0), (X0 + cell, Y0 + cell)], fill=LINE_COLOR, width=lw)
    draw.line([(X0 + cell * 3, Y0), (X0 + cell * 2, Y0 + cell)], fill=LINE_COLOR, width=lw)

    # 12 Rasi mapping (0=Aries is always Top-Middle in Lal Kitab)
    houses = [
        (X0 + 1.5 * cell, Y0 + 0.5 * cell),    # 0: Aries (মেষ) - ALWAYS 1st house
        (X0 + 0.65 * cell, Y0 + 0.25 * cell),  # 1: Taurus
        (X0 + 0.25 * cell, Y0 + 0.65 * cell),  # 2: Gemini
        (X0 + 0.5 * cell, Y0 + 1.5 * cell),    # 3: Cancer
        (X0 + 0.25 * cell, Y0 + 2.35 * cell),  # 4: Leo
        (X0 + 0.65 * cell, Y0 + 2.75 * cell),  # 5: Virgo
        (X0 + 1.5 * cell, Y0 + 2.5 * cell),    # 6: Libra
        (X0 + 2.35 * cell, Y0 + 2.75 * cell),  # 7: Scorpio
        (X0 + 2.75 * cell, Y0 + 2.35 * cell),  # 8: Sagittarius
        (X0 + 2.5 * cell, Y0 + 1.5 * cell),    # 9: Capricorn
        (X0 + 2.75 * cell, Y0 + 0.65 * cell),  # 10: Aquarius
        (X0 + 2.35 * cell, Y0 + 0.25 * cell),  # 11: Pisces
    ]

    for rasi_idx, (cx, cy) in enumerate(houses):
        # In Lal Kitab, rasi_idx 0 (Aries) is ALWAYS the 1st house / lagna
        if rasi_idx == 0:
            # Highlight the 1st house (Aries) as lagna
            pad = 4
            draw.rectangle(
                [cx - cell / 2 + pad, cy - cell / 2 + pad, cx + cell / 2 - pad, cy + cell / 2 - pad],
                outline=ASC_HIGHLIGHT, width=2
            )

        if rasi_idx in planet_data and planet_data[rasi_idx]:
            planet_names = [planet_short.get(p, p) for p in planet_data[rasi_idx]]
            _draw_text_centered_multi(draw, cx, cy, planet_names, fonts["planet"], PLANET_COLOR, line_spacing=3)


# ═══════════════════════════════════════════════════════════════════════════════
# NORTH INDIAN CHART
# ═══════════════════════════════════════════════════════════════════════════════

def _draw_north_indian_chart(draw, W, H, planet_data, fonts, scale, rasi_numbers, planet_short):
    M = int(30 * scale)
    S = min(W, H) - 2 * M
    X0, Y0 = M + (W - min(W, H)) // 2, M
    lw = max(1, int(3 * scale))

    # Main Grid
    draw.rectangle([X0, Y0, X0 + S, Y0 + S], outline=LINE_COLOR, width=lw)
    draw.line([(X0, Y0 + S), (X0 + S, Y0)], fill=LINE_COLOR, width=lw)
    draw.line([(X0, Y0), (X0 + S, Y0 + S)], fill=LINE_COLOR, width=lw)
    draw.line([(X0 + S // 2, Y0), (X0 + S, Y0 + S // 2)], fill=LINE_COLOR, width=lw)
    draw.line([(X0 + S, Y0 + S // 2), (X0 + S // 2, Y0 + S)], fill=LINE_COLOR, width=lw)
    draw.line([(X0 + S // 2, Y0 + S), (X0, Y0 + S // 2)], fill=LINE_COLOR, width=lw)
    draw.line([(X0, Y0 + S // 2), (X0 + S // 2, Y0)], fill=LINE_COLOR, width=lw)

    # 12 Houses (H1=Top-Middle, Counter-Clockwise)
    houses = [
        (X0 + S * 0.50, Y0 + S * 0.25),  # H1 (Aries)
        (X0 + S * 0.25, Y0 + S * 0.12),  # H2
        (X0 + S * 0.12, Y0 + S * 0.25),  # H3
        (X0 + S * 0.25, Y0 + S * 0.50),  # H4
        (X0 + S * 0.12, Y0 + S * 0.75),  # H5
        (X0 + S * 0.25, Y0 + S * 0.88),  # H6
        (X0 + S * 0.50, Y0 + S * 0.75),  # H7
        (X0 + S * 0.75, Y0 + S * 0.88),  # H8
        (X0 + S * 0.88, Y0 + S * 0.75),  # H9
        (X0 + S * 0.75, Y0 + S * 0.50),  # H10
        (X0 + S * 0.88, Y0 + S * 0.25),  # H11
        (X0 + S * 0.75, Y0 + S * 0.12),  # H12
    ]

    for i, (cx, cy) in enumerate(houses):
        # In Lal Kitab, ascendant_index is always 0 (Aries)
        # So rasi_idx = i (house 1 = Aries = index 0)
        rasi_idx = i
        rasi_num_str = rasi_numbers[rasi_idx]

        _draw_text_centered(draw, (cx, cy - 10), rasi_num_str, fonts["number"], RASI_COLOR)

        # Highlight 1st house
        if i == 0:
            pad = 3
            draw.rectangle(
                [cx - S * 0.10, cy - S * 0.08, cx + S * 0.10, cy + S * 0.08],
                outline=ASC_HIGHLIGHT, width=2
            )

        if rasi_idx in planet_data and planet_data[rasi_idx]:
            planet_names = [planet_short.get(p, p) for p in planet_data[rasi_idx]]
            py = cy + 30 if i == 0 else cy + 12
            _draw_text_centered_multi(draw, cx, py, planet_names, fonts["planet_sm"], PLANET_COLOR, line_spacing=2)


# ═══════════════════════════════════════════════════════════════════════════════
# SOUTH INDIAN CHART
# ═══════════════════════════════════════════════════════════════════════════════

def _draw_south_indian_chart(draw, W, H, planet_data, fonts, scale, rasi_names, planet_short):
    M = int(30 * scale)
    S = min(W, H) - 2 * M
    cell = S / 4
    X0, Y0 = M + (W - min(W, H)) // 2, M
    lw = max(1, int(3 * scale))

    # Base Grid
    draw.rectangle([X0, Y0, X0 + S, Y0 + S], outline=LINE_COLOR, width=lw)
    for x in [1, 2, 3]:
        draw.line([(X0 + x * cell, Y0), (X0 + x * cell, Y0 + cell)], fill=LINE_COLOR, width=lw)
        draw.line([(X0 + x * cell, Y0 + 3 * cell), (X0 + x * cell, Y0 + S)], fill=LINE_COLOR, width=lw)
    for y in [1, 2, 3]:
        draw.line([(X0, Y0 + y * cell), (X0 + cell, Y0 + y * cell)], fill=LINE_COLOR, width=lw)
        draw.line([(X0 + 3 * cell, Y0 + y * cell), (X0 + S, Y0 + y * cell)], fill=LINE_COLOR, width=lw)
    draw.rectangle([X0 + cell, Y0 + cell, X0 + 3 * cell, Y0 + 3 * cell], outline=LINE_COLOR, width=lw)

    # 12 Rasi Mapping (Aries=top row 2nd box, Clockwise)
    houses = [
        (X0 + 1.5 * cell, Y0 + 0.5 * cell),  # 0: Aries
        (X0 + 2.5 * cell, Y0 + 0.5 * cell),  # 1: Taurus
        (X0 + 3.5 * cell, Y0 + 0.5 * cell),  # 2: Gemini
        (X0 + 3.5 * cell, Y0 + 1.5 * cell),  # 3: Cancer
        (X0 + 3.5 * cell, Y0 + 2.5 * cell),  # 4: Leo
        (X0 + 3.5 * cell, Y0 + 3.5 * cell),  # 5: Virgo
        (X0 + 2.5 * cell, Y0 + 3.5 * cell),  # 6: Libra
        (X0 + 1.5 * cell, Y0 + 3.5 * cell),  # 7: Scorpio
        (X0 + 0.5 * cell, Y0 + 3.5 * cell),  # 8: Sagittarius
        (X0 + 0.5 * cell, Y0 + 2.5 * cell),  # 9: Capricorn
        (X0 + 0.5 * cell, Y0 + 1.5 * cell),  # 10: Aquarius
        (X0 + 0.5 * cell, Y0 + 0.5 * cell),  # 11: Pisces
    ]

    for rasi_idx, (cx, cy) in enumerate(houses):
        # Highlight Aries (1st house in Lal Kitab)
        if rasi_idx == 0:
            pad = 5
            draw.rectangle(
                [cx - cell / 2 + pad, cy - cell / 2 + pad, cx + cell / 2 - pad, cy + cell / 2 - pad],
                outline=ASC_HIGHLIGHT, width=2
            )

        # Rasi name
        _draw_text_centered(draw, (cx, cy - 8), rasi_names[rasi_idx], fonts["rasi_sm"], RASI_COLOR)

        # Planets
        if rasi_idx in planet_data and planet_data[rasi_idx]:
            planet_names = [planet_short.get(p, p) for p in planet_data[rasi_idx]]
            _draw_text_centered_multi(draw, cx, cy + 16, planet_names, fonts["planet_sm"], PLANET_COLOR, line_spacing=2)


# ═══════════════════════════════════════════════════════════════════════════════
# MAIN EXPORT FUNCTIONS
# ═══════════════════════════════════════════════════════════════════════════════

def draw_lal_kitab_chart(
    style: str = "bengali",
    planet_rashis: dict = None,
    title: str = "",
    width: int = 700,
    height: int = 700,
    lang: str = "as",
) -> io.BytesIO:
    """
    Draw a Lal Kitab kundli chart.
    
    In Lal Kitab, the 1st house is ALWAYS Aries (Mesh, index 0).
    Planets are placed in houses based on their actual rashi positions.
    
    Args:
        style: "bengali", "north", or "south"
        planet_rashis: dict mapping planet name (English) -> rashi index (0-11)
        title: chart title
        width, height: image dimensions
        lang: language code (as/bn/hi/en)
    Returns:
        BytesIO buffer containing PNG image
    """
    if planet_rashis is None:
        planet_rashis = {}

    # Get i18n data
    planet_short = PLANET_SHORT_I18N.get(lang, PLANET_SHORT_I18N['en'])
    rasi_names = RASHI_NAMES_I18N.get(lang, RASHI_NAMES_I18N['en'])
    rasi_numbers = RASHI_NUMBERS_I18N.get(lang, RASHI_NUMBERS_I18N['en'])

    # Build planet_data dict: rashi_index -> list of planet short codes
    planet_data = {}
    for planet, rashi_idx in planet_rashis.items():
        if rashi_idx not in planet_data:
            planet_data[rashi_idx] = []
        short = planet_short.get(planet, planet[:2])
        planet_data[rashi_idx].append(short)

    # Scale fonts
    ref = 700.0
    scale = min(width, height) / ref
    fonts = _load_fonts(scale, lang)

    # Create image
    title_h = int(50 * scale) if title else 0
    img = Image.new("RGB", (width, height + title_h), BG_COLOR)
    draw = ImageDraw.Draw(img)

    if title:
        _draw_text_centered(draw, (width // 2, title_h // 2), title, fonts["title"], LK_ACCENT)

    chart_img = Image.new("RGB", (width, height), BG_COLOR)
    chart_draw = ImageDraw.Draw(chart_img)

    if style == "bengali":
        _draw_bengali_chart(chart_draw, width, height, planet_data, fonts, scale, rasi_names, planet_short)
    elif style == "north":
        _draw_north_indian_chart(chart_draw, width, height, planet_data, fonts, scale, rasi_numbers, planet_short)
    elif style == "south":
        _draw_south_indian_chart(chart_draw, width, height, planet_data, fonts, scale, rasi_names, planet_short)

    img.paste(chart_img, (0, title_h))

    buf = io.BytesIO()
    img.save(buf, format="PNG")
    buf.seek(0)
    return buf


def draw_lal_kitab_all_styles(
    planet_rashis: dict = None,
    width: int = 2100,
    height: int = 700,
    lang: str = "as",
) -> io.BytesIO:
    """
    Draw all 3 Lal Kitab chart styles side by side.
    
    Args:
        planet_rashis: dict mapping planet name -> rashi index (0-11)
        width, height: total image dimensions (3 charts side by side)
        lang: language code
    Returns:
        BytesIO buffer containing PNG image
    """
    if planet_rashis is None:
        planet_rashis = {}

    planet_short = PLANET_SHORT_I18N.get(lang, PLANET_SHORT_I18N['en'])
    rasi_names = RASHI_NAMES_I18N.get(lang, RASHI_NAMES_I18N['en'])
    rasi_numbers = RASHI_NUMBERS_I18N.get(lang, RASHI_NUMBERS_I18N['en'])

    # Build planet_data
    planet_data = {}
    for planet, rashi_idx in planet_rashis.items():
        if rashi_idx not in planet_data:
            planet_data[rashi_idx] = []
        short = planet_short.get(planet, planet[:2])
        planet_data[rashi_idx].append(short)

    chart_w = width // 3
    chart_h = height - 50

    ref = 700.0
    scale = min(chart_w, chart_h) / ref
    fonts = _load_fonts(scale, lang)

    img = Image.new("RGB", (width, height), BG_COLOR)
    draw = ImageDraw.Draw(img)

    # Title
    title_text = {
        'as': 'লাল কিতাব কুণ্ডলী — তিনিওটা আৰ্হি',
        'bn': 'লাল কিতাব কুণ্ডলী — তিনটি আর্হি',
        'hi': 'लाल किताब कुंडली — तीनों शैलियाँ',
        'en': 'Lal Kitab Kundli — All Three Styles',
    }.get(lang, 'Lal Kitab Kundli — All Three Styles')

    _draw_text_centered(draw, (width // 2, 25), title_text, fonts["title_sm"], LK_ACCENT)

    # Style labels
    style_labels = {
        'as': ['বঙালী আৰ্হি', 'উত্তৰ ভাৰতীয়', 'দক্ষিণ ভাৰতীয়'],
        'bn': ['বাংলা আর্হি', 'উত্তর ভারতীয়', 'দক্ষিণ ভারতীয়'],
        'hi': ['बंगाली शैली', 'उत्तर भारतीय', 'दक्षिण भारतीय'],
        'en': ['Bengali Style', 'North Indian', 'South Indian'],
    }.get(lang, ['Bengali', 'North', 'South'])

    styles = [
        ("bengali", _draw_bengali_chart, rasi_names),
        ("north", _draw_north_indian_chart, rasi_numbers),
        ("south", _draw_south_indian_chart, rasi_names),
    ]

    for i, (style_name, draw_fn, names) in enumerate(styles):
        x_offset = i * chart_w
        chart_img = Image.new("RGB", (chart_w, chart_h), BG_COLOR)
        chart_draw = ImageDraw.Draw(chart_img)

        if style_name == "north":
            draw_fn(chart_draw, chart_w, chart_h, planet_data, fonts, scale, names, planet_short)
        else:
            draw_fn(chart_draw, chart_w, chart_h, planet_data, fonts, scale, names, planet_short)

        img.paste(chart_img, (x_offset, 50))

        # Style label
        label_cx = x_offset + chart_w // 2
        _draw_text_centered(draw, (label_cx, height - 12), style_labels[i], fonts["label"], LK_ACCENT)

    buf = io.BytesIO()
    img.save(buf, format="PNG")
    buf.seek(0)
    return buf
