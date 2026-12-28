"""
ধ্ৰুৱতৰা AI - কুণ্ডলী চাৰ্ট নিৰ্মাতা (PIL + HarfBuzz OpenType Shaping)
Generates crisp Kundli charts (Bengali/East Indian, North Indian, South Indian, and All-in-One)
using HarfBuzz + Matplotlib Agg vector rasterization for flawless Assamese, Bengali, Hindi & English script shaping.
"""

import functools
import io
import os
import re
from PIL import Image, ImageDraw, ImageFont

try:
    import uharfbuzz as hb
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.path as mpath
    import matplotlib.patches as mpatches
    from matplotlib.figure import Figure
    from matplotlib.backends.backend_agg import FigureCanvasAgg
    import numpy as np
    _HAS_HARFBUZZ = True
except Exception:
    _HAS_HARFBUZZ = False

# Font paths
_BASE_DIR = os.path.dirname(os.path.abspath(__file__))
_FONTS_DIR = os.path.join(_BASE_DIR, "fonts")

# Default Assamese names (overridden by i18n when lang != 'as')
PLANET_SHORT_DISPLAY = {
    "ৰ": "ৰ",
    "চ": "চ",
    "ম": "ম",
    "বু": "বু",
    "বৃ": "বৃ",
    "শু": "শু",
    "শ": "শ",
    "ৰা": "ৰা",
    "কে": "কে",
    "লং": "লং",
}

PLANET_NAMES = {
    "ৰ": "ৰবি",
    "চ": "চন্দ্ৰ",
    "ম": "মংগল",
    "বু": "বুধ",
    "বৃ": "বৃহস্পতি",
    "শু": "শুক্ৰ",
    "শ": "শনি",
    "ৰা": "ৰাহু",
    "কে": "কেতু",
    "লং": "লগ্ন",
}

RASI_NAMES = [
    "মেষ", "বৃষ", "মিথুন", "কৰ্কট", "সিংহ", "কন্যা",
    "তুলা", "বৃশ্চিক", "ধনু", "মকৰ", "কুম্ভ", "মীন",
]

RASI_NUMBERS = ["১", "২", "৩", "৪", "৫", "৬", "৭", "৮", "৯", "১০", "১১", "১২"]

# Colors
BG_COLOR = "#FFF8F0"
CARD_BG = "#FFFDF9"
LINE_COLOR = "#1E293B"
RASI_COLOR = "#C62828"
PLANET_COLOR = "#1A237E"
ASC_HIGHLIGHT = "#FF6600"
MUTED_BORDER = "#E5D8C5"


# ═══════════════════════════════════════════════════════════════════════════════
# FONT LOADING & OPENTYPE SHAPING
# ═══════════════════════════════════════════════════════════════════════════════

def _find_font_path(lang: str = "as") -> str:
    """Find the best regular font for the given language."""
    if lang == "hi":
        primary = [
            os.path.join(_FONTS_DIR, "Nirmala.ttf"),
            os.path.join(_FONTS_DIR, "NotoSansDevanagari-Regular.ttf"),
            "C:/Windows/Fonts/Nirmala.ttf",
            "C:/Windows/Fonts/Mangal.ttf",
            "/usr/share/fonts/truetype/noto/NotoSansDevanagari-Regular.ttf",
            "/usr/share/fonts/noto/NotoSansDevanagari-Regular.ttf",
            "/usr/share/fonts/truetype/lohit-devanagari/Lohit-Devanagari.ttf",
        ]
    elif lang == "en":
        primary = [
            os.path.join(_FONTS_DIR, "NotoSans-Regular.ttf"),
            os.path.join(_FONTS_DIR, "Nirmala.ttf"),
            "C:/Windows/Fonts/arial.ttf",
            "C:/Windows/Fonts/segoeui.ttf",
            "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
        ]
    else:
        primary = [
            os.path.join(_FONTS_DIR, "NotoSansBengali-Regular.ttf"),
            os.path.join(_FONTS_DIR, "kalpurush.ttf"),
            os.path.join(_FONTS_DIR, "Nirmala.ttf"),
            "C:/Windows/Fonts/Nirmala.ttf",
            "C:/Windows/Fonts/kalpurush.ttf",
            "/usr/share/fonts/truetype/noto/NotoSansBengali-Regular.ttf",
            "/usr/share/fonts/noto/NotoSansBengali-Regular.ttf",
            "/usr/share/fonts/truetype/lohit-bengali/Lohit-Bengali.ttf",
        ]
    for path in primary:
        if os.path.exists(path):
            return path
    for path in (
        "C:/Windows/Fonts/arial.ttf",
        "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
    ):
        if os.path.exists(path):
            return path
    return "arial.ttf" if os.name == "nt" else "DejaVuSans.ttf"


def _find_bold_font_path(lang: str = "as") -> str:
    """Find the best bold font for the given language."""
    if lang == "hi":
        primary = [
            os.path.join(_FONTS_DIR, "NirmalaB.ttf"),
            os.path.join(_FONTS_DIR, "NotoSansDevanagari-Bold.ttf"),
            "C:/Windows/Fonts/NirmalaB.ttf",
            "C:/Windows/Fonts/MangalB.ttf",
            "/usr/share/fonts/truetype/noto/NotoSansDevanagari-Bold.ttf",
        ]
    elif lang == "en":
        primary = [
            os.path.join(_FONTS_DIR, "NotoSans-Bold.ttf"),
            os.path.join(_FONTS_DIR, "NirmalaB.ttf"),
            "C:/Windows/Fonts/arialbd.ttf",
            "C:/Windows/Fonts/segoeuib.ttf",
            "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
        ]
    else:
        primary = [
            os.path.join(_FONTS_DIR, "NotoSansBengali-Bold.ttf"),
            os.path.join(_FONTS_DIR, "NirmalaB.ttf"),
            os.path.join(_FONTS_DIR, "kalpurush.ttf"),
            "C:/Windows/Fonts/NirmalaB.ttf",
            "/usr/share/fonts/truetype/noto/NotoSansBengali-Bold.ttf",
            "/usr/share/fonts/noto/NotoSansBengali-Bold.ttf",
        ]
    for path in primary:
        if os.path.exists(path):
            return path
    return _find_font_path(lang)


@functools.lru_cache(maxsize=32)
def _get_hb_font(font_path: str):
    """Load and cache a HarfBuzz Font + UPEM for the given TTF path."""
    with open(font_path, "rb") as f:
        blob = hb.Blob(f.read())
    face = hb.Face(blob)
    hb_font = hb.Font(face)
    return hb_font, face.upem


def _resolve_script_font(script: str, bold: bool, default_lang: str) -> str:
    """Resolve the right font file for an individual Unicode script run."""
    if script == "Beng":
        return _find_bold_font_path("as") if bold else _find_font_path("as")
    if script == "Deva":
        return _find_bold_font_path("hi") if bold else _find_font_path("hi")
    return _find_bold_font_path(default_lang) if bold else _find_font_path(default_lang)


def _split_script_runs(text: str):
    """Split text into contiguous Indic (Beng/Deva) and Latin/neutral script runs."""
    pattern = (
        r"[\u0980-\u09FF\u200C\u200D]+(?:\s+[\u0980-\u09FF\u200C\u200D]+)*"
        r"|[\u0900-\u097F\u200C\u200D]+(?:\s+[\u0900-\u097F\u200C\u200D]+)*"
        r"|[^\u0900-\u09FF]+"
    )
    for seg in re.findall(pattern, text):
        if re.search(r"[\u0980-\u09FF]", seg):
            yield seg, "Beng", "as"
        elif re.search(r"[\u0900-\u097F]", seg):
            yield seg, "Deva", "hi"
        else:
            yield seg, "Latn", "en"


def _shape_text_paths(text: str, px_size: int, bold: bool, lang: str):
    """Shape mixed-script string with HarfBuzz and collect pixel-space vector paths."""
    all_verts = []
    all_codes = []
    cur_x = 0.0

    for seg, script, seg_lang in _split_script_runs(text):
        font_path = _resolve_script_font(script, bold, lang)
        hb_font, upem = _get_hb_font(font_path)
        buf = hb.Buffer()
        buf.add_str(seg)
        buf.direction = "ltr"
        buf.script = script
        buf.language = seg_lang
        hb.shape(hb_font, buf)

        scale = px_size / float(upem)
        df = hb.DrawFuncs()

        def _make_callbacks(ox_ref, oy_ref):
            def move_to(x, y, _c):
                all_verts.append((ox_ref[0] + x * scale, oy_ref[0] - y * scale))
                all_codes.append(mpath.Path.MOVETO)

            def line_to(x, y, _c):
                all_verts.append((ox_ref[0] + x * scale, oy_ref[0] - y * scale))
                all_codes.append(mpath.Path.LINETO)

            def quad_to(cx1, cy1, x, y, _c):
                all_verts.append((ox_ref[0] + cx1 * scale, oy_ref[0] - cy1 * scale))
                all_codes.append(mpath.Path.CURVE3)
                all_verts.append((ox_ref[0] + x * scale, oy_ref[0] - y * scale))
                all_codes.append(mpath.Path.CURVE3)

            def cubic_to(cx1, cy1, cx2, cy2, x, y, _c):
                all_verts.append((ox_ref[0] + cx1 * scale, oy_ref[0] - cy1 * scale))
                all_codes.append(mpath.Path.CURVE4)
                all_verts.append((ox_ref[0] + cx2 * scale, oy_ref[0] - cy2 * scale))
                all_codes.append(mpath.Path.CURVE4)
                all_verts.append((ox_ref[0] + x * scale, oy_ref[0] - y * scale))
                all_codes.append(mpath.Path.CURVE4)

            def close_path(_c):
                all_verts.append((ox_ref[0], oy_ref[0]))
                all_codes.append(mpath.Path.CLOSEPOLY)

            return move_to, line_to, quad_to, cubic_to, close_path

        ox_ref, oy_ref = [0.0], [0.0]
        mt, lt, qt, ct, cp = _make_callbacks(ox_ref, oy_ref)
        df.set_move_to_func(mt)
        df.set_line_to_func(lt)
        df.set_quadratic_to_func(qt)
        df.set_cubic_to_func(ct)
        df.set_close_path_func(cp)

        for info, pos in zip(buf.glyph_infos, buf.glyph_positions):
            ox_ref[0] = cur_x + pos.x_offset * scale
            oy_ref[0] = -pos.y_offset * scale
            hb_font.draw_glyph(info.codepoint, df)
            cur_x += pos.x_advance * scale

    return all_verts, all_codes


@functools.lru_cache(maxsize=2048)
def _rasterize_shaped_text(text: str, px_size: int, bold: bool, lang: str, fill: str):
    """Render and cache a crisp antialiased RGBA Image for shaped text."""
    if not text or not text.strip():
        return None
    if not _HAS_HARFBUZZ:
        return None
    verts, codes = _shape_text_paths(text, px_size, bold, lang)
    if not verts:
        return None

    arr = np.asarray(verts, dtype=float)
    minx, miny = float(arr[:, 0].min()) - 2.0, float(arr[:, 1].min()) - 2.0
    maxx, maxy = float(arr[:, 0].max()) + 2.0, float(arr[:, 1].max()) + 2.0
    w = max(2, int(np.ceil(maxx - minx)))
    h = max(2, int(np.ceil(maxy - miny)))

    fig = Figure(figsize=(w / 100.0, h / 100.0), dpi=100)
    canvas = FigureCanvasAgg(fig)
    ax = fig.add_axes([0, 0, 1, 1])
    ax.set_xlim(minx, minx + w)
    ax.set_ylim(miny + h, miny)
    ax.axis("off")
    fig.patch.set_alpha(0.0)
    ax.patch.set_alpha(0.0)
    ax.add_patch(mpatches.PathPatch(mpath.Path(verts, codes), facecolor=fill, edgecolor="none", lw=0))
    canvas.draw()
    return Image.fromarray(np.asarray(canvas.buffer_rgba()), "RGBA").copy()


def _load_fonts(scale=1.0, lang: str = "as"):
    """Load font specs (supporting both HarfBuzz vector specs and PIL fallback)."""
    font_path = _find_font_path(lang)
    bold_path = _find_bold_font_path(lang)

    def _fs(base):
        return max(10, int(base * scale))

    def _spec(path, size, bold):
        return {
            "size": size,
            "bold": bold,
            "lang": lang,
            "pil": ImageFont.truetype(path, size),
        }

    return {
        "rasi": _spec(font_path, _fs(26), False),
        "rasi_sm": _spec(font_path, _fs(21), False),
        "planet": _spec(bold_path, _fs(30), True),
        "planet_sm": _spec(bold_path, _fs(25), True),
        "planet_xs": _spec(bold_path, _fs(20), True),
        "title": _spec(bold_path, _fs(28), True),
        "title_sm": _spec(bold_path, _fs(22), True),
        "number": _spec(bold_path, _fs(26), True),
        "number_sm": _spec(bold_path, _fs(21), True),
        "legend": _spec(font_path, _fs(18), False),
    }


# ═══════════════════════════════════════════════════════════════════════════════
# DRAWING HELPERS
# ═══════════════════════════════════════════════════════════════════════════════

def _measure_text(draw, text: str, font_spec):
    """Return (width, height, optional_bitmap) for shaped or fallback text."""
    if not text:
        return 0, 0, None
    bmp = _rasterize_shaped_text(text, font_spec["size"], font_spec["bold"], font_spec["lang"], None) if False else None
    # Note: rasterize with concrete fill during draw; measure cheaply via shaped path bbox or bitmap
    if _HAS_HARFBUZZ:
        verts, _ = _shape_text_paths(text, font_spec["size"], font_spec["bold"], font_spec["lang"])
        if verts:
            arr = np.asarray(verts, dtype=float)
            w = max(2, int(np.ceil(arr[:, 0].max() - arr[:, 0].min() + 4)))
            h = max(2, int(np.ceil(arr[:, 1].max() - arr[:, 1].min() + 4)))
            return w, h, None
    bbox = draw.textbbox((0, 0), text, font=font_spec["pil"])
    return bbox[2] - bbox[0], bbox[3] - bbox[1], None


def _draw_text_centered(target_img, draw, xy, text, font_spec, fill):
    """Draw shaped text perfectly centered at (x, y)."""
    if not text or not text.strip():
        return
    bmp = _rasterize_shaped_text(text, font_spec["size"], font_spec["bold"], font_spec["lang"], fill)
    x, y = xy
    if bmp is not None:
        bw, bh = bmp.size
        target_img.paste(bmp, (int(round(x - bw / 2.0)), int(round(y - bh / 2.0))), bmp)
        return
    bbox = draw.textbbox((0, 0), text, font=font_spec["pil"])
    tw, th = bbox[2] - bbox[0], bbox[3] - bbox[1]
    draw.text((x - tw // 2, y - th // 2), text, font=font_spec["pil"], fill=fill)


def _draw_text_left(target_img, draw, xy, text, font_spec, fill):
    """Draw shaped text left-aligned vertically centered at (x, cy)."""
    if not text or not text.strip():
        return
    bmp = _rasterize_shaped_text(text, font_spec["size"], font_spec["bold"], font_spec["lang"], fill)
    x, cy = xy
    if bmp is not None:
        _, bh = bmp.size
        target_img.paste(bmp, (int(round(x)), int(round(cy - bh / 2.0))), bmp)
        return
    bbox = draw.textbbox((0, 0), text, font=font_spec["pil"])
    th = bbox[3] - bbox[1]
    draw.text((x, cy - th // 2), text, font=font_spec["pil"], fill=fill)


def _draw_text_grid_centered(target_img, draw, cx, cy, lines, font_spec, fill, cols=1, line_spacing=4, col_gap_px=12):
    """Draw shaped text lines centered at (cx, cy) arranged evenly across `cols` columns."""
    if not lines:
        return
    cols = max(1, min(cols, len(lines)))
    bmps = [
        (_rasterize_shaped_text(line, font_spec["size"], font_spec["bold"], font_spec["lang"], fill), line)
        for line in lines
    ]

    def _dims(bmp, line):
        if bmp is not None:
            return bmp.size
        b = draw.textbbox((0, 0), line, font=font_spec["pil"])
        return max(1, b[2] - b[0]), max(1, b[3] - b[1])

    dims = [_dims(bmp, line) for bmp, line in bmps]

    if cols == 1:
        total_h = sum(h for _, h in dims) + line_spacing * max(0, len(lines) - 1)
        y = cy - total_h / 2.0
        for (bmp, line), (w, h) in zip(bmps, dims):
            if bmp is not None:
                target_img.paste(bmp, (int(round(cx - w / 2.0)), int(round(y))), bmp)
            else:
                draw.text((cx - w // 2, y), line, font=font_spec["pil"], fill=fill)
            y += h + line_spacing
        return

    # Distribute items column-wise or balanced per column
    per_col = (len(lines) + cols - 1) // cols
    col_buckets = []
    for c_idx in range(cols):
        start = c_idx * per_col
        end = min(len(lines), start + per_col)
        if start < end:
            col_buckets.append(list(zip(bmps[start:end], dims[start:end])))

    col_widths = [max(w for _, (w, _) in bucket) for bucket in col_buckets]
    col_heights = [
        sum(h for _, (_, h) in bucket) + line_spacing * max(0, len(bucket) - 1)
        for bucket in col_buckets
    ]
    total_w = sum(col_widths) + col_gap_px * max(0, len(col_buckets) - 1)

    cur_x = cx - total_w / 2.0
    for bucket, cw, ch in zip(col_buckets, col_widths, col_heights):
        col_cx = cur_x + cw / 2.0
        y = cy - ch / 2.0
        for (bmp, line), (w, h) in bucket:
            if bmp is not None:
                target_img.paste(bmp, (int(round(col_cx - w / 2.0)), int(round(y))), bmp)
            else:
                draw.text((col_cx - w // 2, y), line, font=font_spec["pil"], fill=fill)
            y += h + line_spacing
        cur_x += cw + col_gap_px


def _draw_text_centered_multi(target_img, draw, cx, cy, lines, font_spec, fill, line_spacing=4, two_col_from=3, col_gap_px=12, max_cols=2):
    """Draw multiple lines centered at (cx, cy), switching to 2+ columns above threshold."""
    if not lines:
        return
    n = len(lines)
    if n < two_col_from:
        cols = 1
    elif max_cols >= 3 and n >= 5:
        cols = min(max_cols, 4 if n >= 7 else 3)
    else:
        cols = 2
    _draw_text_grid_centered(target_img, draw, cx, cy, lines, font_spec, fill, cols=cols, line_spacing=line_spacing, col_gap_px=col_gap_px)


# ═══════════════════════════════════════════════════════════════════════════════
# BENGALI (EAST INDIAN) CHART — 3x3 grid + split corners
# ═══════════════════════════════════════════════════════════════════════════════

def _draw_bengali_chart(chart_img, draw, W, H, ascendant_index, planet_data, fonts, scale=1.0, rasi_names=None, planet_short=None):
    if rasi_names is None:
        rasi_names = RASI_NAMES
    if planet_short is None:
        planet_short = PLANET_SHORT_DISPLAY

    M = int(28 * scale)
    S = min(W, H) - 2 * M
    cell = S / 3.0
    X0 = M + (W - min(W, H)) // 2
    Y0 = M + (H - min(W, H)) // 2
    lw = max(2, int(round(2.5 * scale)))

    # Outer & inner grid
    draw.rectangle([X0, Y0, X0 + S, Y0 + S], fill=CARD_BG, outline=LINE_COLOR, width=lw)
    for k in (1, 2):
        draw.line([(X0 + cell * k, Y0), (X0 + cell * k, Y0 + S)], fill=LINE_COLOR, width=lw)
        draw.line([(X0, Y0 + cell * k), (X0 + S, Y0 + cell * k)], fill=LINE_COLOR, width=lw)

    # Corner Diagonals
    draw.line([(X0, Y0), (X0 + cell, Y0 + cell)], fill=LINE_COLOR, width=lw)
    draw.line([(X0 + S, Y0), (X0 + 2 * cell, Y0 + cell)], fill=LINE_COLOR, width=lw)
    draw.line([(X0, Y0 + S), (X0 + cell, Y0 + 2 * cell)], fill=LINE_COLOR, width=lw)
    draw.line([(X0 + S, Y0 + S), (X0 + 2 * cell, Y0 + 2 * cell)], fill=LINE_COLOR, width=lw)

    # Exact polygon centroids (squares at 0.5, right triangles at 2/3 from hypotenuse)
    houses = [
        (X0 + 1.50 * cell, Y0 + 0.50 * cell),  # 0: Aries (square)
        (X0 + 0.67 * cell, Y0 + 0.30 * cell),  # 1: Taurus (triangle)
        (X0 + 0.30 * cell, Y0 + 0.67 * cell),  # 2: Gemini (triangle)
        (X0 + 0.50 * cell, Y0 + 1.50 * cell),  # 3: Cancer (square)
        (X0 + 0.30 * cell, Y0 + 2.33 * cell),  # 4: Leo (triangle)
        (X0 + 0.67 * cell, Y0 + 2.70 * cell),  # 5: Virgo (triangle)
        (X0 + 1.50 * cell, Y0 + 2.50 * cell),  # 6: Libra (square)
        (X0 + 2.33 * cell, Y0 + 2.70 * cell),  # 7: Scorpio (triangle)
        (X0 + 2.70 * cell, Y0 + 2.33 * cell),  # 8: Sagittarius (triangle)
        (X0 + 2.50 * cell, Y0 + 1.50 * cell),  # 9: Capricorn (square)
        (X0 + 2.70 * cell, Y0 + 0.67 * cell),  # 10: Aquarius (triangle)
        (X0 + 2.33 * cell, Y0 + 0.30 * cell),  # 11: Pisces (triangle)
    ]

    triangle_houses = {1, 2, 4, 5, 7, 8, 10, 11}
    for rasi_idx, (cx, cy) in enumerate(houses):
        if rasi_idx in planet_data and planet_data[rasi_idx]:
            p_lines = [planet_short.get(p, p) for p in planet_data[rasi_idx]]
            if rasi_idx in triangle_houses:
                f_spec = fonts["planet_xs"] if len(p_lines) >= 2 else fonts["planet_sm"]
                _draw_text_centered_multi(
                    chart_img, draw, cx, cy, p_lines, f_spec, PLANET_COLOR,
                    line_spacing=max(2, int(3 * scale)),
                    two_col_from=2,
                    col_gap_px=max(7, int(9 * scale)),
                    max_cols=3,
                )
            else:
                f_spec = fonts["planet_sm"] if len(p_lines) >= 6 else fonts["planet"]
                _draw_text_centered_multi(
                    chart_img, draw, cx, cy, p_lines, f_spec, PLANET_COLOR,
                    line_spacing=max(3, int(4 * scale)),
                    two_col_from=4,
                    col_gap_px=max(10, int(14 * scale)),
                    max_cols=3,
                )


# ═══════════════════════════════════════════════════════════════════════════════
# NORTH INDIAN DIAMOND CHART — Fixed Houses (1..12), Rotated Rashi Numbers
# ═══════════════════════════════════════════════════════════════════════════════

def _draw_north_indian_chart(chart_img, draw, W, H, ascendant_index, planet_data, fonts, scale=1.0, rasi_numbers=None, planet_short=None):
    if rasi_numbers is None:
        rasi_numbers = RASI_NUMBERS
    if planet_short is None:
        planet_short = PLANET_SHORT_DISPLAY

    M = int(26 * scale)
    S = min(W, H) - 2 * M
    X0 = M + (W - min(W, H)) // 2
    Y0 = M + (H - min(W, H)) // 2
    lw = max(2, int(round(2.6 * scale)))

    # Outer square + subtle warm tint inside House 1 (Lagna Top Diamond)
    draw.rectangle([X0, Y0, X0 + S, Y0 + S], fill=CARD_BG, outline=LINE_COLOR, width=lw)
    lagna_poly = [
        (X0 + 0.50 * S, Y0),
        (X0 + 0.75 * S, Y0 + 0.25 * S),
        (X0 + 0.50 * S, Y0 + 0.50 * S),
        (X0 + 0.25 * S, Y0 + 0.25 * S),
    ]
    draw.polygon(lagna_poly, fill="#FFF4E0")

    # Gold outer accent border just outside chart lines for refined finish
    trim_pad = max(4, int(round(5 * scale)))
    draw.rectangle(
        [X0 - trim_pad, Y0 - trim_pad, X0 + S + trim_pad, Y0 + S + trim_pad],
        outline="#D4A017", width=max(1, int(round(1.5 * scale)))
    )

    # Re-stroke outer frame & North Indian diagonals + inscribed diamond
    draw.rectangle([X0, Y0, X0 + S, Y0 + S], outline=LINE_COLOR, width=lw)
    draw.line([(X0, Y0 + S), (X0 + S, Y0)], fill=LINE_COLOR, width=lw)
    draw.line([(X0, Y0), (X0 + S, Y0 + S)], fill=LINE_COLOR, width=lw)
    draw.line([(X0 + S / 2, Y0), (X0 + S, Y0 + S / 2)], fill=LINE_COLOR, width=lw)
    draw.line([(X0 + S, Y0 + S / 2), (X0 + S / 2, Y0 + S)], fill=LINE_COLOR, width=lw)
    draw.line([(X0 + S / 2, Y0 + S), (X0, Y0 + S / 2)], fill=LINE_COLOR, width=lw)
    draw.line([(X0, Y0 + S / 2), (X0 + S / 2, Y0)], fill=LINE_COLOR, width=lw)

    # Dedicated (num_xy, planet_xy, shape_kind) for H1..H12 counter-clockwise:
    # shape_kind: 'diamond', 'h_tri' (wide top/bottom triangle), 'v_tri' (tall side triangle)
    house_layout = [
        ((X0 + 0.50 * S, Y0 + 0.425 * S), (X0 + 0.50 * S, Y0 + 0.220 * S), "diamond"),  # H1 top diamond (Lagna)
        ((X0 + 0.25 * S, Y0 + 0.185 * S), (X0 + 0.25 * S, Y0 + 0.082 * S), "h_tri"),    # H2 top-left triangle
        ((X0 + 0.195 * S, Y0 + 0.25 * S), (X0 + 0.085 * S, Y0 + 0.25 * S), "v_tri"),    # H3 left-top triangle
        ((X0 + 0.425 * S, Y0 + 0.50 * S), (X0 + 0.220 * S, Y0 + 0.50 * S), "diamond"),  # H4 left diamond
        ((X0 + 0.195 * S, Y0 + 0.75 * S), (X0 + 0.085 * S, Y0 + 0.75 * S), "v_tri"),    # H5 left-bottom triangle
        ((X0 + 0.25 * S, Y0 + 0.815 * S), (X0 + 0.25 * S, Y0 + 0.918 * S), "h_tri"),    # H6 bottom-left triangle
        ((X0 + 0.50 * S, Y0 + 0.575 * S), (X0 + 0.50 * S, Y0 + 0.780 * S), "diamond"),  # H7 bottom diamond
        ((X0 + 0.75 * S, Y0 + 0.815 * S), (X0 + 0.75 * S, Y0 + 0.918 * S), "h_tri"),    # H8 bottom-right triangle
        ((X0 + 0.805 * S, Y0 + 0.75 * S), (X0 + 0.915 * S, Y0 + 0.75 * S), "v_tri"),    # H9 right-bottom triangle
        ((X0 + 0.575 * S, Y0 + 0.50 * S), (X0 + 0.780 * S, Y0 + 0.50 * S), "diamond"),  # H10 right diamond
        ((X0 + 0.805 * S, Y0 + 0.25 * S), (X0 + 0.915 * S, Y0 + 0.25 * S), "v_tri"),    # H11 right-top triangle
        ((X0 + 0.75 * S, Y0 + 0.185 * S), (X0 + 0.75 * S, Y0 + 0.082 * S), "h_tri"),    # H12 top-right triangle
    ]

    for i, (num_xy, pl_xy, kind) in enumerate(house_layout):
        rasi_idx = (ascendant_index + i) % 12
        _draw_text_centered(
            chart_img, draw, num_xy, rasi_numbers[rasi_idx],
            fonts["number"] if kind == "diamond" else fonts["number_sm"],
            ASC_HIGHLIGHT if i == 0 else RASI_COLOR,
        )
        if rasi_idx in planet_data and planet_data[rasi_idx]:
            p_lines = [planet_short.get(p, p) for p in planet_data[rasi_idx]]
            n = len(p_lines)
            if kind == "h_tri":
                # Top/Bottom triangles are wide horizontally & short vertically (important for D2 Hora)
                f_spec = fonts["planet_xs"] if n >= 2 else fonts["planet_sm"]
                _draw_text_centered_multi(
                    chart_img, draw, pl_xy[0], pl_xy[1], p_lines, f_spec, PLANET_COLOR,
                    line_spacing=max(2, int(2 * scale)),
                    two_col_from=2,
                    col_gap_px=max(5, int(7 * scale)),
                    max_cols=4 if n >= 7 else 3,
                )
            elif kind == "v_tri":
                # Side triangles are tall vertically & narrow horizontally: stack 1-3 vertically first
                f_spec = fonts["planet_xs"] if n >= 3 else fonts["planet_sm"]
                _draw_text_centered_multi(
                    chart_img, draw, pl_xy[0], pl_xy[1], p_lines, f_spec, PLANET_COLOR,
                    line_spacing=max(2, int(2.5 * scale)),
                    two_col_from=4,
                    col_gap_px=max(4, int(5 * scale)),
                    max_cols=2,
                )
            else:
                # Center Diamonds (H1, H4, H7, H10)
                f_spec = fonts["planet_xs"] if n >= 6 else (fonts["planet_sm"] if n >= 4 else fonts["planet"])
                _draw_text_centered_multi(
                    chart_img, draw, pl_xy[0], pl_xy[1], p_lines, f_spec, PLANET_COLOR,
                    line_spacing=max(2, int(3 * scale)),
                    two_col_from=4,
                    col_gap_px=max(8, int(11 * scale)),
                    max_cols=3,
                )


# ═══════════════════════════════════════════════════════════════════════════════
# SOUTH INDIAN CHART — 4x4 grid, top-header rashi name + generous planet area
# ═══════════════════════════════════════════════════════════════════════════════

def _draw_south_indian_chart(chart_img, draw, W, H, ascendant_index, planet_data, fonts, scale=1.0, rasi_names=None, planet_short=None):
    if rasi_names is None:
        rasi_names = RASI_NAMES
    if planet_short is None:
        planet_short = PLANET_SHORT_DISPLAY

    M = int(28 * scale)
    S = min(W, H) - 2 * M
    cell = S / 4.0
    X0 = M + (W - min(W, H)) // 2
    Y0 = M + (H - min(W, H)) // 2
    lw = max(2, int(round(2.5 * scale)))

    draw.rectangle([X0, Y0, X0 + S, Y0 + S], fill=CARD_BG, outline=LINE_COLOR, width=lw)
    for k in (1, 2, 3):
        draw.line([(X0 + k * cell, Y0), (X0 + k * cell, Y0 + cell)], fill=LINE_COLOR, width=lw)
        draw.line([(X0 + k * cell, Y0 + 3 * cell), (X0 + k * cell, Y0 + S)], fill=LINE_COLOR, width=lw)
        draw.line([(X0, Y0 + k * cell), (X0 + cell, Y0 + k * cell)], fill=LINE_COLOR, width=lw)
        draw.line([(X0 + 3 * cell, Y0 + k * cell), (X0 + S, Y0 + k * cell)], fill=LINE_COLOR, width=lw)
    draw.rectangle([X0 + cell, Y0 + cell, X0 + 3 * cell, Y0 + 3 * cell], fill=BG_COLOR, outline=LINE_COLOR, width=lw)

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
        if rasi_idx == ascendant_index:
            pad = max(3, int(4 * scale))
            draw.rectangle(
                [cx - cell / 2 + pad, cy - cell / 2 + pad, cx + cell / 2 - pad, cy + cell / 2 - pad],
                outline=ASC_HIGHLIGHT, width=max(2, int(2.5 * scale))
            )

        # Rashi label in top 25% of box; planets centered in bottom 65%
        _draw_text_centered(chart_img, draw, (cx, cy - cell * 0.28), rasi_names[rasi_idx], fonts["rasi_sm"], RASI_COLOR)

        if rasi_idx in planet_data and planet_data[rasi_idx]:
            p_lines = [planet_short.get(p, p) for p in planet_data[rasi_idx]]
            _draw_text_centered_multi(
                chart_img, draw, cx, cy + cell * 0.13, p_lines, fonts["planet_sm"], PLANET_COLOR,
                line_spacing=max(2, int(3 * scale)),
                two_col_from=3,
                col_gap_px=max(8, int(12 * scale)),
            )


# ═══════════════════════════════════════════════════════════════════════════════
# MAIN EXPORT LOGIC
# ═══════════════════════════════════════════════════════════════════════════════

def _get_i18n_chart_metadata(lang: str):
    """Fetch localized planet/rashi metadata with safe Assamese defaults."""
    try:
        from prediction_i18n import (
            get_kundli_planet_name_i18n, get_kundli_planet_short_i18n,
            get_kundli_rashi_name_i18n, get_kundli_rashi_number_i18n
        )
        p_names = {k: get_kundli_planet_name_i18n(k, lang) for k in PLANET_NAMES}
        p_short = {k: get_kundli_planet_short_i18n(k, lang) for k in PLANET_SHORT_DISPLAY}
        r_names = [get_kundli_rashi_name_i18n(i, lang) for i in range(12)]
        r_nums = [get_kundli_rashi_number_i18n(i, lang) for i in range(12)]
        return p_names, p_short, r_names, r_nums
    except ImportError:
        return PLANET_NAMES, PLANET_SHORT_DISPLAY, RASI_NAMES, RASI_NUMBERS


def draw_kundli_chart(
    style: str = "bengali",
    ascendant_index: int = 0,
    planet_data: dict = None,
    title: str = "",
    width: int = 700,
    height: int = 700,
    lang: str = "as",
) -> io.BytesIO:
    """Render a single Kundli chart PNG (Bengali/East, North Indian, or South Indian)."""
    if planet_data is None:
        planet_data = {}

    _, _planet_short, _rasi_names, _rasi_numbers = _get_i18n_chart_metadata(lang)

    ref = 700.0
    scale = min(width, height) / ref
    fonts = _load_fonts(scale, lang)
    title_h = int(52 * scale) if title else 0
    img = Image.new("RGB", (width, height + title_h), BG_COLOR)
    draw = ImageDraw.Draw(img)

    if title:
        _draw_text_centered(img, draw, (width // 2, title_h // 2), title, fonts["title"], PLANET_COLOR)

    chart_img = Image.new("RGB", (width, height), BG_COLOR)
    chart_draw = ImageDraw.Draw(chart_img)

    if style == "bengali":
        _draw_bengali_chart(chart_img, chart_draw, width, height, ascendant_index, planet_data, fonts, scale, _rasi_names, _planet_short)
    elif style == "north":
        _draw_north_indian_chart(chart_img, chart_draw, width, height, ascendant_index, planet_data, fonts, scale, _rasi_numbers, _planet_short)
    elif style == "south":
        _draw_south_indian_chart(chart_img, chart_draw, width, height, ascendant_index, planet_data, fonts, scale, _rasi_names, _planet_short)

    img.paste(chart_img, (0, title_h))

    buf = io.BytesIO()
    img.save(buf, format="PNG")
    buf.seek(0)
    return buf


def draw_all_styles(
    ascendant_index: int = 0,
    planet_data: dict = None,
    width: int = 1440,
    height: int = 1460,
    lang: str = "as",
    title: str = "",
) -> io.BytesIO:
    """
    Render all 3 Kundli chart styles (Bengali/East, North, South) + Legend Key card
    in a balanced 2x2 grid so every chart remains sharp and legible on mobile & desktop.
    """
    if planet_data is None:
        planet_data = {}

    _planet_names, _planet_short, _rasi_names, _rasi_numbers = _get_i18n_chart_metadata(lang)

    pad = 24
    header_h = 56 if title else 20
    cell_w = (width - 3 * pad) // 2
    cell_h = (height - header_h - 3 * pad) // 2
    label_h = 44
    chart_size = min(cell_w - 20, cell_h - label_h - 10)
    scale = chart_size / 700.0
    fonts = _load_fonts(max(0.85, scale), lang)

    img = Image.new("RGB", (width, height), BG_COLOR)
    draw = ImageDraw.Draw(img)

    if title:
        _draw_text_centered(img, draw, (width // 2, header_h // 2 + 4), title, _load_fonts(0.95, lang)["title"], PLANET_COLOR)

    style_labels = {
        "as": [("bengali", "বঙালী আৰ্হি (East Indian)"), ("north", "উত্তৰ ভাৰতীয় (North Indian)"), ("south", "দক্ষিণ ভাৰতীয় (South Indian)")],
        "bn": [("bengali", "বাংলা আর্হি (East Indian)"), ("north", "উত্তর ভারতীয় (North Indian)"), ("south", "দক্ষিণ ভারতীয় (South Indian)")],
        "hi": [("bengali", "बंगाली शैली (East Indian)"), ("north", "उत्तर भारतीय (North Indian)"), ("south", "दक्षिण भारतीय (South Indian)")],
        "en": [("bengali", "Bengali Style (East Indian)"), ("north", "North Indian Style"), ("south", "South Indian Style")],
    }
    styles = style_labels.get(lang, style_labels["as"])

    positions = [
        (pad, header_h + pad),
        (2 * pad + cell_w, header_h + pad),
        (pad, header_h + 2 * pad + cell_h),
    ]

    for (style, label), (bx, by) in zip(styles, positions):
        draw.rounded_rectangle([bx, by, bx + cell_w, by + cell_h], radius=16, fill=CARD_BG, outline=MUTED_BORDER, width=2)
        _draw_text_centered(img, draw, (bx + cell_w // 2, by + label_h // 2 + 4), label, fonts["title_sm"], PLANET_COLOR)

        sub_img = Image.new("RGB", (chart_size, chart_size), CARD_BG)
        sub_draw = ImageDraw.Draw(sub_img)
        if style == "bengali":
            _draw_bengali_chart(sub_img, sub_draw, chart_size, chart_size, ascendant_index, planet_data, fonts, scale, _rasi_names, _planet_short)
        elif style == "north":
            _draw_north_indian_chart(sub_img, sub_draw, chart_size, chart_size, ascendant_index, planet_data, fonts, scale, _rasi_numbers, _planet_short)
        elif style == "south":
            _draw_south_indian_chart(sub_img, sub_draw, chart_size, chart_size, ascendant_index, planet_data, fonts, scale, _rasi_names, _planet_short)

        cx_off = bx + (cell_w - chart_size) // 2
        cy_off = by + label_h + (cell_h - label_h - chart_size) // 2
        img.paste(sub_img, (cx_off, cy_off))

    # Bottom-Right card: Planet Legend & Ascendant Info
    lx, ly = 2 * pad + cell_w, header_h + 2 * pad + cell_h
    draw.rounded_rectangle([lx, ly, lx + cell_w, ly + cell_h], radius=16, fill=CARD_BG, outline=MUTED_BORDER, width=2)
    legend_titles = {
        "as": "গ্ৰহ সংকেত আৰু লগ্ন",
        "bn": "গ্রহ সংকেত ও লগ্ন",
        "hi": "ग्रह संकेत और लग्न",
        "en": "Planet Symbols & Lagna",
    }
    lagna_prefixes = {
        "as": f"লগ্ন ৰাশি: {_rasi_names[ascendant_index % 12]}",
        "bn": f"লগ্ন রাশি: {_rasi_names[ascendant_index % 12]}",
        "hi": f"लग्न राशि: {_rasi_names[ascendant_index % 12]}",
        "en": f"Ascendant (Lagna): {_rasi_names[ascendant_index % 12]}",
    }
    _draw_text_centered(img, draw, (lx + cell_w // 2, ly + label_h // 2 + 4), legend_titles.get(lang, legend_titles["as"]), fonts["title_sm"], ASC_HIGHLIGHT)
    _draw_text_centered(img, draw, (lx + cell_w // 2, ly + label_h + 26), lagna_prefixes.get(lang, lagna_prefixes["as"]), fonts["rasi"], RASI_COLOR)

    # Render all 10 abbreviations (Sun..Ketu, Lagna) cleanly in 2 columns inside the legend card
    keys_order = list(PLANET_SHORT_DISPLAY.keys())
    row_h = max(36, (cell_h - label_h - 80) // 5)
    start_y = ly + label_h + 76
    col_x = [lx + 46, lx + cell_w // 2 + 24]
    legend_fonts = _load_fonts(0.95, lang)
    for idx, p_key in enumerate(keys_order):
        col = idx // 5
        row = idx % 5
        short_lbl = _planet_short.get(p_key, p_key)
        full_lbl = _planet_names.get(p_key, p_key)
        cy_row = start_y + row * row_h
        _draw_text_left(img, draw, (col_x[col], cy_row), f"{short_lbl}  =  {full_lbl}", legend_fonts["rasi"], PLANET_COLOR)

    buf = io.BytesIO()
    img.save(buf, format="PNG")
    buf.seek(0)
    return buf


if __name__ == "__main__":
    sample_data = {
        0: ["লং"],
        1: ["ৰা"],
        6: ["ম", "শ"],
        7: ["শু", "কে"],
        8: ["ৰ", "বু", "বৃ"],
        11: ["চ"],
    }
    for lang in ("as", "bn", "hi", "en"):
        buf = draw_all_styles(ascendant_index=0, planet_data=sample_data, lang=lang, title=f"Ditul Sarma (D1) [{lang}]")
        with open(f"test_chart_all_{lang}.png", "wb") as f:
            f.write(buf.read())
        print(f"Saved test_chart_all_{lang}.png cleanly.")
