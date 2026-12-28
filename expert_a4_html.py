"""
A4 Print-Ready HTML & PDF Renderer for Dhrubatara AI Life Report
=================================================================
Generates self-contained royal A4-formatted HTML documents used both for:
1. Direct downloadable standalone A4 HTML (`Ai_Life_Report_*_A4.html`) & browser A4 Print
2. Headless Chromium A4 PDF generation via `pdf_worker.py` (`Ai_Life_Report_*_A4.pdf`)
"""

import html
import os
from typing import Any, Dict

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
FONTS_DIR = os.path.join(BASE_DIR, "fonts")


def _esc(val: Any) -> str:
    if val is None:
        return ""
    return html.escape(str(val), quote=True)


def _local_font_faces_css() -> str:
    """Emit local file:// @font-face declarations for Playwright PDF generation."""
    blocks = []
    font_specs = [
        ("Noto Sans Bengali", "NotoSansBengali-Regular.ttf", 400),
        ("Noto Sans Bengali", "NotoSansBengali-Bold.ttf", 700),
        ("Nirmala UI Local", "Nirmala.ttf", 400),
        ("Nirmala UI Local", "NirmalaB.ttf", 700),
    ]
    for family, fname, weight in font_specs:
        fpath = os.path.join(FONTS_DIR, fname)
        if os.path.exists(fpath):
            uri = "file:///" + fpath.replace("\\", "/")
            blocks.append(
                f"@font-face {{ font-family: '{family}'; src: url('{uri}') format('truetype'); "
                f"font-weight: {weight}; font-style: normal; font-display: swap; }}"
            )
    return "\n".join(blocks)


def _render_expert_inner_markup(report: Dict[str, Any]) -> str:
    """Render inner HTML markup for the royal AI Life Report (shared by A4 standalone & Custom PDF)."""
    p = report.get("profile") or {}
    desc = report.get("description") or {}
    domains = report.get("domains") or []
    planets = report.get("planets") or []

    planet_rows_html = []
    for pl in planets:
        tags = [pl.get("dignity", "")]
        if pl.get("retrograde"):
            tags.append("Retrograde")
        if pl.get("combust"):
            tags.append("Combust")
        if pl.get("tikshna"):
            tags.append("Tikshna")
        state_str = " · ".join(t for t in tags if t)
        planet_rows_html.append(
            "<tr>"
            f"<td><strong>{_esc(pl.get('name'))}</strong></td>"
            f"<td>{_esc(pl.get('rashi'))}</td>"
            f"<td>{_esc(pl.get('dms'))}</td>"
            f"<td>{_esc(pl.get('house'))}</td>"
            f"<td>{_esc(pl.get('nakshatra'))} ({_esc(pl.get('nakLord'))})</td>"
            f"<td>{_esc(state_str)}</td>"
            "</tr>"
        )

    domains_html = []
    for idx, dom in enumerate(domains, 1):
        score = int(dom.get("score") or 50)
        bar_color = _esc(dom.get("barColor") or "#2e8b57")
        paras_html = "".join(f'<p class="domain-para">{_esc(pt)}</p>' for pt in (dom.get("paragraphs") or []))
        rem_txt = (dom.get("remedyText") or "").strip()
        rem_html = f'<div class="remedy-box">{_esc(rem_txt)}</div>' if rem_txt else ""
        domains_html.append(
            '<section class="domain-card">'
            '<div class="domain-head">'
            f"<h2>{idx}. {_esc(dom.get('title'))}</h2>"
            '<div class="domain-score-box">'
            f'<span class="tier-badge">{_esc(dom.get("tierLabel"))}</span>'
            f'<span class="score-num">{score} / 100</span>'
            "</div>"
            "</div>"
            '<div class="score-bar-track">'
            f'<div class="score-bar-fill" style="width:{score}%;background:{bar_color};"></div>'
            "</div>"
            f'<div class="domain-body">{paras_html}{rem_html}</div>'
            "</section>"
        )

    conj_cards = []
    for c in desc.get("conjunctions") or []:
        cls = "badge-shubh" if c.get("polarity") == "BENEFIC_PAIR" else "badge-paap"
        combined = " ".join(x for x in (c.get("description"), c.get("houseImpact"), c.get("remedy")) if x)
        conj_cards.append(
            f'<div class="rule-card {cls}">'
            f"<h4>{_esc(c.get('house'))} • {_esc(c.get('title'))} ({_esc(c.get('planets'))})</h4>"
            f"<p>{_esc(combined)}</p>"
            "</div>"
        )
    conj_section = (
        '<section class="panel-card">'
        '<h3 class="panel-title">A. Conjunction Analysis</h3>'
        f'<div class="sub-grid">{"".join(conj_cards)}</div>'
        "</section>"
        if conj_cards
        else ""
    )

    kartari_cards = []
    for k in desc.get("strictKartari") or []:
        cls = "badge-shubh" if k.get("type") == "SHUBH" else ("badge-paap" if k.get("type") == "PAAP" else "badge-mixed")
        combined = " ".join(x for x in (k.get("text"), k.get("reflection")) if x)
        kartari_cards.append(
            f'<div class="rule-card {cls}">'
            f"<h4>{_esc(k.get('house'))} • {_esc(k.get('heading'))}</h4>"
            f"<p>{_esc(combined)}</p>"
            "</div>"
        )
    kartari_section = (
        '<section class="panel-card">'
        '<h3 class="panel-title">B. Strict Kartari Yoga &amp; 7th-House Reflection</h3>'
        f'<div class="sub-grid">{"".join(kartari_cards)}</div>'
        "</section>"
        if kartari_cards
        else ""
    )

    surround_cards = []
    for s in desc.get("surrounding") or []:
        cls = "badge-shubh" if s.get("type") == "SHUBH" else "badge-paap"
        combined = " ".join(x for x in (s.get("text"), s.get("reflection")) if x)
        surround_cards.append(
            f'<div class="rule-card {cls}">'
            f"<h4>{_esc(s.get('house'))} • {_esc(s.get('heading'))}</h4>"
            f"<p>{_esc(combined)}</p>"
            "</div>"
        )
    surround_section = (
        '<section class="panel-card">'
        '<h3 class="panel-title">C. Occupation &amp; Aspect Surrounding Strength</h3>'
        f'<div class="sub-grid">{"".join(surround_cards)}</div>'
        "</section>"
        if surround_cards
        else ""
    )

    tbl_hdrs = desc.get("tableHeaders") or {}
    summary_rows = []
    for hs in desc.get("housesSummary") or []:
        summary_rows.append(
            "<tr>"
            f"<td><strong>{_esc(hs.get('houseName'))}</strong></td>"
            f"<td>{_esc(hs.get('lordName'))}<br><small>{_esc(hs.get('status'))}</small></td>"
            f"<td>{_esc(tbl_hdrs.get('occupantsLabel', 'Occupants'))}: {_esc(hs.get('occupants'))}<br>"
            f"{_esc(tbl_hdrs.get('aspectsLabel', 'Aspects'))}: {_esc(hs.get('aspects'))}</td>"
            f"<td>{_esc(hs.get('significations'))}<br><small>{_esc(hs.get('effectNote'))}</small></td>"
            "</tr>"
        )

    return f"""
        <header class="royal-header">
            <h1 class="royal-title">{_esc(report.get('reportTitle'))}</h1>
            <p class="royal-sub">{_esc(p.get('name'))} • {_esc(p.get('genderDisplay'))} • {_esc(p.get('dob'))} {_esc(p.get('tob'))} • {_esc(p.get('place'))}</p>
            <div class="birth-grid">
                <div class="birth-pill"><small>Lagna</small>{_esc(p.get('lagnaRashi'))} ({_esc(p.get('lagnaDms'))})</div>
                <div class="birth-pill"><small>Moon Sign / Nakshatra</small>{_esc(p.get('moonRashi'))} • {_esc(p.get('moonNakshatra'))}</div>
                <div class="birth-pill"><small>Active Maha / Antar</small>{_esc(p.get('mahaLordName'))} → {_esc(p.get('antarLordName'))}</div>
            </div>
        </header>

        <section class="panel-card">
            <h3 class="panel-title">Planetary Snapshots</h3>
            <table class="vedic-table">
                <thead>
                    <tr>
                        <th>Planet</th><th>Sign</th><th>Degree</th><th>House</th><th>Nakshatra (Lord)</th><th>State</th>
                    </tr>
                </thead>
                <tbody>{"".join(planet_rows_html)}</tbody>
            </table>
        </section>

        {"".join(domains_html)}

        <section class="desc-banner">
            <h2>{_esc(desc.get('bannerTitle'))}</h2>
            <p>{_esc(desc.get('bannerSub'))}</p>
        </section>

        <div class="sub-grid">
            <div class="rule-card badge-paap">
                <h4>{_esc(desc.get('generalTwoMaleficsHeading'))}</h4>
                <p>{_esc(desc.get('generalTwoMalefics'))}</p>
            </div>
            <div class="rule-card badge-shubh">
                <h4>{_esc(desc.get('generalTwoBeneficsHeading'))}</h4>
                <p>{_esc(desc.get('generalTwoBenefics'))}</p>
            </div>
        </div>

        {conj_section}
        {kartari_section}
        {surround_section}

        <section class="panel-card">
            <h3 class="panel-title">D. {_esc(tbl_hdrs.get('title', '12-House Summary'))}</h3>
            <table class="vedic-table">
                <thead>
                    <tr>
                        <th>{_esc(tbl_hdrs.get('colHouse', 'House'))}</th>
                        <th>{_esc(tbl_hdrs.get('colLord', 'Lord'))}</th>
                        <th>{_esc(tbl_hdrs.get('colPlanets', 'Planets & Aspects'))}</th>
                        <th>{_esc(tbl_hdrs.get('colNature', 'Details & Status'))}</th>
                    </tr>
                </thead>
                <tbody>{"".join(summary_rows)}</tbody>
            </table>
        </section>
    """


def build_expert_section_html(report: Dict[str, Any]) -> str:
    """Build embeddable HTML fragment for the AI Life Report inside Custom PDF."""
    return _render_expert_inner_markup(report)


def build_expert_a4_html(report: Dict[str, Any], for_playwright_pdf: bool = False) -> str:
    """Build complete self-contained A4-sized royal antique-gold HTML for the Expert Report."""
    lang = (report.get("language") or "as").strip().lower()
    p = report.get("profile") or {}
    astro_credit = (report.get("astroCredit") or "").strip()

    body_font_pt = "11.5pt" if lang == "hi" else ("10.2pt" if lang == "en" else "10.8pt")
    screen_font_px = "18px" if lang == "hi" else ("15.5px" if lang == "en" else "16.5px")

    local_fonts = _local_font_faces_css() if for_playwright_pdf else ""
    google_fonts_link = (
        ""
        if for_playwright_pdf
        else '<link rel="preconnect" href="https://fonts.googleapis.com">\n'
        '<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>\n'
        '<link href="https://fonts.googleapis.com/css2?family=Inter:wght@400;600;700;800&family=Noto+Sans+Bengali:wght@400;600;700;800&family=Noto+Sans+Devanagari:wght@400;600;700;800&family=Noto+Serif:wght@600;700&display=swap" rel="stylesheet">'
    )

    toolbar_labels = {
        "as": {"badge": "A4 Print-Ready HTML Report", "print": "🖨️ Print A4 / Save PDF"},
        "bn": {"badge": "A4 প্রিন্ট-রেডি HTML রিপোর্ট", "print": "🖨️ A4 প্রিন্ট / PDF সেভ"},
        "hi": {"badge": "A4 प्रिंट-रेडी HTML रिपोर्ट", "print": "🖨️ A4 प्रिंट / PDF सेव"},
        "en": {"badge": "A4 Print-Ready HTML Report", "print": "🖨️ Print A4 / Save PDF"},
    }.get(lang, {"badge": "A4 Print-Ready HTML Report", "print": "🖨️ Print A4 / Save PDF"})

    inner_markup = _render_expert_inner_markup(report)

    credit_html = (
        f'<aside class="astro-credit-strip">{_esc(astro_credit)}</aside>'
        if astro_credit
        else ""
    )
    sheet_left_pad = "24px" if astro_credit else "12mm"
    toolbar_html = (
        ""
        if for_playwright_pdf
        else f"""
    <div class="a4-toolbar no-print">
        <span class="a4-toolbar-badge">📄 {_esc(toolbar_labels['badge'])}</span>
        <button type="button" class="a4-toolbar-btn" onclick="window.print()">{_esc(toolbar_labels['print'])}</button>
    </div>"""
    )

    protection_script = (
        ""
        if for_playwright_pdf
        else """
    <script>
        (function() {
            function blockEvent(e) { e.preventDefault(); return false; }
            ["contextmenu", "copy", "cut", "selectstart", "dragstart"].forEach(function(ev) {
                document.addEventListener(ev, blockEvent, true);
            });
            document.addEventListener("keydown", function(e) {
                var k = (e.key || "").toLowerCase();
                if ((e.ctrlKey || e.metaKey) && ["a", "c", "x", "s", "u"].indexOf(k) !== -1) {
                    e.preventDefault();
                    return false;
                }
            }, true);
        })();
    </script>"""
    )

    return f"""<!DOCTYPE html>
<html lang="{_esc(lang)}">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>{_esc(report.get('reportTitle'))} — {_esc(p.get('name'))} (A4)</title>
    {google_fonts_link}
    <style>
        {local_fonts}
        :root {{
            --gold-bg: #f8e6b8;
            --gold-grad: linear-gradient(135deg, #f8e6b8 0%, #f1d48a 52%, #e6bc5a 100%);
            --maroon: #5d0b03;
            --espresso: #1f1400;
            --ink: #1a1105;
            --border-gold: #c69a3c;
            --surface: #fffdf7;
            --surface-soft: #fdf6e3;
        }}
        * {{
            box-sizing: border-box;
            -webkit-print-color-adjust: exact !important;
            print-color-adjust: exact !important;
        }}
        @page {{
            size: A4 portrait;
            margin: 12mm 12mm 12mm 16mm;
        }}
        body {{
            margin: 0;
            padding: 0;
            background: {"#ffffff" if for_playwright_pdf else "#e7dec9"};
            color: var(--ink);
            font-family: 'Noto Sans Bengali', 'Nirmala UI Local', 'Noto Sans Devanagari', 'Nirmala UI', 'Inter', sans-serif;
            font-size: {body_font_pt if for_playwright_pdf else screen_font_px};
            line-height: 1.62;
        }}
        .no-copy-zone {{
            user-select: none;
            -webkit-user-select: none;
            -moz-user-select: none;
            -webkit-touch-callout: none;
        }}
        .a4-toolbar {{
            position: sticky;
            top: 0;
            z-index: 100;
            background: #140e06;
            color: #f8e6b8;
            border-bottom: 2px solid #d4a644;
            padding: 10px 18px;
            display: flex;
            align-items: center;
            justify-content: space-between;
            gap: 12px;
            flex-wrap: wrap;
        }}
        .a4-toolbar-badge {{
            font-weight: 800;
            font-size: 0.92rem;
        }}
        .a4-toolbar-btn {{
            min-height: 42px;
            padding: 8px 18px;
            border-radius: 8px;
            border: 1px solid #d4a644;
            background: linear-gradient(135deg, #d4a644, #a87b22);
            color: #1c1000;
            font-weight: 800;
            font-size: 0.9rem;
            cursor: pointer;
        }}
        .a4-sheet {{
            width: {"100%" if for_playwright_pdf else "min(210mm, 100%)"};
            min-height: {"auto" if for_playwright_pdf else "297mm"};
            margin: {"0" if for_playwright_pdf else "18px auto"};
            padding: {"0 4mm 0 " + ("7mm" if astro_credit else "0") if for_playwright_pdf else "14mm 12mm 14mm 16mm"};
            background: #ffffff;
            box-shadow: {"none" if for_playwright_pdf else "0 10px 34px rgba(0, 0, 0, 0.18)"};
            position: relative;
        }}
        .astro-credit-strip {{
            position: fixed;
            left: {"1.5mm" if for_playwright_pdf else "3px"};
            top: 50%;
            transform: translateY(-50%) rotate(180deg);
            writing-mode: vertical-rl;
            text-orientation: mixed;
            font-size: 8pt;
            font-weight: 700;
            color: #5d0b03;
            background: rgba(248, 230, 184, 0.78);
            border: 1px solid #d4a644;
            padding: 8px 3px;
            border-radius: 4px;
            letter-spacing: 0.3px;
            white-space: nowrap;
            z-index: 50;
        }}
        .royal-header {{
            background: var(--gold-bg);
            background: var(--gold-grad);
            border: 2px solid var(--border-gold);
            border-radius: 12px;
            padding: 16px 20px;
            margin-bottom: 16px;
        }}
        .royal-title {{
            margin: 0 0 6px 0;
            color: var(--maroon);
            font-family: 'Noto Serif', 'Noto Sans Bengali', 'Nirmala UI Local', 'Noto Sans Devanagari', serif;
            font-size: 1.48em;
            font-weight: 800;
            line-height: 1.28;
        }}
        .royal-sub {{
            margin: 0;
            color: var(--espresso);
            font-weight: 700;
            font-size: 0.96em;
        }}
        .birth-grid {{
            display: grid;
            grid-template-columns: repeat(3, minmax(0, 1fr));
            gap: 8px;
            margin-top: 12px;
            padding-top: 10px;
            border-top: 1.2px solid rgba(93, 11, 3, 0.22);
        }}
        .birth-pill {{
            background: rgba(255, 253, 245, 0.9);
            border: 1px solid #d4aa4c;
            border-radius: 8px;
            padding: 6px 10px;
            font-size: 0.85em;
            color: var(--espresso);
            font-weight: 700;
        }}
        .birth-pill small {{
            display: block;
            color: var(--maroon);
            font-weight: 800;
            font-size: 0.78em;
            text-transform: uppercase;
        }}
        .panel-card {{
            background: var(--surface);
            border: 1.5px solid #dfc17d;
            border-radius: 10px;
            padding: 12px 14px;
            margin-bottom: 14px;
        }}
        .panel-title {{
            margin: 0 0 8px 0;
            color: var(--maroon);
            font-size: 1.08em;
            font-weight: 800;
            border-bottom: 1.5px solid #f0d797;
            padding-bottom: 4px;
            break-after: avoid;
            page-break-after: avoid;
        }}
        .vedic-table {{
            width: 100%;
            border-collapse: collapse;
            font-size: 0.84em;
        }}
        .vedic-table th {{
            background: #f8e6b8;
            color: var(--maroon);
            font-weight: 800;
            text-align: left;
            padding: 6px 8px;
            border: 1px solid #d6b25e;
        }}
        .vedic-table td {{
            padding: 6px 8px;
            border: 1px solid #ead8aa;
            font-weight: 600;
            vertical-align: top;
        }}
        .vedic-table tr {{
            break-inside: avoid;
            page-break-inside: avoid;
        }}
        .vedic-table tr:nth-child(even) td {{
            background: #fff9ec;
        }}
        .domain-card {{
            background: var(--surface);
            border: 1.5px solid #dbba6d;
            border-radius: 10px;
            overflow: hidden;
            margin-bottom: 14px;
        }}
        .domain-head {{
            background: var(--gold-bg);
            background: linear-gradient(135deg, #f8e6b8, #efce7d);
            padding: 10px 14px;
            border-bottom: 1.5px solid #cfa345;
            display: flex;
            align-items: center;
            justify-content: space-between;
            gap: 10px;
            flex-wrap: wrap;
            break-inside: avoid;
            page-break-inside: avoid;
            break-after: avoid;
            page-break-after: avoid;
        }}
        .domain-head h2 {{
            margin: 0;
            color: var(--maroon);
            font-size: 1.12em;
            font-weight: 800;
        }}
        .domain-score-box {{
            display: flex;
            align-items: center;
            gap: 8px;
        }}
        .tier-badge {{
            background: var(--maroon);
            color: #fff6de;
            padding: 3px 10px;
            border-radius: 999px;
            font-size: 0.8em;
            font-weight: 800;
        }}
        .score-num {{
            font-size: 0.96em;
            font-weight: 900;
            color: var(--espresso);
        }}
        .score-bar-track {{
            height: 7px;
            background: #efe3c6;
            width: 100%;
        }}
        .score-bar-fill {{
            height: 100%;
        }}
        .domain-body {{
            padding: 12px 15px;
        }}
        .domain-para {{
            margin: 0 0 9px 0;
            font-weight: 600;
            text-align: justify;
            break-inside: avoid;
            page-break-inside: avoid;
        }}
        .remedy-box {{
            margin-top: 10px;
            padding: 9px 12px;
            background: #fef8e4;
            border-left: 4px solid #c6922c;
            border-radius: 6px;
            font-weight: 700;
            color: #3f2800;
            break-inside: avoid;
            page-break-inside: avoid;
        }}
        .desc-banner {{
            background: var(--gold-bg);
            background: var(--gold-grad);
            border: 1.5px solid var(--border-gold);
            border-radius: 10px;
            padding: 12px 16px;
            margin: 16px 0 12px 0;
            break-inside: avoid;
            page-break-inside: avoid;
        }}
        .desc-banner h2 {{
            margin: 0 0 4px 0;
            color: var(--maroon);
            font-size: 1.15em;
            font-weight: 800;
        }}
        .desc-banner p {{
            margin: 0;
            color: var(--espresso);
            font-weight: 700;
            font-size: 0.92em;
        }}
        .sub-grid {{
            display: grid;
            grid-template-columns: repeat(2, minmax(0, 1fr));
            gap: 10px;
            margin-bottom: 10px;
        }}
        .rule-card {{
            background: var(--surface-soft);
            border: 1.2px solid #dec079;
            border-radius: 8px;
            padding: 10px 12px;
            break-inside: avoid;
            page-break-inside: avoid;
        }}
        .rule-card h4 {{
            margin: 0 0 4px 0;
            color: var(--maroon);
            font-weight: 800;
            font-size: 0.96em;
        }}
        .rule-card p {{
            margin: 0;
            font-weight: 600;
            font-size: 0.9em;
        }}
        .badge-shubh {{ border-left: 4px solid #1b7a3d; }}
        .badge-paap {{ border-left: 4px solid #b3261e; }}
        .badge-mixed {{ border-left: 4px solid #d48806; }}
        @media (max-width: 640px) {{
            .a4-sheet {{
                padding: 12px 10px 14px {sheet_left_pad};
                margin: 0;
            }}
            .birth-grid, .sub-grid {{
                grid-template-columns: 1fr;
            }}
        }}
        @media print {{
            body {{
                background: #ffffff !important;
                font-size: {body_font_pt} !important;
            }}
            .no-print, .a4-toolbar {{
                display: none !important;
            }}
            .a4-sheet {{
                width: 100% !important;
                margin: 0 !important;
                padding: 0 0 0 {"7mm" if astro_credit else "0"} !important;
                box-shadow: none !important;
            }}
            .astro-credit-strip {{
                position: fixed !important;
                left: 1mm !important;
                font-size: 8pt !important;
            }}
        }}
    </style>
</head>
<body class="no-copy-zone">
    {toolbar_html}
    {credit_html}
    <main class="a4-sheet">
        {inner_markup}
    </main>
    {protection_script}
</body>
</html>
"""
