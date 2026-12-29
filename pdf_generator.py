"""
ধ্ৰুৱতৰা AI - পিডিএফ ৰিপৰ্ট জেনেৰেটৰ
PDF Report Generator: Generates professional Assamese astrology PDF reports
using Playwright (Chromium) for perfect Assamese/Bengali text rendering.
Uses subprocess isolation to avoid threading conflicts with Flask.
"""

import io
import os
import json
import subprocess
import tempfile
import sys
import unicodedata
from datetime import datetime, timedelta
import base64

# ─── Colors (High-Contrast Royal Print Palette) ─────────────────
ORANGE = '#D84315'
DEEP_BLUE = '#0F1B66'
DARK_GREY = '#0F172A'
INK_BLACK = '#0A0D14'
HEADER_NAVY = '#091147'
ACCENT_CRIMSON = '#9A1B0C'
SLATE_INK = '#1E293B'
LIGHT_BG = '#FFF8EE'
WHITE = '#FFFFFF'
RED = '#B71C1C'
GREEN = '#14532D'

# ─── Ganesh Image Helper ────────────────────────────────────────
_GANESH_BASE64 = None

def _get_ganesh_base64():
    """Load Ganesh image from static/images and return base64 data URI."""
    global _GANESH_BASE64
    if _GANESH_BASE64 is not None:
        return _GANESH_BASE64
    # Try multiple possible paths
    possible_paths = [
        os.path.join(os.path.dirname(os.path.abspath(__file__)), 'static', 'images', 'Ganesh_Image_Dhrubatara.png'),
        os.path.join(os.path.dirname(os.path.abspath(__file__)), 'Image', 'Ganesh_Image_Dhrubatara.png'),
    ]
    for img_path in possible_paths:
        if os.path.exists(img_path):
            with open(img_path, 'rb') as f:
                data = f.read()
            ext = os.path.splitext(img_path)[1].lower()
            mime = 'image/png' if ext == '.png' else 'image/jpeg'
            _GANESH_BASE64 = f'data:{mime};base64,{base64.b64encode(data).decode()}'
            return _GANESH_BASE64
    return None

# ─── SVG Kundli Chart Generator (Bengali Default / North Indian Diamond) ───

def _get_chart_ascendant_idx(chart_dict: dict, fallback_idx: int = 0) -> int:
    """Resolve a chart's own Lagna rashi index (0-11) from its 'লং' entry."""
    if isinstance(chart_dict, dict):
        for r_idx, p_list in chart_dict.items():
            if isinstance(p_list, (list, tuple)) and "লং" in p_list:
                try:
                    return int(r_idx) % 12
                except (ValueError, TypeError):
                    pass
    return fallback_idx


def _svg_chart(chart_data: dict, size: int = 400, title: str = "", show_rasi_names: bool = True, lang: str = "as", style: str = "bengali", asc_idx: int = 0) -> str:
    """Generate a fallback SVG kundli chart in Bengali (East Indian) or North Indian Diamond style."""
    from prediction_i18n import (
        get_panchanga_names_i18n, get_kundli_planet_short_i18n, get_kundli_rashi_number_i18n
    )
    pnames = get_panchanga_names_i18n(lang)
    rasi_names = pnames['RASHI_NAMES']
    norm_style = "north" if str(style or "").strip().lower() in ("north", "north_indian", "north_traditional", "diamond") else "bengali"
    chart_asc = _get_chart_ascendant_idx(chart_data, asc_idx)

    if lang == 'hi':
        font_family = "Nirmala UI, Mangal, Noto Sans Devanagari, Lohit Devanagari, sans-serif"
    elif lang == 'bn':
        font_family = "Noto Sans Bengali, SiyamRupali, Kalpurush, sans-serif"
    elif lang == 'en':
        font_family = "Noto Sans, Arial, Helvetica, sans-serif"
    else:
        font_family = "Noto Sans Bengali, Kalpurush, Nirmala UI, sans-serif"

    def _loc_planet(p):
        return get_kundli_planet_short_i18n(p, lang)

    S = size
    svg = f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {S} {S}" width="{S}" height="{S}">'

    if norm_style == "north":
        M = S * 0.04
        W = S - 2 * M
        svg += f'<rect x="{M}" y="{M}" width="{W}" height="{W}" fill="#FFFDF9" stroke="#1E293B" stroke-width="2.4"/>'
        svg += f'<polygon points="{M+0.5*W},{M} {M+0.75*W},{M+0.25*W} {M+0.5*W},{M+0.5*W} {M+0.25*W},{M+0.25*W}" fill="#FFF4E0"/>'
        svg += f'<line x1="{M}" y1="{M}" x2="{M+W}" y2="{M+W}" stroke="#1E293B" stroke-width="2"/>'
        svg += f'<line x1="{M+W}" y1="{M}" x2="{M}" y2="{M+W}" stroke="#1E293B" stroke-width="2"/>'
        svg += f'<line x1="{M+0.5*W}" y1="{M}" x2="{M+W}" y2="{M+0.5*W}" stroke="#1E293B" stroke-width="2"/>'
        svg += f'<line x1="{M+W}" y1="{M+0.5*W}" x2="{M+0.5*W}" y2="{M+W}" stroke="#1E293B" stroke-width="2"/>'
        svg += f'<line x1="{M+0.5*W}" y1="{M+W}" x2="{M}" y2="{M+0.5*W}" stroke="#1E293B" stroke-width="2"/>'
        svg += f'<line x1="{M}" y1="{M+0.5*W}" x2="{M+0.5*W}" y2="{M}" stroke="#1E293B" stroke-width="2"/>'
        house_layout = [
            ((0.50, 0.42), (0.50, 0.22), False),
            ((0.25, 0.18), (0.25, 0.08), True),
            ((0.19, 0.25), (0.085, 0.25), True),
            ((0.42, 0.50), (0.22, 0.50), False),
            ((0.19, 0.75), (0.085, 0.75), True),
            ((0.25, 0.82), (0.25, 0.92), True),
            ((0.50, 0.58), (0.50, 0.78), False),
            ((0.75, 0.82), (0.75, 0.92), True),
            ((0.81, 0.75), (0.915, 0.75), True),
            ((0.58, 0.50), (0.78, 0.50), False),
            ((0.81, 0.25), (0.915, 0.25), True),
            ((0.75, 0.18), (0.75, 0.08), True),
        ]
        for hi, ((nx, ny), (px, py), is_tri) in enumerate(house_layout):
            ri = (chart_asc + hi) % 12
            rnum = get_kundli_rashi_number_i18n(ri, lang)
            r_col = "#FF6600" if hi == 0 else "#C62828"
            n_fs = S * (0.036 if not is_tri else 0.030)
            svg += f'<text x="{M + nx*W}" y="{M + ny*W + n_fs*0.35}" text-anchor="middle" font-size="{n_fs}" fill="{r_col}" font-weight="800" font-family="{font_family}">{rnum}</text>'
            pls = [_loc_planet(p) for p in chart_data.get(ri, [])]
            if pls:
                txt = " ".join(pls) if is_tri and len(pls) <= 3 else "  ".join(pls)
                p_fs = S * (0.042 if not is_tri else 0.034)
                if len(pls) > 3:
                    mid = (len(pls) + 1) // 2
                    svg += f'<text x="{M + px*W}" y="{M + py*W - p_fs*0.2}" text-anchor="middle" font-size="{p_fs}" fill="#0F1B66" font-weight="800" font-family="{font_family}">{" ".join(pls[:mid])}</text>'
                    svg += f'<text x="{M + px*W}" y="{M + py*W + p_fs*0.95}" text-anchor="middle" font-size="{p_fs}" fill="#0F1B66" font-weight="800" font-family="{font_family}">{" ".join(pls[mid:])}</text>'
                else:
                    svg += f'<text x="{M + px*W}" y="{M + py*W + p_fs*0.35}" text-anchor="middle" font-size="{p_fs}" fill="#0F1B66" font-weight="800" font-family="{font_family}">{txt}</text>'
    else:
        M = S * 0.04
        W = S - 2 * M
        cell = W / 3.0
        svg += f'<rect x="{M}" y="{M}" width="{W}" height="{W}" fill="#FFFDF9" stroke="#1E293B" stroke-width="2.4"/>'
        for k in (1, 2):
            svg += f'<line x1="{M + k*cell}" y1="{M}" x2="{M + k*cell}" y2="{M + W}" stroke="#1E293B" stroke-width="1.8"/>'
            svg += f'<line x1="{M}" y1="{M + k*cell}" x2="{M + W}" y2="{M + k*cell}" stroke="#1E293B" stroke-width="1.8"/>'
        svg += f'<line x1="{M}" y1="{M}" x2="{M + cell}" y2="{M + cell}" stroke="#1E293B" stroke-width="1.8"/>'
        svg += f'<line x1="{M + W}" y1="{M}" x2="{M + 2*cell}" y2="{M + cell}" stroke="#1E293B" stroke-width="1.8"/>'
        svg += f'<line x1="{M}" y1="{M + W}" x2="{M + cell}" y2="{M + 2*cell}" stroke="#1E293B" stroke-width="1.8"/>'
        svg += f'<line x1="{M + W}" y1="{M + W}" x2="{M + 2*cell}" y2="{M + 2*cell}" stroke="#1E293B" stroke-width="1.8"/>'
        houses = [
            (1.50, 0.50), (0.67, 0.30), (0.30, 0.67),
            (0.50, 1.50), (0.30, 2.33), (0.67, 2.70),
            (1.50, 2.50), (2.33, 2.70), (2.70, 2.33),
            (2.50, 1.50), (2.70, 0.67), (2.33, 0.30),
        ]
        for ri, (hx, hy) in enumerate(houses):
            pls = [_loc_planet(p) for p in chart_data.get(ri, [])]
            if pls:
                p_fs = S * 0.044
                svg += f'<text x="{M + hx*cell}" y="{M + hy*cell + p_fs*0.35}" text-anchor="middle" font-size="{p_fs}" fill="#0F1B66" font-weight="800" font-family="{font_family}">{" ".join(pls)}</text>'

    if title:
        svg += f'<text x="{S/2}" y="{S - 4}" text-anchor="middle" font-size="{S*0.031}" fill="#C84700" font-weight="800" font-family="{font_family}">{title}</text>'
    svg += '</svg>'
    return svg

# ─── HTML Template ──────────────────────────────────────────────

def get_shani_sare_sati_data(moon_rasi: str, planets_data: list = None, user_dob: str = "", max_age: float = 100.0, lang: str = "as") -> list:
    """Return exact Saturn Sade Sati / Dhaiya periods strictly from `sade_sati.json`."""
    from sade_sati_engine import get_sade_sati_events
    return get_sade_sati_events(moon_rasi=moon_rasi, user_dob=user_dob, lang=lang)


def _render_shani_sare_sati_html(moon_rasi: str, planets_data: list = None, user_dob: str = "", max_age: float = 100.0, lang: str = "as") -> str:
    """Render stylish, accurate table-wise Sade Sati & Dhaiya HTML from `sade_sati.json`."""
    from sade_sati_engine import get_sade_sati_report, render_sade_sati_html
    report = get_sade_sati_report(moon_rasi=moon_rasi, user_dob=user_dob, lang=lang)
    return render_sade_sati_html(report, mode="pdf")






def _build_html(
    user_name: str, user_dob: str, user_tob: str, user_place: str,
    planets_data: list, panchanga: dict, dosha_results: list,
    yoga_results: list, dasa_data: list, ai_interpretation: str = "",
    all_vargas: dict = None, tripap_data: dict = None,
    tripap_ages: list = None, asc_rasi: str = "",
    all_dasha_predictions: list = None,
    sannari_html: str = "",
    navatara_html: str = "",
    nakshatra_phala_html: str = "",
    lagna_phala_html: str = "",
    rashi_phala_html: str = "",
    graha_bichar_html: str = "",
    antardasha_phala_html: str = "",
    dwadash_html: str = "",
    vimsottari_summary: str = "",
    selected_sections: list = None,
    lagna_lord: str = "",
    moon_rashi_lord: str = "",
    moon_rasi: str = "",
    gender: str = "male",
    astrologer_profile: dict = None,
    patrika_text: str = "",
    pratyantar_dasha_html: str = "",
    graha_maitri_html: str = "",
    kartari_html: str = "",
    ashtakavarga_html: str = "",
    prastara_ashtakavarga_html: str = "",
    ratna_html: str = "",
    your_nature_html: str = "",
    your_characteristics_html: str = "",
    lang: str = "as",
    lat: float = None,
    lon: float = None,
    tz_offset: float = 5.5,
    chart_style: str = "bengali",
    ai_life_report_html: str = ""
) -> str:
    """Build complete HTML for the PDF report.
    selected_sections: list of section keys to include. If None, include all.
    lang: language code ('as', 'bn', 'hi', 'en')
    chart_style: 'bengali' (default) or 'north' (North Indian Diamond)
    """
    chart_style = "north" if str(chart_style or "").strip().lower() in ("north", "north_indian", "north_traditional", "diamond") else "bengali"
    from prediction_i18n import get_panchanga_labels_i18n, get_panchanga_names_i18n
    from translations import get_text

    plabels = get_panchanga_labels_i18n(lang)
    pnames = get_panchanga_names_i18n(lang)
    t = lambda k: get_text(k, lang)  # shorthand for PDF i18n

    # Convert DOB from YYYY-MM-DD to DD-MM-YYYY format
    def _format_dob(dob_str):
        """Convert YYYY-MM-DD to DD-MM-YYYY"""
        if not dob_str or len(dob_str) < 10:
            return dob_str
        try:
            parts = dob_str.split('-')
            if len(parts) == 3:
                return f"{parts[2]}-{parts[1]}-{parts[0]}"
        except Exception:
            pass
        return dob_str
    
    # Format the DOB for use throughout the HTML
    user_dob_formatted = _format_dob(user_dob)
    
    # Helper: check if a section should be included
    def _include(key):
        if selected_sections is None:
            return True
        return key in selected_sections

    rasi_names = pnames['RASHI_NAMES']
    varga_names = {
        "D1": get_text('varga_d1', lang), "D2": get_text('varga_d2', lang),
        "D3": get_text('varga_d3', lang), "D4": get_text('varga_d4', lang),
        "D7": get_text('varga_d7', lang), "D9": get_text('varga_d9', lang),
        "D10": get_text('varga_d10', lang), "D12": get_text('varga_d12', lang),
        "D16": get_text('varga_d16', lang), "D20": get_text('varga_d20', lang),
        "D24": get_text('varga_d24', lang), "D27": get_text('varga_d27', lang),
        "D30": get_text('varga_d30', lang), "D40": get_text('varga_d40', lang),
        "D45": get_text('varga_d45', lang), "D60": get_text('varga_d60', lang)
    }

    # ── Planet Table Rows ──
    from prediction_i18n import (
        get_kundli_rashi_name_i18n, get_nakshatra_name_i18n, get_planet_name_i18n,
    )
    from app import get_eng_planet
    planet_rows = ""
    for p in planets_data:
        # Get planet name in target language
        # name_en (English) is the language-neutral key for get_planet_name_i18n
        p_eng = p.get('name_en', '')
        if p_eng:
            p_name = get_planet_name_i18n(p_eng, lang)
        else:
            # No English name (e.g., for Lagna); just use name_asm or name as-is
            p_name = p.get('name_asm', '') or p.get('name', '')

        # Get rashi name in target language
        # Prefer rasi_idx (numeric, language-agnostic); fall back to rashi (already in user's lang)
        if 'rasi_idx' in p:
            p_rasi = get_kundli_rashi_name_i18n(p['rasi_idx'], lang)
        else:
            p_rasi = p.get('rasi', '')

        # Get nakshatra name in target language
        if 'nak_idx' in p:
            p_nak = get_nakshatra_name_i18n(p['nak_idx'], lang)
        else:
            p_nak = p.get('nakshatra', '')

        # Get nakshatra lord in target language
        # lord field is in user's lang from get_nakshatra_details
        # If for some reason it's in another lang, convert via English
        lord_val = p.get('lord', '')
        if lord_val:
            lord_eng = get_eng_planet(lord_val)
            p_lord = get_planet_name_i18n(lord_eng, lang)
        else:
            p_lord = ''

        p_state = p.get('state', '—') or '—'
        for own_lbl in ('স্বগৃহী', 'স্বগৃ্হী', 'स्वगृही', 'Own Sign'):
            if own_lbl in p_state:
                p_state = p_state.replace(own_lbl, f'<span class="state-own-tag">{own_lbl}</span>')
                break

        planet_rows += f"""
        <tr class="prow-{p_eng.lower()}">
            <td><b>{p_name}</b></td>
            <td>{p_rasi}</td>
            <td>{p['degree']}°</td>
            <td>{p_nak}</td>
            <td>{p_lord}</td>
            <td class="state-cell">{p_state}</td>
        </tr>"""

    # ── Panchanga Items ──
    pada_label = get_text('panchanga_pada', lang)
    panchanga_items = [
        (plabels['tithi'], panchanga.get('tithi', {}).get('name', '—'), panchanga.get('paksha', '')),
        (plabels['nakshatra'], panchanga.get('nakshatra', {}).get('name', '—'), f"{pada_label}: {panchanga.get('nakshatra', {}).get('pada', '—')}"),
        (get_text('panch_nakshatra_yoga', lang), panchanga.get('yoga', {}).get('name', '—'), ''),
        (get_text('panch_rashi_yoga', lang), panchanga.get('rashi_yoga', '—'), ''),
        (plabels['karana'], panchanga.get('karana', {}).get('name', '—'), ''),
        (plabels['vaar'], panchanga.get('vaar', {}).get('name', '—'), ''),
        (plabels['ritu'], panchanga.get('ritu', {}).get('name', '—'), ''),
        (plabels['masa'], panchanga.get('masa', {}).get('name', '—'), ''),
        (plabels['ayan'], f"{panchanga.get('ayanamsa', '—')}°", get_text('panchanga_lahiri', lang)),
        (plabels['sunrise'], panchanga.get('sunrise', '—'), ''),
        (plabels['sunset'], panchanga.get('sunset', '—'), ''),
        (get_text('panchanga_rahu_kalam', lang), panchanga.get('rahu_kalam', '—'), ''),
        (get_text('panchanga_yama_gandam', lang), panchanga.get('yama_gandam', '—'), ''),
        (get_text('panchanga_gulika', lang), panchanga.get('gulika_kalam', '—'), ''),
        (get_text('panchanga_abhijit', lang), panchanga.get('abhijit_muhurta', '—'), ''),
        (get_text('panchanga_yama_kaal', lang), panchanga.get('yama_kaal', '—'), ''),
        (get_text('panchanga_kaal_bela', lang), panchanga.get('kaal_bela', '—'), ''),
        (get_text('panchanga_bara_bela', lang), panchanga.get('bara_bela', '—'), ''),
        (get_text('panchanga_divaman', lang), panchanga.get('divaman', '—'), ''),
        (get_text('panchanga_ratriman', lang), panchanga.get('ratriman', '—'), ''),
        (get_text('panchanga_jata_danda', lang), panchanga.get('jata_danda', '—'), ''),
        (get_text('panchanga_varna', lang), panchanga.get('varna', '—'), ''),
        (get_text('panchanga_gana', lang), panchanga.get('gana', '—'), ''),
        (get_text('panchanga_yoni', lang), panchanga.get('yoni', '—'), ''),
        (get_text('panchanga_nadi', lang), panchanga.get('nadi', '—'), ''),
    ]
    panchanga_html = ""
    for label, value, sub in panchanga_items:
        sub_html = f'<div class="p-sub">{sub}</div>' if sub else ''
        panchanga_html += f"""
        <div class="p-item">
            <div class="p-label">{label}</div>
            <div class="p-value">{value}</div>
            {sub_html}
        </div>"""

    # ── Dosha Cards ──
    dosha_html = ""
    for d in dosha_results:
        info = d.get('info', {})
        icon = info.get('icon', '•')
        name = info.get('name', d.get('key', ''))
        if d.get('present'):
            sev = d.get('severity_text', t('pdf_dosha_present'))
            sev_class = 'high' if d.get('severity', 0) >= 3 else ('medium' if d.get('severity', 0) >= 2 else 'low')
            desc = info.get('description', '')
            reasons_html = f'<div style="font-size:8.5pt;font-weight:600;color:#9b1c1c;margin:2px 0;">{" • ".join(d["reasons"])}</div>' if d.get('reasons') else ''
            remedies_html = ""
            if info.get('remedies'):
                remedies_html = '<ul>' + ''.join(f'<li>{r}</li>' for r in info['remedies'][:3]) + '</ul>'
            dosha_html += f"""
            <div class="dosha-card">
                <div class="d-icon">{icon}</div>
                <div class="d-content">
                    <div><span class="d-name">{name}</span><span class="d-severity {sev_class}">{sev}</span></div>
                    {reasons_html}
                    <div class="d-desc">{desc}</div>
                    {remedies_html}
                </div>
            </div>"""
        else:
            cancel_html = f'<div style="font-size:8pt;font-weight:600;color:#1b5e20;margin-top:2px;">{" • ".join(d["cancellation_reasons"])}</div>' if d.get('cancelled') and d.get('cancellation_reasons') else ''
            dosha_html += f"""
            <div class="dosha-card safe">
                <div class="d-icon">{icon}</div>
                <div class="d-content">
                    <div><span class="d-name">{name}</span><span class="d-severity low">{t('pdf_dosha_absent')}</span></div>
                    {cancel_html}
                </div>
            </div>"""

    # ── Yoga Cards ──
    yoga_html = ""
    if yoga_results:
        for y in yoga_results:
            yoga_html += f"""
            <div class="yoga-card">
                <div class="y-icon">{y.get('icon', '')}</div>
                <div class="y-content">
                    <div><span class="y-name">{y.get('name', '')}</span><span class="y-category">{y.get('category', '')}</span></div>
                    <div class="y-desc">{y.get('description', '')}</div>
                    <div class="y-effect"><b>{t('pdf_yoga_effect')}:</b> {y.get('effect', '')}</div>
                </div>
            </div>"""
    else:
        yoga_html = f'<div class="empty-msg">{t("pdf_yoga_none")}</div>'

    # ── Dasha Summary ──
    # Use localized *_display fields for planet names in the user's language
    dasha_rows = ""
    for md in dasa_data[:5]:
        maha_display = md.get('md_lord_display') or md.get('md_lord', '')
        ad_names_list = []
        for ad in md.get('sub_dasas', [])[:3]:
            ad_names_list.append(ad.get('ad_lord_display') or ad.get('ad_lord', ''))
        ad_names = ', '.join(ad_names_list)
        dasha_rows += f"""
        <tr>
            <td>{maha_display}</td>
            <td>{md['start']}</td>
            <td>{md['end']}</td>
            <td>{ad_names}</td>
        </tr>"""

    # ── Full Dasha (All Mahadasa + Antardasa with predictions) ──
    # Use localized *_display fields for planet names in the user's language
    full_dasha_html = ""
    for md in dasa_data:
        maha_display = md.get('md_lord_display') or md.get('md_lord', '')
        ad_rows = ""
        for ad in md.get('sub_dasas', []):
            ad_display = ad.get('ad_lord_display') or ad.get('ad_lord', '')
            ad_rows += f"""
            <tr>
                <td>{ad_display}</td>
                <td>{ad['start']}</td>
                <td>{ad['end']}</td>
            </tr>"""
        full_dasha_html += f"""
        <div class="md-block">
            <div class="md-title">★ {maha_display} ({md['start']} → {md['end']}) — {md.get('years', '')} {t('pdf_dasha_years')}</div>
            <table class="small-table">
                <thead><tr><th>{t('pdf_dasha_antardasha')}</th><th>{t('pdf_dasha_start')}</th><th>{t('pdf_dasha_end')}</th></tr></thead>
                <tbody>{ad_rows}</tbody>
            </table>
        </div>"""

    # ── All Dasha Predictions (81 combinations) ──
    # Get language-specific dasha terms
    from prediction_i18n import PLANET_NAMES_I18N
    # Use translation keys for Mahadasha and Antardasha labels
    maha_dasha_label = t('pdf_dasha_mahadasha')
    antar_dasha_label = t('pdf_dasha_antardasha')

    dasha_predictions_html = ""
    if all_dasha_predictions:
        for dp in all_dasha_predictions:
            pred_text = dp.get('prediction', '').replace('\n', '<br>')
            # Prefer pre-localized display fields, falling back to PLANET_NAMES_I18N lookup
            maha_planet_name = dp.get('maha_display') or PLANET_NAMES_I18N.get(lang, PLANET_NAMES_I18N['as']).get(dp.get('maha_eng', ''), dp.get('maha_asm', ''))
            antar_planet_name = dp.get('antar_display') or PLANET_NAMES_I18N.get(lang, PLANET_NAMES_I18N['as']).get(dp.get('antar_eng', ''), dp.get('antar_asm', ''))
            dasha_predictions_html += f"""
            <div class="dasha-pred-block">
                <div class="dp-header">★ {maha_planet_name} {maha_dasha_label} → {antar_planet_name} {antar_dasha_label} <span class="dp-dates">({dp['start']} → {dp['end']})</span></div>
                <div class="dp-body">{pred_text}</div>
            </div>"""

    # ── Divisional Charts (D1 large + D2-D60 rendered large at 4 per A4 page)
    d1_svg = ""
    rasi_names_n = [unicodedata.normalize('NFC', r) for r in rasi_names]
    asc_rasi_n = unicodedata.normalize('NFC', asc_rasi) if asc_rasi else ''
    d1_fallback_asc = rasi_names_n.index(asc_rasi_n) if asc_rasi_n in rasi_names_n else 0

    try:
        from kundli_chart import draw_kundli_chart

        def _embed_chart_png(chart_dict, fallback_asc=d1_fallback_asc, w=620, h=620, style=chart_style):
            chart_asc = _get_chart_ascendant_idx(chart_dict, fallback_asc)
            buf = draw_kundli_chart(style=style, ascendant_index=chart_asc, planet_data=chart_dict, width=w, height=h, lang=lang)
            img_bytes = buf.getvalue() if hasattr(buf, 'getvalue') else buf.read()
            b64 = base64.b64encode(img_bytes).decode('ascii')
            return f'<img src="data:image/png;base64,{b64}" alt="kundli" class="varga-chart-img"/>'

        if all_vargas and "D1" in all_vargas:
            d1_svg = _embed_chart_png(all_vargas["D1"], fallback_asc=d1_fallback_asc, w=620, h=620, style=chart_style)
    except Exception:
        if all_vargas and "D1" in all_vargas:
            d1_svg = _svg_chart(all_vargas["D1"], size=520, title="", show_rasi_names=(chart_style != "north"), lang=lang, style=chart_style, asc_idx=d1_fallback_asc)

    # Large divisional charts (D2-D60): 4 large charts (2x2 grid) per full A4 page
    varga_pages_html = ""
    varga_codes = ["D2", "D3", "D4", "D7", "D9", "D10", "D12", "D16", "D20", "D24", "D27", "D30", "D40", "D45", "D60"]
    if all_vargas:
        varga_cards = []
        draw_fn = None
        try:
            from kundli_chart import draw_kundli_chart as _dkc
            draw_fn = _dkc
        except Exception:
            draw_fn = None

        for v_code in varga_codes:
            if v_code not in all_vargas:
                continue
            vname = varga_names.get(v_code, v_code)
            v_dict = all_vargas[v_code]
            v_asc_idx = _get_chart_ascendant_idx(v_dict, d1_fallback_asc)
            if draw_fn is not None:
                try:
                    buf = draw_fn(style=chart_style, ascendant_index=v_asc_idx, planet_data=v_dict, width=640, height=640, lang=lang)
                    img_bytes = buf.getvalue() if hasattr(buf, 'getvalue') else buf.read()
                    b64 = base64.b64encode(img_bytes).decode('ascii')
                    chart_visual = f'<img src="data:image/png;base64,{b64}" alt="{v_code}" class="varga-chart-img"/>'
                except Exception:
                    chart_visual = _svg_chart(v_dict, size=500, title="", show_rasi_names=False, lang=lang, style=chart_style, asc_idx=v_asc_idx)
            else:
                chart_visual = _svg_chart(v_dict, size=500, title="", show_rasi_names=False, lang=lang, style=chart_style, asc_idx=v_asc_idx)

            varga_cards.append((v_code, f"""
                <div class="small-chart-card">
                    <div class="small-chart-title-bar">
                        <span class="sct-code">{v_code}</span>
                        <span class="sct-name">{vname}</span>
                    </div>
                    <div class="small-chart-img-wrap">
                        {chart_visual}
                    </div>
                </div>"""))

        style_badge_lbl = {
            "north": {
                "as": "উত্তৰ ভাৰতীয় ডায়মণ্ড",
                "bn": "উত্তর ভারতীয় ডায়মন্ড",
                "hi": "उत्तर भारतीय डायमंड",
                "en": "North Indian Diamond",
            },
            "bengali": {
                "as": "বঙালী আৰ্হি",
                "bn": "বাংলা শৈলী",
                "hi": "बंगाली शैली",
                "en": "Bengali Style",
            },
        }.get(chart_style, {}).get(lang, "")

        # Chunk into strictly 4 charts per A4 page
        for idx in range(0, len(varga_cards), 4):
            chunk = varga_cards[idx:idx + 4]
            c_start = chunk[0][0]
            c_end = chunk[-1][0]
            cards_inner = "".join(card_html for _, card_html in chunk)
            varga_pages_html += f"""
            <div class="varga-a4-page" style="page-break-before: always;">
                <h2 class="section-heading varga-page-heading">
                    <span>📊 {t('pdf_varga_section')} ({c_start} – {c_end})</span>
                    <span class="varga-style-pill">{style_badge_lbl}</span>
                </h2>
                <div class="charts-grid">
                    {cards_inner}
                </div>
            </div>"""

    # ── Tripap Rista (Stylish Bold Shortcut Table — Active Ages Dark Red, Others Dark Black) ──
    _TRIPAP_SHORT_I18N = {
        'as': {'ৰ': 'ৰ', 'চ': 'চ', 'ম': 'ম', 'বু': 'বু', 'বৃ': 'বৃ', 'শু': 'শু', 'শ': 'শ', 'ৰা': 'ৰা', 'কে': 'কে'},
        'bn': {'ৰ': 'র', 'চ': 'চ', 'ম': 'ম', 'বু': 'বু', 'বৃ': 'বৃ', 'শু': 'শু', 'শ': 'শ', 'ৰা': 'রা', 'কে': 'কে'},
        'hi': {'ৰ': 'र', 'চ': 'च', 'ম': 'म', 'বু': 'बु', 'বৃ': 'बृ', 'শু': 'शु', 'শ': 'श', 'ৰা': 'रा', 'কে': 'के'},
        'en': {'ৰ': 'R', 'চ': 'C', 'ম': 'M', 'বু': 'Bu', 'বৃ': 'Bri', 'শু': 'Su', 'শ': 'Sa', 'ৰা': 'Ra', 'কে': 'Ke'},
    }
    _TRIPAP_KEY_I18N = {
        'as': ("গাঢ় ৰঙা = ত্ৰিপাপ ৰিষ্ট থকা বয়স", "গাঢ় ক'লা = ত্ৰিপাপ ৰিষ্ট নথকা বয়স"),
        'bn': ("গাঢ় লাল = ত্রিপাপ রিষ্ট থাকা বয়স", "গাঢ় কালো = ত্রিপাপ রিষ্ট না থাকা বয়স"),
        'hi': ("गहरा लाल = त्रिपाप रिष्ट आयु", "गहरा काला = सामान्य आयु (रिष्ट नहीं)"),
        'en': ("Dark Red = Active Tripap Rista Age", "Dark Black = No Tripap Rista"),
    }
    tripap_html = ""
    if tripap_data:
        from tripap_rista import get_tripap_active_cols
        no_prefix_map = {'as': 'নং', 'bn': 'নং', 'hi': 'क्र.', 'en': 'No.'}
        no_prefix = no_prefix_map.get(lang, 'নং')
        short_map = _TRIPAP_SHORT_I18N.get(lang, _TRIPAP_SHORT_I18N['as'])
        full_map = tripap_data.get('planet_map', {})
        active_cols_map = get_tripap_active_cols(tripap_data, tripap_ages if tripap_ages else None)
        tripap_html += f"""
        <div class="tripap-wrap">
        <div class="tripap-header">
            <span>🌙 <b>{t('pdf_tripap_moon_nak')}:</b> {tripap_data.get('nakshatra', '—')} ({no_prefix} {tripap_data.get('nakshatra_index', '—')})</span>
        </div>
        <table class="tripap-table">
            <thead><tr>"""
        for h in range(1, 13):
            tripap_html += f"<th>{tripap_data.get('row_labels', {}).get('col_house', 'House {}').format(h)}</th>"
        tripap_html += "</tr></thead><tbody>"
        for rk in ['r1','r2','r3','r4','r5','r6','r7','r8','r9','r10','r11','r12','r13','r14','r15']:
            cat = tripap_data.get('row_categories', {}).get(rk, '')
            active_cols = active_cols_map.get(rk, set())
            row_cls_list = ['tp-house-row' if cat == 'house' else 'tp-planet-row']
            if rk in ('r6', 'r11'):
                row_cls_list.append('tp-band-start')
            tripap_html += f"<tr class='{' '.join(row_cls_list)}'>"
            for col_idx, val in enumerate(tripap_data.get('rows', {}).get(rk, [])):
                is_active = col_idx in active_cols
                if cat == 'planet':
                    abbr = short_map.get(val, val)
                    pcls = 'tp-active-planet' if is_active else 'tp-normal-planet'
                    tripap_html += f"<td class='planet-cell {pcls}'>{abbr}</td>"
                else:
                    acls = ' tp-active-age' if is_active else ''
                    tripap_html += f"<td class='tp-num-cell{acls}'>{val}</td>"
            tripap_html += "</tr>"
        tripap_html += "</tbody></table>"

        # Compact stylish shortcut legend + Dark Red / Dark Black key in selected language
        legend_order = ['ৰ', 'চ', 'ম', 'বু', 'বৃ', 'শু', 'শ', 'ৰা', 'কে']
        legend_items = []
        for k_asm in legend_order:
            abbr = short_map.get(k_asm, k_asm)
            full_name = full_map.get(k_asm, k_asm)
            legend_items.append(f'<span class="tp-leg-item"><b>{abbr}</b> = {full_name}</span>')
        red_key_txt, blk_key_txt = _TRIPAP_KEY_I18N.get(lang, _TRIPAP_KEY_I18N['as'])
        color_key_html = (
            '<div class="tp-color-key">'
            f'<span class="tp-key-chip tp-key-red">■ {red_key_txt}</span>'
            f'<span class="tp-key-chip tp-key-blk">■ {blk_key_txt}</span>'
            '</div>'
        )
        tripap_html += f'<div class="tripap-legend">{"".join(legend_items)}{color_key_html}</div>'

        if tripap_ages:
            age_pills = ''.join(f'<span class="tp-age-pill">{a}</span>' for a in tripap_ages)
            tripap_html += f"""
            <div class="tripap-ages">
                <div class="tp-ages-head">⏳ <b>{t('pdf_tripap_ages_note')} ({tripap_data.get('nakshatra', '')})</b> <span class="small-note">({t('pdf_tripap_total_ages').format(n=len(tripap_ages))})</span></div>
                <div class="tp-ages-grid">{age_pills}</div>
            </div>"""
        tripap_html += "</div>"

    # ── Graha Maitri (Planetary Friendship) ──
    if graha_maitri_html:
        # graha_maitri_html is already pre-built HTML from graha_maitri module
        pass  # Will be inserted in body assembly below

    # ââ AI Section ââ
    ai_html = ""
    if ai_interpretation:
        # Parse AI text - handles **Header:** markdown style
        import re as _re_ai
        raw_text = ai_interpretation.strip()
        # Strip any Dhrubatara AI / AI references from Vedic PDF output
        raw_text = _re_ai.sub(
            r"(?im)^[—\-\s]*(?:ধ্ৰুৱতৰা|ধ্রুবতারা|ध्रुवतारा|Dhrubatara|Dhruvatara)\s*AI[^\n]*$",
            "",
            raw_text,
        )
        raw_text = (
            raw_text
            .replace("এই AI বিশ্লেষণ", "এই বিশ্লেষণ")
            .replace("এই সম্পূর্ণ AI বিশ্লেষণ", "এই সম্পূর্ণ বিশ্লেষণ")
            .replace("यह AI विश्लेषण", "यह विश्लेषण")
            .replace("This AI analysis", "This analysis")
        )
        lines = [l for l in raw_text.split(chr(10)) if l.strip() != ""]
        
        # Find intro greeting (e.g., "প্ৰিয় <name>,") at the start
        intro_greeting = ""
        intro_body_lines = []
        i = 0
        if lines and (lines[0].startswith("প্ৰিয়") or lines[0].startswith("প্রিয়") or "প্ৰিয়" in lines[0][:6]):
            intro_greeting = lines[0]
            i = 1
        
        def _is_md_header(ln):
            # Header from ai_engine.py is "**Title:**" - starts with ** and ends with **
            if not ln.startswith("**"):
                return False
            if ln.endswith(":**") or ln.endswith("ঃ**"):
                return True
            return False
        
        while i < len(lines):
            ln = lines[i].strip()
            if _is_md_header(ln):
                break
            intro_body_lines.append(ln)
            i += 1
        
        intro_body = " ".join(intro_body_lines).strip()
        
        ai_cards = ""
        
        # Add intro card
        if intro_greeting or intro_body:
            ai_cards += "<div class=\"ai-card ai-card-intro\">"
            if intro_greeting:
                ai_cards += "<div class=\"ai-card-greeting\">" + intro_greeting + "</div>"
            if intro_body:
                ai_cards += "<div class=\"ai-card-body\">" + intro_body + "</div>"
            ai_cards += "</div>"
        
        # Process remaining - split by **Header:** markers
        remaining = chr(10).join(lines[i:]) if i < len(lines) else ""
        
        section_pattern = _re_ai.compile(r"\*\*([^*]+?:)\*\*\s*(.*?)(?=\*\*[^*]+?:\*\*|\Z)", _re_ai.DOTALL)
        sections_found = section_pattern.findall(remaining) if remaining else []
        
        if sections_found:
            for header_text, body_text in sections_found:
                header_clean = header_text.strip()
                body_clean = body_text.strip()
                if not header_clean:
                    continue
                ai_cards += "<div class=\"ai-card\">"
                ai_cards += "<div class=\"ai-card-head\">" + header_clean + "</div>"
                if body_clean:
                    body_html = body_clean.replace(chr(10), "<br>")
                    ai_cards += "<div class=\"ai-card-body\">" + body_html + "</div>"
                ai_cards += "</div>"
        elif remaining:
            body_html = remaining.replace(chr(10), "<br>")
            ai_cards += "<div class=\"ai-card\"><div class=\"ai-card-body\">" + body_html + "</div></div>"
        
        # Closing signature card
        closing_text = t("pdf_ai_closing")
        ai_cards += "<div class=\"ai-card ai-card-closing\"><div class=\"ai-card-signature\">" + closing_text + "</div></div>"
        
        # Disclaimer footer
        ai_footer = "<div class=\"ai-footer-note\"><span class=\"ai-note-icon\">⚠️</span><span>" + t("pdf_ai_disclaimer") + "</span></div>"
        
        ai_html = f"""
        <div class="ai-section-wrapper">
            <div class="ai-section-header">
                <div class="ai-header-icon">📜</div>
                <div class="ai-header-text">
                    <div class="ai-header-title">{t('pdf_ai_section_title')}</div>
                    <div class="ai-header-subtitle">{t('pdf_ai_section_subtitle')}</div>
                </div>
            </div>
            <div class="ai-divider"></div>
            <div class="ai-cards-container">{ai_cards}</div>
            {ai_footer}
        </div>"""
    # ── Top-Right Astrologer Header (Full Details - First Page) ──
    top_right_html = ""
    if astrologer_profile:
        tr_lines = []
        tr_lines.append('<div class="trh-title">শ্ৰমেণ গণ্যতে কোষ্ঠিং</div>')
        inst = astrologer_profile.get('institution_name', '').strip()
        name = astrologer_profile.get('astrologer_name', '').strip()
        bio = astrologer_profile.get('astrologer_bio', '').strip()
        addr = astrologer_profile.get('address', '').strip()
        mob = astrologer_profile.get('mobile', '').strip()
        if inst:
            tr_lines.append(f'<div class="trh-line trh-inst">{inst}</div>')
        if name:
            tr_lines.append(f'<div class="trh-line trh-name">{name}</div>')
        if bio:
            tr_lines.append(f'<div class="trh-line trh-bio">{bio}</div>')
        if addr:
            tr_lines.append(f'<div class="trh-line trh-addr">{addr}</div>')
        if mob:
            tr_lines.append(f'<div class="trh-line trh-mob">📞 {mob}</div>')
        if len(tr_lines) > 1:  # more than just the title
            top_right_html = '<div class="top-right-header">' + ''.join(tr_lines) + '</div>'

    ganesh_image_src = _get_ganesh_base64()
    ganesh_image_html = f'<img src="{ganesh_image_src}" alt="Ganesh" />' if ganesh_image_src else ''

    html = f"""<!DOCTYPE html>
<html lang="{lang}">
<head>
<meta charset="UTF-8">
<link href="https://fonts.googleapis.com/css2?family=Hind+Siliguri:wght@500;600;700&family=Noto+Sans+Bengali:wght@500;600;700;800;900&family=Noto+Sans+Devanagari:wght@500;600;700;800;900&family=Noto+Serif+Bengali:wght@600;700;800&display=swap" rel="stylesheet">
<style>
    @page {{ size: A4; margin: 15mm 18mm; }}
    * {{ margin: 0; padding: 0; box-sizing: border-box; }}
    html, body {{
        font-family: 'Noto Sans Bengali', 'Noto Sans Devanagari', 'Nirmala UI', 'Vrinda', sans-serif;
        color: {DARK_GREY}; font-size: 9pt; font-weight: 600; line-height: 1.5;
        -webkit-print-color-adjust: exact; print-color-adjust: exact;
        -webkit-font-smoothing: antialiased;
    }}
    p, li, td, div {{ color: {DARK_GREY}; }}
    p, li {{ font-weight: 600; color: {DARK_GREY}; }}
    b, strong {{ font-weight: 800; color: {DEEP_BLUE}; }}
    .header {{
        display: flex; justify-content: space-between; align-items: center; gap: 14px;
        text-align: left; margin-bottom: 6px; position: relative;
        padding: 8px 14px;
        background: linear-gradient(135deg, #FFFDF8 0%, #FFF3E0 100%);
        border: 1.5px solid #E6B88A; border-radius: 10px;
    }}
    .header-left {{
        flex: 1; min-width: 0; text-align: left;
    }}
    .header h1 {{ font-size: 20pt; color: {DEEP_BLUE}; font-weight: 900; letter-spacing: 0.3px; line-height: 1.15; }}
    .header .sub {{ font-size: 10.2pt; color: {SLATE_INK}; font-weight: 700; margin-top: 2px; }}

    /* Top-Right Astrologer Header */
    .top-right-header {{
        text-align: right; max-width: 54%; flex-shrink: 0;
    }}
    .trh-title {{
        font-size: 9.5pt; font-weight: 900; color: {ORANGE};
        margin-bottom: 2px; letter-spacing: 0.4px;
    }}
    .trh-line {{ font-size: 7.2pt; line-height: 1.32; color: {SLATE_INK}; font-weight: 700; }}
    .trh-inst {{ font-weight: 800; color: {DEEP_BLUE}; font-size: 7.8pt; }}
    .trh-name {{ font-weight: 800; color: {ORANGE}; font-size: 7.4pt; }}
    .trh-bio {{ color: {SLATE_INK}; font-size: 6.8pt; font-style: italic; font-weight: 600; }}
    .trh-addr {{ color: {SLATE_INK}; font-size: 6.8pt; font-weight: 600; }}
    .trh-mob {{ color: {DEEP_BLUE}; font-size: 7.2pt; font-weight: 800; }}
    .divider {{ border: none; border-top: 2.5px solid {ORANGE}; margin: 4px 0 8px; }}

    h2.section-heading {{
        font-size: 12.5pt; font-weight: 800; color: {DEEP_BLUE}; margin: 11px 0 7px;
        padding: 5px 12px;
        background: linear-gradient(90deg, #FFEAD2 0%, #FFF9F0 100%);
        border-left: 5px solid {ORANGE};
        border-bottom: 1.5px solid #E69A50;
        border-radius: 4px;
        page-break-after: avoid;
    }}

    /* Info Grid */
    .info-grid {{
        display: grid; grid-template-columns: 1fr 1fr; gap: 5px 10px;
        background: #FFF9F1; border: 1.5px solid #DFC6A6;
        border-radius: 8px; padding: 9px 14px; margin-bottom: 8px;
    }}
    .info-item {{ font-size: 9pt; font-weight: 700; color: {DARK_GREY}; }}
    .info-item b {{ color: #8C2D04; font-weight: 800; }}

    /* Tables */
    table {{ width: 100%; border-collapse: collapse; margin-bottom: 10px; font-size: 9pt; }}
    th {{
        background: linear-gradient(135deg, #D84315, #B71C1C);
        color: #FFFFFF; padding: 7px 8px; font-weight: 800;
        text-align: center; border: 1px solid #9A2C0A; letter-spacing: 0.2px;
    }}
    td {{
        padding: 5.5px 8px; border: 1px solid #CBD5E1; text-align: center;
        color: {DARK_GREY}; font-weight: 600;
    }}
    tr:nth-child(even) {{ background: #FFFBF4; }}

    /* ── ৰঙীন গ্ৰহ ৰো (Rich High-Contrast Planet Rows) ── */
    tr.prow-sun td {{ background: #FFF3E0; color: #9A3412; font-weight: 800; border-color: #FDBA74; }}
    tr.prow-moon td {{ background: #F1F5F9; color: #1E293B; font-weight: 800; border-color: #CBD5E1; }}
    tr.prow-mars td {{ background: #FEE2E2; color: #991B1B; font-weight: 800; border-color: #FCA5A5; }}
    tr.prow-mercury td {{ background: #DCFCE7; color: #14532D; font-weight: 800; border-color: #86EFAC; }}
    tr.prow-jupiter td {{ background: #FEF3C7; color: #78350F; font-weight: 800; border-color: #FCD34D; }}
    tr.prow-venus td {{ background: #FCE7F3; color: #831843; font-weight: 800; border-color: #F9A8D4; }}
    tr.prow-saturn td {{ background: #E2E8F0; color: #0F172A; font-weight: 800; border-color: #94A3B8; }}
    tr.prow-rahu td {{ background: #EDE9FE; color: #4C1D95; font-weight: 800; border-color: #C4B5FD; }}
    tr.prow-ketu td {{ background: #EFE6E1; color: #451A03; font-weight: 800; border-color: #D7CCC8; }}
    tr.prow-lagna td {{ background: #DBEAFE; color: #1E3A8A; font-weight: 800; border-color: #93C5FD; }}
    td.state-cell {{ font-size: 8.2pt; font-weight: 700; font-style: normal; letter-spacing: 0.2px; }}
    .state-own-tag {{ font-size: 7pt; font-weight: 700; color: #0369A1; background: rgba(2, 132, 199, 0.10); border: 0.6px solid #7DD3FC; border-radius: 3px; padding: 0.5px 4px; display: inline-block; }}

    .dasha-table th {{ background: linear-gradient(135deg, {DEEP_BLUE}, #1E3A8A); border-color: #0B1452; }}
    .planets-table {{ page-break-inside: avoid; break-inside: avoid; margin-top: 4px; margin-bottom: 10px; font-size: 9pt; }}
    .planets-table th {{ padding: 7.5px 9px; font-size: 9pt; }}
    .planets-table td {{ padding: 6.5px 9px; }}
    .planets-table tr {{ page-break-inside: avoid; break-inside: avoid; }}

    /* Panchanga Grid */
    .p-grid {{
        display: grid; grid-template-columns: repeat(4, 1fr); gap: 5px;
        margin-bottom: 8px;
    }}
    .p-item {{
        background: #FFFDF8; border: 1.5px solid #DFC6A6;
        border-radius: 6px; padding: 5px 6px; text-align: center;
    }}
    .p-label {{ font-size: 7pt; color: #8C2D04; font-weight: 800; text-transform: uppercase; letter-spacing: 0.2px; }}
    .p-value {{ font-weight: 800; font-size: 8.8pt; color: {DARK_GREY}; margin-top: 1px; }}
    .p-sub {{ font-size: 7pt; color: {SLATE_INK}; font-weight: 700; margin-top: 1px; }}

    /* Two-Column Today (Left) & Tomorrow (Right) Panchanga Details with Blank Center */
    .daily-panchanga-pair {{
        display: flex;
        justify-content: space-between;
        align-items: stretch;
        gap: 12%;
        margin-top: 8px;
        page-break-inside: avoid;
        break-inside: avoid;
    }}
    .dp-col {{
        width: 44%;
        font-family: 'Hind Siliguri', 'Noto Serif Bengali', 'Noto Sans Bengali', 'Noto Sans Devanagari', sans-serif;
        border-radius: 10px;
        overflow: hidden;
        box-shadow: 0 2px 8px rgba(15, 23, 42, 0.07);
    }}
    .dp-col.dp-today {{
        background: linear-gradient(155deg, #FFFDF7 0%, #FFF4E2 100%);
        border: 1.8px solid #EA580C;
    }}
    .dp-col.dp-tomorrow {{
        background: linear-gradient(155deg, #F8FAFF 0%, #EAF0FF 100%);
        border: 1.8px solid #1E3A8A;
    }}
    .dp-col-head {{
        padding: 5px 10px;
        color: #FFFFFF;
        font-size: 9pt;
        font-weight: 800;
        letter-spacing: 0.2px;
        display: flex;
        justify-content: space-between;
        align-items: center;
    }}
    .dp-today .dp-col-head {{
        background: linear-gradient(135deg, #C2410C, #EA580C);
    }}
    .dp-tomorrow .dp-col-head {{
        background: linear-gradient(135deg, #0F1B66, #1E40AF);
    }}
    .dp-col-date {{
        font-size: 7.6pt;
        font-weight: 700;
        background: rgba(255, 255, 255, 0.2);
        padding: 1px 7px;
        border-radius: 999px;
        color: #FFFFFF;
    }}
    .dp-col-body {{
        padding: 6px 10px 8px;
    }}
    .dp-line {{
        padding: 3px 0;
        border-bottom: 1px dashed rgba(148, 163, 184, 0.55);
        font-size: 8.4pt;
        line-height: 1.35;
    }}
    .dp-line:last-child {{
        border-bottom: none;
        padding-bottom: 0;
    }}
    .dp-lbl {{ font-weight: 800; }}
    .dp-val {{ font-weight: 800; }}
    .dp-time-sub {{
        display: block;
        margin-top: 1px;
        padding-left: 14px;
        font-size: 7.5pt;
        font-weight: 700;
        color: #0F766E;
    }}
    .dp-c-sr .dp-lbl {{ color: #C2410C; }}
    .dp-c-sr .dp-val {{ color: #9A3412; }}
    .dp-c-ss .dp-lbl {{ color: #9F1239; }}
    .dp-c-ss .dp-val {{ color: #881337; }}
    .dp-c-vr .dp-lbl {{ color: #6B21A8; }}
    .dp-c-vr .dp-val {{ color: #4C1D95; }}
    .dp-c-ti .dp-lbl {{ color: #1E3A8A; }}
    .dp-c-ti .dp-val {{ color: #0F1B66; }}
    .dp-c-nk .dp-lbl {{ color: #86198F; }}
    .dp-c-nk .dp-val {{ color: #701A75; }}
    .dp-c-yg .dp-lbl {{ color: #166534; }}
    .dp-c-yg .dp-val {{ color: #14532D; }}
    .dp-c-kr .dp-lbl {{ color: #92400E; }}
    .dp-c-kr .dp-val {{ color: #78350F; }}

    /* Dosha Cards */
    .dosha-card {{
        border-left: 5px solid {RED}; background: #FFF5F5;
        border: 1px solid #FECACA; border-left-width: 5px;
        border-radius: 6px; padding: 9px 13px; margin-bottom: 7px;
        display: flex; gap: 10px; align-items: flex-start;
    }}
    .dosha-card.safe {{ border-color: #BBF7D0; border-left: 5px solid {GREEN}; background: #F0FDF4; }}
    .d-icon {{ font-size: 14pt; }}
    .d-name {{ font-weight: 800; font-size: 10pt; color: {DARK_GREY}; }}
    .d-severity {{
        display: inline-block; padding: 1px 8px; border-radius: 10px;
        font-size: 7.5pt; font-weight: 800; margin-left: 6px;
    }}
    .d-severity.high {{ background: #FECACA; color: {RED}; }}
    .d-severity.medium {{ background: #FED7AA; color: #9A3412; }}
    .d-severity.low {{ background: #BBF7D0; color: {GREEN}; }}
    .d-desc {{ font-size: 8.5pt; color: {DARK_GREY}; font-weight: 600; margin-top: 3px; }}
    .d-content ul {{ margin: 4px 0 0 16px; font-size: 8.5pt; color: {DARK_GREY}; font-weight: 600; }}

    /* Yoga Cards */
    .yoga-card {{
        border: 1px solid #BBF7D0; border-left: 5px solid {GREEN}; background: #F0FDF4;
        border-radius: 6px; padding: 9px 13px; margin-bottom: 7px;
        display: flex; gap: 10px; align-items: flex-start;
    }}
    .y-icon {{ font-size: 14pt; }}
    .y-name {{ font-weight: 800; font-size: 10pt; color: {DARK_GREY}; }}
    .y-category {{
        display: inline-block; padding: 1px 8px; border-radius: 10px;
        font-size: 7.5pt; font-weight: 800; background: #BBF7D0;
        color: {GREEN}; margin-left: 6px;
    }}
    .y-desc {{ font-size: 8.5pt; color: {DARK_GREY}; font-weight: 600; margin-top: 3px; }}
    .y-effect {{ font-size: 8.5pt; color: {GREEN}; font-weight: 700; margin-top: 3px; }}

    .ai-content {{
        background: linear-gradient(135deg, #F5F3FF, #FFF8F0);
        border-radius: 6px; padding: 12px 16px; border: 1.5px solid #D8B4FE;
        font-size: 9.2pt; font-weight: 600; color: {DARK_GREY}; line-height: 1.8;
    }}
    .ai-content p {{ margin-bottom: 4px; color: {DARK_GREY}; font-weight: 600; }}

    /* ─── AI Section Executive Design ─── */
    .ai-section-wrapper {{
        margin: 18px 0; page-break-inside: avoid;
    }}
    .ai-section-header {{
        display: flex; align-items: center; gap: 14px;
        background: linear-gradient(135deg, {DEEP_BLUE}, #1E3A8A);
        border-radius: 10px 10px 0 0; padding: 15px 20px;
    }}
    .ai-header-icon {{
        font-size: 26pt; flex-shrink: 0;
        width: 50px; height: 50px; display: flex;
        align-items: center; justify-content: center;
        background: rgba(255,255,255,0.18); border-radius: 50%;
    }}
    .ai-header-text {{ flex: 1; }}
    .ai-header-title {{
        font-size: 14pt; font-weight: 900; color: #FFFFFF;
        letter-spacing: 0.4px;
    }}
    .ai-header-subtitle {{
        font-size: 8.5pt; color: #E2E8F0; font-weight: 600;
        margin-top: 2px;
    }}
    .ai-divider {{
        height: 3px; background: linear-gradient(90deg, {ORANGE}, {DEEP_BLUE}, {ORANGE});
    }}
    .ai-cards-container {{
        background: #FFFFFF; border: 1.5px solid #CBD5E1;
        border-top: none; border-radius: 0 0 10px 10px;
        padding: 14px 18px;
    }}
    .ai-card {{
        margin-bottom: 10px; page-break-inside: avoid;
        border-radius: 8px; overflow: hidden;
        border: 1.5px solid #E2CBB0;
        box-shadow: 0 1px 4px rgba(0,0,0,0.06);
    }}
    .ai-card:last-child {{ margin-bottom: 0; }}
    .ai-card-head {{
        background: linear-gradient(135deg, #FFF3E0, #FFE0B2);
        padding: 9px 15px; font-weight: 800; font-size: 10.2pt;
        color: {DEEP_BLUE}; border-bottom: 1.5px solid #E6C191;
        letter-spacing: 0.2px;
    }}
    .ai-card-body {{
        padding: 11px 15px; font-size: 9.2pt; font-weight: 600; line-height: 1.85;
        color: {DARK_GREY}; background: #FFFFFF;
        text-align: justify;
    }}
    .ai-card-intro {{
        background: linear-gradient(135deg, #EFF6FF, #F5F3FF);
        border: 1.5px solid #93C5FD;
    }}
    .ai-card-intro .ai-card-greeting {{
        padding: 12px 15px 4px 15px;
        font-size: 12pt; font-weight: 800;
        color: {DEEP_BLUE};
        background: none;
    }}
    .ai-card-intro .ai-card-body {{
        padding: 4px 15px 12px 15px;
        background: transparent;
        font-style: normal;
        font-weight: 700;
        color: {DARK_GREY};
    }}
    .ai-card-closing {{
        background: linear-gradient(135deg, #F0FDF4, #DCFCE7);
        border: 1.5px solid #86EFAC;
        text-align: center;
    }}
    .ai-card-signature {{
        padding: 12px 16px; font-size: 9.8pt;
        color: {DEEP_BLUE}; font-weight: 800;
        font-style: italic;
    }}
    .ai-footer-note {{
        margin-top: 12px; padding: 8px 14px;
        background: #FFF3E0; border-left: 4px solid {ORANGE};
        border-radius: 0 6px 6px 0; font-size: 8pt; font-weight: 700;
        color: #9A3412; display: flex; align-items: center; gap: 6px;
        line-height: 1.6;
    }}
    .ai-note-icon {{ font-size: 10pt; flex-shrink: 0; }}
    .empty-msg {{ text-align: center; padding: 20px; color: {SLATE_INK}; font-weight: 700; font-size: 10pt; }}

    /* Small tables for Dasha/Varga/Tripap */
    .small-table {{ font-size: 7.5pt; margin-bottom: 6px; }}
    .small-table th {{ padding: 4px 5px; font-size: 7.5pt; font-weight: 800; }}
    .small-table td {{ padding: 3px 5px; font-size: 7.5pt; font-weight: 600; color: {DARK_GREY}; }}

    /* Full Dasha */
    .md-block {{ margin-bottom: 8px; page-break-inside: avoid; }}
    .md-title {{
        font-weight: 800; font-size: 8.5pt; color: {DEEP_BLUE};
        background: #E0E7FF; padding: 4px 8px; border-radius: 4px;
        border-left: 3px solid {DEEP_BLUE};
        margin-bottom: 3px;
    }}

    /* Varga Charts */
    .varga-item {{
        font-size: 7.5pt; padding: 3px 6px; border-bottom: 1px dotted #cbd5e1;
        display: flex; gap: 8px; align-items: baseline; font-weight: 600;
    }}
    .varga-code {{
        font-weight: 800; color: {ORANGE}; min-width: 28px;
    }}
    .varga-name {{
        font-weight: 800; color: {DEEP_BLUE}; min-width: 80px;
    }}
    .varga-detail {{ color: {DARK_GREY}; font-weight: 600; flex: 1; }}

    /* Kundli Charts */
    .chart-large {{
        text-align: center; margin: 12px 0; padding: 10px;
        background: #FFFFFF; border: 1.5px solid #CBD5E1; border-radius: 6px;
    }}
    .chart-large-page3 {{
        text-align: center; margin: 8px auto 10px; padding: 13px;
        background: linear-gradient(135deg, #FFFBEB 0%, #FFF3E0 35%, #FCE7F3 75%, #F5F3FF 100%);
        border: 2.5px solid {ORANGE}; border-radius: 12px;
        box-shadow: 0 4px 20px rgba(216,67,21,0.14);
        max-width: 425px;
    }}
    .chart-large-page3 img {{
        max-width: 100%; height: auto;
        border-radius: 8px;
    }}
    .chart-large svg {{ max-width: 100%; height: auto; }}
    .varga-a4-page {{
        page-break-inside: avoid;
        break-inside: avoid;
        width: 100%;
    }}
    .varga-page-heading {{
        display: flex !important;
        justify-content: space-between;
        align-items: center;
        margin-top: 0 !important;
        margin-bottom: 10px !important;
    }}
    .varga-style-pill {{
        font-size: 8.5pt;
        font-weight: 800;
        background: {DEEP_BLUE};
        color: #FFFFFF;
        padding: 2px 10px;
        border-radius: 999px;
        letter-spacing: 0.2px;
    }}
    .charts-grid {{
        display: grid;
        grid-template-columns: repeat(2, 1fr);
        gap: 14px 16px;
        width: 100%;
        margin: 0;
    }}
    .small-chart-card {{
        display: flex;
        flex-direction: column;
        align-items: center;
        justify-content: space-between;
        padding: 8px 10px 10px;
        background: linear-gradient(160deg, #FFFDF9 0%, #FFF8EE 100%);
        border: 2px solid #D97706;
        border-radius: 10px;
        box-shadow: 0 3px 10px rgba(217, 119, 6, 0.10);
        page-break-inside: avoid;
        break-inside: avoid;
        height: 108mm;
    }}
    .small-chart-title-bar {{
        width: 100%;
        display: flex;
        align-items: center;
        justify-content: center;
        gap: 8px;
        padding: 5px 10px;
        margin-bottom: 6px;
        background: linear-gradient(135deg, {DEEP_BLUE}, #1E3A8A);
        border-radius: 7px;
        color: #FFFFFF;
    }}
    .sct-code {{
        font-size: 10pt;
        font-weight: 900;
        color: #FDE68A;
        letter-spacing: 0.4px;
    }}
    .sct-name {{
        font-size: 9.8pt;
        font-weight: 800;
        color: #FFFFFF;
    }}
    .small-chart-img-wrap {{
        flex: 1;
        width: 100%;
        display: flex;
        align-items: center;
        justify-content: center;
        min-height: 0;
    }}
    .varga-chart-img, .small-chart-img-wrap svg {{
        width: 82mm;
        height: 82mm;
        max-width: 100%;
        max-height: 100%;
        object-fit: contain;
        display: block;
        border-radius: 6px;
        border: 1px solid #E5D5BA;
        background: #FFF8F0;
    }}
    .chart-large-page3 .varga-chart-img {{
        width: 100%;
        height: auto;
        border: none;
    }}

    /* ── Combined One-Page Stylish Navatara + Tripap Rista Page ── */
    .navatara-tripap-page {{
        page-break-before: always;
        break-before: page;
        page-break-inside: avoid;
        break-inside: avoid;
        width: 100%;
    }}
    .nt-page-heading {{
        font-size: 11.4pt !important;
        font-weight: 900 !important;
        color: {HEADER_NAVY} !important;
        margin: 0 0 5px !important;
        padding: 4.5px 11px !important;
        background: linear-gradient(90deg, #FFEAD2 0%, #FFF8EC 100%) !important;
        border-left: 5px solid {ORANGE} !important;
        border-bottom: 1.8px solid #D97706 !important;
        border-radius: 5px !important;
        page-break-after: avoid;
        break-after: avoid;
    }}
    .nt-tripap-gap {{
        height: 7px;
        border-bottom: 1.5px dashed #CBD5E1;
        margin-bottom: 8px;
    }}

    /* Tripap Rista (Stylish, Bold, Dark, Big Planet Shortcuts) */
    .tripap-wrap {{
        background: #FFFDF9;
        border: 1.8px solid #C69A3C;
        border-radius: 9px;
        padding: 7px 9px 8px;
        page-break-inside: avoid;
        break-inside: avoid;
    }}
    .tripap-header {{
        font-size: 9.8pt; font-weight: 800; color: {HEADER_NAVY};
        padding: 4.5px 11px;
        background: linear-gradient(135deg, #FEF3C7 0%, #FDE68A 100%);
        border-radius: 6px; margin-bottom: 6px;
        border: 1.5px solid #D97706;
        text-align: center;
    }}
    .tripap-header b {{ color: {ACCENT_CRIMSON}; font-weight: 900; }}
    .tripap-table {{
        width: 100%; border-collapse: collapse; margin-bottom: 6px;
        border: 1.8px solid {HEADER_NAVY}; table-layout: fixed;
    }}
    .tripap-table th {{
        background: linear-gradient(135deg, #0F1B66, #1E3A8A) !important;
        color: #FFFFFF !important;
        font-size: 7.5pt !important; font-weight: 900 !important;
        padding: 4px 2px !important; text-align: center !important;
        border: 1px solid #1E295E !important;
        line-height: 1.15;
    }}
    .tripap-table td {{
        padding: 2.2px 2px !important; text-align: center !important;
        border: 1px solid #CBD5E1 !important;
        vertical-align: middle !important;
    }}
    .tripap-table tr.tp-house-row td.tp-num-cell {{
        background: #FEF9E7 !important;
        color: {INK_BLACK} !important;
        font-size: 8.6pt !important;
        font-weight: 900 !important;
        padding: 2.5px 1px !important;
        line-height: 1.18;
    }}
    .tripap-table tr.tp-house-row td.tp-num-cell.tp-active-age {{
        background: #FEE2E2 !important;
        color: #8B0000 !important;
        font-weight: 900 !important;
        border-color: #DC2626 !important;
    }}
    .tripap-table tr.tp-band-start td {{
        border-top: 2px solid {HEADER_NAVY} !important;
    }}
    .tripap-table tr.tp-planet-row td.planet-cell {{
        font-size: 12.6pt !important;
        font-weight: 900 !important;
        padding: 2.8px 1px !important;
        line-height: 1.12;
        letter-spacing: 0.2px;
    }}
    .tripap-table tr.tp-planet-row td.tp-active-planet {{
        background: #FEF2F2 !important;
        color: #8B0000 !important;
        font-size: 12.8pt !important;
        font-weight: 900 !important;
        border-color: #F87171 !important;
    }}
    .tripap-table tr.tp-planet-row td.tp-normal-planet {{
        background: #FFFFFF !important;
        color: #000000 !important;
        font-weight: 900 !important;
    }}
    .tripap-table tr.tp-planet-row:nth-child(even) td.tp-normal-planet {{
        background: #F8FAFC !important;
    }}

    .tripap-legend {{
        display: flex; flex-wrap: wrap; justify-content: center; gap: 3px 10px;
        background: #F1F5F9; border: 1.2px solid #94A3B8;
        border-radius: 5px; padding: 4px 8px; margin-bottom: 5px;
        font-size: 7.5pt; font-weight: 800; color: {INK_BLACK};
        line-height: 1.3;
    }}
    .tp-leg-item {{ white-space: nowrap; }}
    .tp-leg-item b {{ font-size: 8.6pt; font-weight: 900; color: {INK_BLACK}; }}
    .tp-color-key {{
        width: 100%; display: flex; justify-content: center; gap: 14px;
        margin-top: 2px; padding-top: 2px; border-top: 1px dashed #CBD5E1;
    }}
    .tp-key-chip {{ font-size: 7.5pt; font-weight: 900; }}
    .tp-key-red {{ color: #8B0000 !important; }}
    .tp-key-blk {{ color: #000000 !important; }}

    .tripap-ages {{
        margin-top: 2px; padding: 6px 10px;
        background: linear-gradient(135deg, #FFF1F2, #FDF4FF);
        border-radius: 6px; border: 1.8px solid #9D174D;
        color: {INK_BLACK};
    }}
    .tp-ages-head {{
        font-size: 8.8pt; font-weight: 800; color: #831843; margin-bottom: 4px;
    }}
    .tp-ages-grid {{
        display: flex; flex-wrap: wrap; gap: 4px;
    }}
    .tp-age-pill {{
        background: #FFFFFF; border: 1.2px solid #BE185D; border-radius: 999px;
        padding: 1px 7px; font-size: 8.2pt; font-weight: 900; color: {INK_BLACK};
    }}
    .small-note {{ font-size: 7.6pt; color: {SLATE_INK}; font-weight: 800; }}

    /* Graha Maitri (Planetary Friendship) */
    .maitri-pdf-section {{
        margin-bottom: 10px; page-break-inside: avoid;
    }}
    .maitri-pdf-table {{
        width: 100%; border-collapse: collapse; font-size: 7pt;
        margin-bottom: 8px;
    }}
    .maitri-pdf-table th {{
        background: linear-gradient(135deg, {DEEP_BLUE}, #1E3A8A); color: white; padding: 4px;
        font-size: 7pt; font-weight: 800; text-align: center;
        border: 1px solid #94A3B8;
    }}
    .maitri-pdf-table td {{
        padding: 3px 4px; text-align: center; border: 1px solid #94A3B8;
        font-size: 7pt; font-weight: 700; color: {DARK_GREY};
    }}
    .maitri-pdf-table .row-header {{
        background: #E0E7FF; font-weight: 800; color: {DEEP_BLUE};
        text-align: left; padding-left: 6px;
    }}
    .maitri-pdf-table .cell-self {{ background: #E2E8F0; color: {SLATE_INK}; font-weight: 700; }}
    .maitri-pdf-table .cell-mitra {{ background: #BBF7D0; color: #14532D; font-weight: 800; }}
    .maitri-pdf-table .cell-shatru {{ background: #FECACA; color: #991B1B; font-weight: 800; }}
    .maitri-pdf-table .cell-sam {{ background: #FEF08A; color: #713F12; font-weight: 800; }}
    .maitri-pdf-table .cell-adhimitra {{ background: #86EFAC; color: #14532D; font-weight: 800; }}
    .maitri-pdf-table .cell-adhishatru {{ background: #FCA5A5; color: #7F1D1D; font-weight: 800; }}
    .maitri-pdf-legend {{
        display: flex; flex-wrap: wrap; gap: 8px; justify-content: center;
        margin-top: 6px; padding: 6px 10px; background: #F8FAFC;
        border: 1px solid #CBD5E1; border-radius: 4px; font-size: 7pt; font-weight: 700; color: {DARK_GREY};
    }}
    .maitri-pdf-legend-item {{
        display: flex; align-items: center; gap: 4px;
    }}
    .maitri-pdf-swatch {{
        width: 12px; height: 12px; border-radius: 2px; border: 1px solid #64748B;
    }}
    .maitri-pdf-house-row {{
        display: flex; flex-wrap: wrap; gap: 6px; justify-content: center;
        margin-bottom: 10px; font-size: 7.5pt;
    }}
    .maitri-pdf-house-badge {{
        background: #E0E7FF; padding: 3px 10px; border-radius: 12px;
        font-weight: 800; color: {DEEP_BLUE}; border: 1px solid #A5B4FC;
    }}

    /* Sannari Chakra */
    .sannari-section {{
        margin-bottom: 10px; page-break-inside: avoid;
    }}
    .sannari-svg {{
        text-align: center; margin-bottom: 8px;
    }}
    .sannari-svg svg {{
        max-width: 100%; height: auto;
    }}
    .sannari-table {{
        font-size: 8.5pt; margin: 0 auto; max-width: 320px;
    }}
    .sannari-table th {{
        background: {DEEP_BLUE}; color: white; padding: 5px 8px;
        font-size: 8.5pt; font-weight: 800;
    }}
    .sannari-table td {{
        padding: 4px 8px; font-size: 8.5pt; font-weight: 700; color: {DARK_GREY};
    }}

    /* Navatara Chakra (Stylish Bold & Dark — Fits One Page with Tripap) */
    .navatara-section {{
        margin-bottom: 4px;
        background: #FFFDF9;
        border: 1.8px solid #C69A3C;
        border-radius: 9px;
        padding: 6px 9px 7px;
        page-break-inside: avoid;
        break-inside: avoid;
    }}
    .navatara-subtitle {{
        font-size: 9.4pt !important;
        font-weight: 900 !important;
        color: {HEADER_NAVY} !important;
        margin: 0 0 5px !important;
        padding: 3px 10px;
        background: linear-gradient(135deg, #EEF2FF, #E0E7FF);
        border: 1.2px solid #93C5FD;
        border-radius: 6px;
    }}
    .navatara-table {{
        border-collapse: collapse; margin: 0 auto;
        width: 100%; border: 1.8px solid {HEADER_NAVY}; table-layout: fixed;
    }}
    .navatara-table th {{
        background: linear-gradient(135deg, #0F1B66, #1E3A8A) !important;
        color: #FFFFFF !important; padding: 4px 2px !important;
        font-size: 7.7pt !important; font-weight: 900 !important;
        text-align: center !important; border: 1px solid #1E295E !important;
        line-height: 1.2;
    }}
    .navatara-table th.nt-col-red {{
        background: linear-gradient(135deg, #991B1B, #B91C1C) !important;
        color: #FFFFFF !important;
    }}
    .navatara-table td {{
        padding: 3.5px 2px !important; text-align: center !important;
        border: 1px solid #94A3B8 !important;
        font-size: 10.5pt !important; font-weight: 900 !important;
        line-height: 1.18 !important; vertical-align: middle !important;
    }}
    .navatara-table td.navatara-red {{
        background: #FEF2F2 !important;
        color: #991B1B !important;
        font-weight: 900 !important;
    }}
    .navatara-table td.navatara-blue {{
        background: #F8FAFF !important;
        color: {HEADER_NAVY} !important;
        font-weight: 900 !important;
    }}
    .navatara-name {{
        display: block;
        margin-top: 1px;
        font-size: 6.9pt !important;
        font-weight: 800 !important;
        color: {INK_BLACK} !important;
        line-height: 1.18 !important;
        word-break: break-word;
    }}
    .navatara-table td.navatara-red .navatara-name {{
        color: #7F1D1D !important;
    }}
    .navatara-note {{
        margin-top: 5px; padding: 4.5px 9px;
        background: #FFF3E0; border: 1.2px solid #F59E0B;
        border-left: 4px solid {ORANGE};
        border-radius: 5px; font-size: 7.4pt; font-weight: 700;
        color: {INK_BLACK}; line-height: 1.38;
    }}
    .navatara-note p {{
        margin: 0 !important; color: {INK_BLACK} !important; font-weight: 700 !important;
    }}

    /* Nakshatra / Lagna Phala */
    .nakshatra-phala-section {{
        margin-bottom: 10px; page-break-inside: auto;
    }}
    .nakshatra-para {{
        font-size: 11.4pt; font-weight: 700; line-height: 1.78; text-align: justify;
        margin-bottom: 9px; text-indent: 20px;
        color: {INK_BLACK};
    }}

    /* Lagna Phala */
    .lagna-phala-section {{
        margin-bottom: 10px; page-break-inside: auto;
    }}
    .lagna-para {{
        font-size: 11.4pt; font-weight: 700; line-height: 1.78; text-align: justify;
        margin-bottom: 9px; text-indent: 20px;
        color: {INK_BLACK};
    }}

    /* Dasha Prediction Blocks */
    .dasha-pred-block {{
        margin-bottom: 9px; page-break-inside: avoid; break-inside: avoid;
        border: 1.8px solid #94A3B8; border-radius: 6px;
        overflow: hidden;
    }}
    .dp-header {{
        font-weight: 800; font-size: 11.6pt; color: {HEADER_NAVY};
        background: #DBEAFE; padding: 7px 11px;
        border-bottom: 1.5px solid #93C5FD;
    }}
    .dp-dates {{ font-size: 10pt; color: {SLATE_INK}; font-weight: 700; }}
    .dp-body {{
        font-size: 11.2pt; font-weight: 700; padding: 9px 12px; line-height: 1.72;
        color: {INK_BLACK}; text-align: justify;
    }}

    /* ── Invocatory Shlokas ── */
    .shloka-section {{
        margin: 6px 0 8px; page-break-inside: avoid; page-break-after: avoid;
    }}
    .shloka-outer-box {{
        background: linear-gradient(135deg, #FFFBEB 0%, #FFF3E0 35%, #FCE4EC 72%, #F3E5F5 100%);
        border: 2.5px solid {ORANGE};
        border-radius: 12px;
        padding: 12px 18px;
        position: relative;
        box-shadow: 0 3px 10px rgba(216,67,21,0.12);
        page-break-inside: avoid;
    }}
    .shloka-outer-box::before {{
        content: "🕉️";
        position: absolute;
        top: -14px;
        left: 50%;
        transform: translateX(-50%);
        font-size: 18pt;
        background: white;
        padding: 0 10px;
        border-radius: 50%;
    }}
    .ganesh-image-container {{
        text-align: center; margin-bottom: 4px;
    }}
    .ganesh-image-container img {{
        display: inline-block;
        max-width: 120px;
        width: 100%;
        height: auto;
        margin: 0 auto;
    }}
    .shloka-title {{
        text-align: center;
        font-size: 9.5pt;
        font-weight: 900;
        color: {ORANGE};
        margin: 4px 0 8px;
        letter-spacing: 1px;
        text-transform: uppercase;
    }}
    .shloka-block {{
        text-align: center;
        margin-bottom: 6px;
        padding: 7px 12px;
        background: rgba(255,255,255,0.75);
        border-radius: 6px;
        border: 1.5px dashed #D97706;
    }}
    .shloka-text {{
        font-size: 8.5pt;
        font-weight: 700;
        color: {DEEP_BLUE};
        line-height: 1.8;
        letter-spacing: 0.2px;
        font-family: 'Noto Sans Bengali', 'Noto Sans Devanagari', 'Nirmala UI', 'Vrinda', sans-serif;
    }}
    .shloka-divider {{
        text-align: center;
        margin: 4px 0;
        font-size: 11.5pt;
        font-weight: 800;
        color: {ORANGE};
        letter-spacing: 4px;
    }}
    .shloka-footer-text {{
        text-align: center;
        font-size: 7.8pt;
        font-weight: 700;
        color: {SLATE_INK};
        margin-top: 4px;
        font-style: italic;
    }}

    /* ── জন্মপত্ৰিকা Title ── */
    .patrika-title-section {{
        text-align: center;
        margin: 12px 0 8px;
        page-break-inside: avoid;
        page-break-before: avoid;
    }}
    .patrika-main-title {{
        font-size: 25pt;
        font-weight: 900;
        color: {ORANGE};
        letter-spacing: 3px;
        text-shadow: 1px 2px 4px rgba(183,28,28,0.18);
        font-family: 'Noto Sans Bengali', 'Noto Sans Devanagari', 'Nirmala UI', 'Vrinda', sans-serif;
        line-height: 1.2;
    }}
    .patrika-ornament {{
        color: {ORANGE};
        font-size: 11pt;
        font-weight: 800;
        letter-spacing: 5px;
        margin: 4px 0;
    }}

    /* ── প্ৰকাশিত নাম ও ব্যক্তিগত তথ্য Card ── */
    .patrika-info-card {{
        display: inline-block;
        background: linear-gradient(135deg, #FFFBEB 0%, #FFF3E0 45%, #FCE4EC 100%);
        border: 2.5px solid {ORANGE};
        border-radius: 14px;
        padding: 18px 42px;
        margin: 10px auto 20px;
        box-shadow: 0 4px 18px rgba(216,67,21,0.16);
        text-align: center;
        min-width: 340px;
        page-break-inside: avoid;
        page-break-before: avoid;
    }}
    .patrika-published-label {{
        font-size: 9pt;
        font-weight: 800;
        color: {SLATE_INK};
        letter-spacing: 2px;
        text-transform: uppercase;
        margin-bottom: 5px;
        font-family: 'Noto Sans Bengali', 'Noto Sans Devanagari', 'Nirmala UI', 'Vrinda', sans-serif;
    }}
    .patrika-name {{
        font-size: 17pt;
        font-weight: 900;
        color: {DEEP_BLUE};
        letter-spacing: 1px;
        font-family: 'Noto Sans Bengali', 'Noto Sans Devanagari', 'Nirmala UI', 'Vrinda', sans-serif;
        margin-bottom: 10px;
        padding-bottom: 10px;
        border-bottom: 1.5px dashed #D97706;
    }}
    .patrika-details {{
        font-size: 10.5pt;
        font-weight: 700;
        color: {DARK_GREY};
        line-height: 2.2;
        font-family: 'Noto Sans Bengali', 'Noto Sans Devanagari', 'Nirmala UI', 'Vrinda', sans-serif;
    }}
    .patrika-details b {{
        color: {ORANGE};
        font-weight: 800;
    }}
    .patrika-details span {{
        color: {DEEP_BLUE};
        font-weight: 800;
    }}

    .sare-sati-box {{
        background: #FFF9F1;
        border: 1.8px solid #D97706;
        border-radius: 8px;
        padding: 13px 16px;
        margin-bottom: 12px;
    }}
    .sare-sati-note {{
        font-size: 11pt;
        font-weight: 700;
        color: {INK_BLACK};
        margin-bottom: 10px;
        line-height: 1.72;
    }}
    .sare-sati-table {{
        width: 100%;
        border-collapse: collapse;
        font-size: 10.6pt;
    }}
    .sare-sati-table th, .sare-sati-table td {{
        border: 1.2px solid #B89B74;
        padding: 7px 9px;
        text-align: left;
    }}
    .sare-sati-table th {{
        background: #FDE68A;
        color: #451A03;
        font-weight: 800;
        font-size: 10.8pt;
    }}
    .sare-sati-table td {{
        color: {INK_BLACK};
        font-weight: 700;
    }}

    /* Sare Sati Detailed Analysis */
    .sare-sati-analysis {{
        margin-top: 0;
        page-break-inside: auto;
    }}
    .ss-analysis-heading {{
        font-size: 13pt;
        font-weight: 900;
        color: {HEADER_NAVY};
        margin: 16px 0 10px;
        padding-bottom: 5px;
        border-bottom: 2.5px solid {ORANGE};
    }}
    .ss-analysis-intro {{
        font-size: 11.3pt;
        font-weight: 700;
        color: {INK_BLACK};
        line-height: 1.78;
        margin-bottom: 12px;
        text-align: justify;
    }}
    .ss-phase-card {{
        background: #FFFDF8;
        border: 1.8px solid #F59E0B;
        border-left: 5px solid {ORANGE};
        border-radius: 6px;
        padding: 12px 16px;
        margin-bottom: 12px;
        page-break-inside: avoid;
        break-inside: avoid;
    }}
    .ss-phase-title {{
        font-size: 12.2pt;
        font-weight: 900;
        color: {ACCENT_CRIMSON};
        margin-bottom: 8px;
        padding-bottom: 5px;
        border-bottom: 1.5px dashed #D6BFA0;
    }}
    .ss-phase-body {{
        font-size: 11.2pt;
        font-weight: 700;
        color: {INK_BLACK};
        line-height: 1.76;
        text-align: justify;
    }}
    .ss-phase-body p {{
        margin-bottom: 7px;
        color: {INK_BLACK};
        font-weight: 700;
    }}
    .ss-sub-heading {{
        font-size: 11.6pt;
        font-weight: 800;
        color: {HEADER_NAVY};
        margin: 9px 0 5px;
    }}
    .ss-phase-body ul {{
        margin: 5px 0 8px 18px;
        list-style-type: disc;
    }}
    .ss-phase-body ul li {{
        margin-bottom: 5px;
        line-height: 1.72;
        color: {INK_BLACK};
        font-weight: 700;
    }}
    .ss-note-box {{
        background: #FFF3E0;
        border: 2px solid #D97706;
        border-radius: 8px;
        padding: 12px 16px;
        margin: 12px 0;
        font-size: 11pt;
        font-weight: 700;
        color: {INK_BLACK};
        line-height: 1.76;
        text-align: justify;
        page-break-inside: avoid;
        break-inside: avoid;
    }}

    /* Dwadash Bhab Phala */
    .dwadash-phala-container {{
        margin-bottom: 0;
    }}
    .dwadash-house-section {{
        margin-bottom: 11px; padding: 12px 14px;
        background: #FFFDF8; border: 2px solid #F59E0B;
        border-radius: 7px;
    }}
    .dwadash-house-title {{
        font-size: 12.8pt; font-weight: 900; color: {ACCENT_CRIMSON};
        margin-bottom: 8px; border-bottom: 2px solid {ORANGE};
        padding-bottom: 5px;
    }}
    .dwadash-house-title h4 {{
        margin: 0; padding: 0; font-size: 12.8pt; font-weight: 900;
        display: inline; color: {ACCENT_CRIMSON};
    }}
    .dwadash-house-title .dwadash-badge {{
        background: {ORANGE}; color: #fff;
        font-size: 9.2pt; font-weight: 800;
        padding: 2px 9px; border-radius: 10px;
        margin-left: 8px;
    }}
    .dwadash-positions {{
        font-size: 11.2pt; font-weight: 700; line-height: 1.76; color: {INK_BLACK};
    }}
    .dwadash-position-item {{
        margin-bottom: 8px; padding: 9px 12px;
        background: white; border-left: 5px solid {HEADER_NAVY};
        border-radius: 5px;
        page-break-inside: avoid;
        break-inside: avoid;
    }}
    .position-label {{
        font-weight: 900; color: {ACCENT_CRIMSON}; font-size: 11.8pt;
        margin-bottom: 5px;
    }}
    .position-phala {{
        font-size: 11.3pt; font-weight: 700; color: {INK_BLACK}; text-align: justify;
        margin-top: 2px; line-height: 1.76;
    }}

    /* ── Unified Bold, Dark, Enlarged Reading Sections for All Vedic PDFs ── */
    h2.section-heading.reading-heading {{
        font-size: 14pt;
        font-weight: 900;
        color: {HEADER_NAVY};
        padding: 7px 14px;
        margin: 13px 0 10px;
    }}
    .pdf-reading-section {{
        color: {INK_BLACK};
        font-weight: 700;
        line-height: 1.78;
    }}
    .pdf-prose-section,
    .pdf-prose-section div,
    .pdf-prose-section p,
    .pdf-prose-section li {{
        font-size: 11.4pt !important;
        font-weight: 700 !important;
        color: {INK_BLACK} !important;
        line-height: 1.78 !important;
    }}
    .pdf-rashi-section h3 {{
        font-size: 13pt !important;
        font-weight: 900 !important;
        color: {HEADER_NAVY} !important;
        margin-bottom: 10px !important;
    }}
    .pdf-rashi-section h4 {{
        font-size: 12pt !important;
        font-weight: 900 !important;
        color: {ACCENT_CRIMSON} !important;
        margin: 12px 0 6px !important;
    }}
    .pdf-rashi-section p,
    .pdf-rashi-section ul,
    .pdf-rashi-section li {{
        font-size: 11.3pt !important;
        font-weight: 700 !important;
        color: {INK_BLACK} !important;
        line-height: 1.76 !important;
    }}
    .pdf-graha-section .graha-card {{
        border-left: 5px solid {ORANGE} !important;
        border-top: 1.5px solid #E5C9A8 !important;
        border-right: 1.5px solid #E5C9A8 !important;
        border-bottom: 1.5px solid #E5C9A8 !important;
        border-radius: 8px !important;
        padding: 8px 12px !important;
        margin: 6px 0 !important;
        box-shadow: none !important;
        page-break-inside: auto !important;
        break-inside: auto !important;
    }}
    .pdf-graha-section .graha-card h3 {{
        font-size: 12.2pt !important;
        font-weight: 900 !important;
        color: {HEADER_NAVY} !important;
        margin: 0 0 5px 0 !important;
        page-break-after: avoid !important;
        break-after: avoid !important;
    }}
    .pdf-graha-section .graha-card > div:first-of-type {{
        padding: 5px 9px !important;
        margin-bottom: 5px !important;
        page-break-inside: avoid !important;
        break-inside: avoid !important;
        page-break-after: avoid !important;
        break-after: avoid !important;
    }}
    .pdf-graha-section .graha-card > div:last-of-type > strong {{
        display: inline-block;
        page-break-after: avoid !important;
        break-after: avoid !important;
    }}
    .pdf-graha-section .graha-card div,
    .pdf-graha-section .graha-card p {{
        font-size: 10.8pt !important;
        font-weight: 700 !important;
        color: {INK_BLACK} !important;
        line-height: 1.48 !important;
        margin-top: 1px !important;
        margin-bottom: 0 !important;
    }}
    .pdf-graha-section .graha-card strong {{
        font-weight: 900 !important;
        color: {ACCENT_CRIMSON} !important;
    }}
    .pdf-antardasha-inline > div,
    .pdf-antardasha-inline > div > div {{
        font-size: 11.2pt !important;
        font-weight: 700 !important;
        color: {INK_BLACK} !important;
        line-height: 1.74 !important;
    }}
    .pdf-antardasha-inline > div > div {{
        border-left-width: 5px !important;
        padding: 10px 14px !important;
    }}
    .pdf-antardasha-inline strong {{
        font-size: 11.6pt !important;
        font-weight: 900 !important;
        color: {HEADER_NAVY} !important;
    }}
    .pdf-pratyantar-section > div {{
        font-size: 11pt !important;
        font-weight: 700 !important;
        line-height: 1.7 !important;
    }}
    .pdf-pratyantar-section div[style*="linear-gradient"] {{
        background: linear-gradient(135deg, #0F1B66, #1E3A8A) !important;
        color: #FFFFFF !important;
        padding: 10px 14px !important;
        margin: 14px 0 10px !important;
        border-radius: 6px !important;
        page-break-after: avoid;
        break-after: avoid;
    }}
    .pdf-pratyantar-section div[style*="linear-gradient"] strong {{
        color: #FFFFFF !important;
        font-size: 11.8pt !important;
        font-weight: 900 !important;
    }}
    .pdf-pratyantar-section div[style*="linear-gradient"] span {{
        color: #F8FAFC !important;
        font-size: 10pt !important;
        font-weight: 700 !important;
        opacity: 1 !important;
    }}
    .pdf-pratyantar-section div[style*="border-left:3px solid #6A1B9A"] {{
        border-left: 5px solid #4A0E78 !important;
        background: #F5ECFC !important;
        padding: 10px 14px !important;
        margin-bottom: 9px !important;
        page-break-inside: avoid;
        break-inside: avoid;
    }}
    .pdf-pratyantar-section div[style*="border-left:3px solid #6A1B9A"] > strong {{
        color: #4A0E78 !important;
        font-size: 11.4pt !important;
        font-weight: 900 !important;
    }}
    .pdf-pratyantar-section div[style*="border-left:3px solid #6A1B9A"] > span {{
        color: {SLATE_INK} !important;
        font-size: 9.8pt !important;
        font-weight: 700 !important;
    }}
    .pdf-pratyantar-section div[style*="border-left:3px solid #6A1B9A"] > div {{
        color: {INK_BLACK} !important;
        font-size: 11pt !important;
        font-weight: 700 !important;
        line-height: 1.72 !important;
        margin-top: 6px !important;
    }}
    .pdf-ratna-section .ratna-section-title {{
        font-size: 14pt !important;
        font-weight: 900 !important;
        color: #3B126E !important;
        margin-bottom: 14px !important;
    }}
    .pdf-ratna-section .ratna-gem-card {{
        padding: 16px 14px !important;
        page-break-inside: avoid;
        break-inside: avoid;
    }}
    .pdf-ratna-section .ratna-gem-label {{
        font-size: 11pt !important;
        font-weight: 800 !important;
        color: {INK_BLACK} !important;
    }}
    .pdf-ratna-section .ratna-gem-name {{
        font-size: 12.8pt !important;
        font-weight: 900 !important;
        color: {HEADER_NAVY} !important;
        margin-bottom: 8px !important;
    }}
    .pdf-ratna-section .ratna-gem-desc {{
        font-size: 10.6pt !important;
        font-weight: 700 !important;
        color: {INK_BLACK} !important;
        line-height: 1.66 !important;
        text-align: justify !important;
    }}
    .pdf-ratna-section .ratna-remedies-title {{
        font-size: 13.2pt !important;
        font-weight: 900 !important;
        color: #8E1111 !important;
        margin: 0 0 12px !important;
        page-break-before: always;
        break-before: page;
        page-break-after: avoid;
        break-after: avoid;
    }}
    .pdf-ratna-section .ratna-remedy-card {{
        padding: 8px 13px !important;
        margin-bottom: 7px !important;
        border: 1.6px solid #CBD5E1 !important;
        page-break-inside: avoid;
        break-inside: avoid;
    }}
    .pdf-ratna-section .ratna-remedy-planet {{
        font-size: 11.6pt !important;
        font-weight: 900 !important;
        color: {HEADER_NAVY} !important;
        margin-bottom: 3px !important;
    }}
    .pdf-ratna-section .ratna-remedy-effects {{
        font-size: 10.3pt !important;
        font-weight: 700 !important;
        color: {INK_BLACK} !important;
        line-height: 1.52 !important;
        margin-bottom: 4px !important;
    }}
    .pdf-ratna-section .ratna-remedy-solution {{
        font-size: 10.3pt !important;
        font-weight: 800 !important;
        color: #0F4A23 !important;
        line-height: 1.5 !important;
        margin-bottom: 3px !important;
    }}
    .pdf-ratna-section .ratna-remedy-mantra {{
        font-size: 10.1pt !important;
        font-weight: 800 !important;
        color: #4A0E78 !important;
        font-style: normal !important;
        line-height: 1.48 !important;
    }}
    .pdf-ratna-section .ratna-closing {{
        font-size: 11pt !important;
        font-weight: 800 !important;
        color: #2E0D59 !important;
        margin-top: 4px !important;
        padding: 3px !important;
    }}

    /* Ensure embedded sub-module classes render crisp, dark, and bold */
    .ashtak-section p, .ashtak-legend {{
        color: {DARK_GREY} !important;
        font-weight: 600 !important;
    }}
    .ashtak-table td {{
        color: {DARK_GREY} !important;
        font-weight: 700 !important;
    }}
    .ashtak-table .zero-cell {{
        color: #475569 !important;
        font-weight: 600 !important;
    }}

    /* ── Kartari Yoga Page 3 Cohesive Styling ── */
    .pdf-kartari-wrap {{
        page-break-inside: avoid;
        break-inside: avoid;
        margin-top: 8px;
    }}
    .pdf-kartari-wrap .kartari-container {{
        background: #FFFDF9;
        border: 1.5px solid #DFC6A6;
        border-radius: 10px;
        padding: 10px 12px 12px;
    }}
    .pdf-kartari-wrap .kartari-title {{
        display: none;
    }}
    .pdf-kartari-wrap .kartari-subtitle {{
        text-align: center;
        font-size: 8.2pt;
        font-weight: 700;
        color: {SLATE_INK};
        margin-bottom: 8px;
    }}
    .pdf-kartari-wrap .kartari-summary {{
        display: flex;
        gap: 8px;
        justify-content: center;
        margin-bottom: 10px;
    }}
    .pdf-kartari-wrap .kartari-summary-item {{
        padding: 4px 13px;
        border-radius: 999px;
        font-size: 8pt;
        font-weight: 800;
    }}
    .pdf-kartari-wrap .kartari-summary-item.red {{ background: #FEE2E2; color: #991B1B; border: 1.5px solid #F87171; }}
    .pdf-kartari-wrap .kartari-summary-item.green {{ background: #DCFCE7; color: #14532D; border: 1.5px solid #4ADE80; }}
    .pdf-kartari-wrap .kartari-summary-item.yellow {{ background: #FEF3C7; color: #78350F; border: 1.5px solid #FBBF24; }}
    .pdf-kartari-wrap .kartari-summary-item.gray {{ background: #F1F5F9; color: #334155; border: 1.5px solid #CBD5E1; }}
    .pdf-kartari-wrap .kartari-grid {{
        display: grid;
        grid-template-columns: repeat(4, 1fr);
        gap: 7px;
    }}
    .pdf-kartari-wrap .kartari-house-card {{
        border-radius: 8px;
        padding: 7px 6px;
        text-align: center;
        border-width: 1.5px;
        page-break-inside: avoid;
        break-inside: avoid;
    }}
    .pdf-kartari-wrap .kartari-house-card.red {{ background: #FEF2F2; border-color: #F87171; }}
    .pdf-kartari-wrap .kartari-house-card.green {{ background: #ECFDF5; border-color: #4ADE80; }}
    .pdf-kartari-wrap .kartari-house-card.yellow {{ background: #FFFBEB; border-color: #FBBF24; }}
    .pdf-kartari-wrap .kartari-house-card.gray {{ background: #F8FAFC; border-color: #CBD5E1; }}
    .pdf-kartari-wrap .kartari-house-num {{
        font-size: 7.2pt;
        font-weight: 800;
        color: {ORANGE};
        margin-bottom: 1px;
    }}
    .pdf-kartari-wrap .kartari-house-name {{
        font-size: 8.2pt;
        font-weight: 800;
        color: {DARK_GREY};
        margin-bottom: 3px;
        line-height: 1.25;
    }}
    .pdf-kartari-wrap .kartari-house-planets {{
        font-size: 7.5pt;
        font-weight: 700;
        color: {SLATE_INK};
        margin-bottom: 4px;
        line-height: 1.25;
    }}
    .pdf-kartari-wrap .kartari-house-status {{
        font-size: 7pt;
        font-weight: 800;
        padding: 2px 9px;
        border-radius: 999px;
        display: inline-block;
    }}
    .pdf-kartari-wrap .kartari-house-status.red {{ background: #B91C1C; color: #FFFFFF; }}
    .pdf-kartari-wrap .kartari-house-status.green {{ background: #15803D; color: #FFFFFF; }}
    .pdf-kartari-wrap .kartari-house-status.yellow {{ background: #B45309; color: #FFFFFF; }}
    .pdf-kartari-wrap .kartari-house-status.gray {{ background: #475569; color: #FFFFFF; }}

    /* ── AI Life Report (Custom PDF Royal Antique-Gold Section after Dwadash Bhab) ── */
    .ai-life-pdf-wrap {{
        color: {INK_BLACK};
        font-family: 'Noto Sans Bengali', 'Noto Sans Devanagari', 'Nirmala UI', 'Vrinda', sans-serif;
        font-size: 11pt;
        font-weight: 700;
        line-height: 1.7;
    }}
    .ai-life-pdf-wrap .royal-header {{
        background: linear-gradient(135deg, #f8e6b8 0%, #f1d48a 52%, #e6bc5a 100%) !important;
        border: 2px solid #c69a3c !important;
        border-radius: 12px;
        padding: 15px 18px;
        margin-bottom: 14px;
        page-break-inside: avoid;
        break-inside: avoid;
    }}
    .ai-life-pdf-wrap .royal-title {{
        margin: 0 0 6px 0;
        color: #5d0b03 !important;
        font-size: 16.5pt !important;
        font-weight: 900 !important;
        line-height: 1.25;
    }}
    .ai-life-pdf-wrap .royal-sub {{
        margin: 0;
        color: #1f1400 !important;
        font-weight: 800 !important;
        font-size: 10.5pt !important;
    }}
    .ai-life-pdf-wrap .birth-grid {{
        display: grid;
        grid-template-columns: repeat(3, minmax(0, 1fr));
        gap: 8px;
        margin-top: 10px;
        padding-top: 10px;
        border-top: 1.4px solid rgba(93, 11, 3, 0.25);
    }}
    .ai-life-pdf-wrap .birth-pill {{
        background: rgba(255, 253, 245, 0.94);
        border: 1.2px solid #c69a3c;
        border-radius: 8px;
        padding: 6px 9px;
        font-size: 9.6pt !important;
        color: #1f1400 !important;
        font-weight: 800 !important;
    }}
    .ai-life-pdf-wrap .birth-pill small {{
        display: block;
        color: #5d0b03 !important;
        font-weight: 900 !important;
        font-size: 8pt !important;
        text-transform: uppercase;
    }}
    .ai-life-pdf-wrap .panel-card {{
        background: #fffdf7;
        border: 1.6px solid #c69a3c;
        border-radius: 10px;
        padding: 12px 14px;
        margin-bottom: 13px;
    }}
    .ai-life-pdf-wrap .panel-title {{
        margin: 0 0 9px 0;
        color: #5d0b03 !important;
        font-size: 12.6pt !important;
        font-weight: 900 !important;
        border-bottom: 1.8px solid #e6c675;
        padding-bottom: 4px;
        page-break-after: avoid;
        break-after: avoid;
    }}
    .ai-life-pdf-wrap .vedic-table {{
        width: 100%;
        border-collapse: collapse;
        font-size: 9.6pt !important;
        margin-bottom: 2px;
    }}
    .ai-life-pdf-wrap .vedic-table th {{
        background: #f8e6b8 !important;
        color: #5d0b03 !important;
        font-weight: 900 !important;
        text-align: left !important;
        padding: 6px 8px !important;
        border: 1.2px solid #c69a3c !important;
        font-size: 9.8pt !important;
    }}
    .ai-life-pdf-wrap .vedic-table td {{
        padding: 6px 8px !important;
        border: 1px solid #dcc07c !important;
        color: {INK_BLACK} !important;
        font-weight: 700 !important;
        text-align: left !important;
        vertical-align: top;
        font-size: 9.5pt !important;
        line-height: 1.48;
    }}
    .ai-life-pdf-wrap .vedic-table td strong {{
        color: #5d0b03 !important;
        font-weight: 900 !important;
    }}
    .ai-life-pdf-wrap .vedic-table tr {{
        page-break-inside: avoid;
        break-inside: avoid;
    }}
    .ai-life-pdf-wrap .vedic-table tr:nth-child(even) td {{
        background: #fff9ec !important;
    }}
    .ai-life-pdf-wrap .domain-card {{
        background: #fffdf7;
        border: 1.8px solid #c69a3c;
        border-radius: 10px;
        overflow: hidden;
        margin-bottom: 14px;
    }}
    .ai-life-pdf-wrap .domain-head {{
        background: linear-gradient(135deg, #f8e6b8, #efce7d) !important;
        padding: 9px 14px;
        border-bottom: 1.6px solid #c69a3c;
        display: flex;
        align-items: center;
        justify-content: space-between;
        gap: 10px;
        page-break-inside: avoid;
        break-inside: avoid;
        page-break-after: avoid;
        break-after: avoid;
    }}
    .ai-life-pdf-wrap .domain-head h2 {{
        margin: 0;
        color: #5d0b03 !important;
        font-size: 13pt !important;
        font-weight: 900 !important;
    }}
    .ai-life-pdf-wrap .domain-score-box {{
        display: flex;
        align-items: center;
        gap: 8px;
        flex-shrink: 0;
    }}
    .ai-life-pdf-wrap .tier-badge {{
        background: #5d0b03 !important;
        color: #fff6de !important;
        padding: 3px 10px;
        border-radius: 999px;
        font-size: 9pt !important;
        font-weight: 800 !important;
    }}
    .ai-life-pdf-wrap .score-num {{
        font-size: 11pt !important;
        font-weight: 900 !important;
        color: #1f1400 !important;
    }}
    .ai-life-pdf-wrap .score-bar-track {{
        height: 8px;
        background: #efe3c6;
        width: 100%;
    }}
    .ai-life-pdf-wrap .score-bar-fill {{
        height: 100%;
    }}
    .ai-life-pdf-wrap .domain-body {{
        padding: 12px 15px;
    }}
    .ai-life-pdf-wrap .domain-para {{
        margin: 0 0 9px 0;
        font-size: 11pt !important;
        font-weight: 700 !important;
        color: {INK_BLACK} !important;
        line-height: 1.72 !important;
        text-align: justify;
        page-break-inside: avoid;
        break-inside: avoid;
    }}
    .ai-life-pdf-wrap .remedy-box {{
        margin-top: 10px;
        padding: 9px 13px;
        background: #fef8e4;
        border-left: 5px solid #c6922c;
        border-radius: 6px;
        font-size: 10.8pt !important;
        font-weight: 800 !important;
        color: #3a2300 !important;
        line-height: 1.66 !important;
        page-break-inside: avoid;
        break-inside: avoid;
    }}
    .ai-life-pdf-wrap .desc-banner {{
        background: linear-gradient(135deg, #f8e6b8 0%, #f1d48a 52%, #e6bc5a 100%) !important;
        border: 1.8px solid #c69a3c !important;
        border-radius: 10px;
        padding: 12px 16px;
        margin: 14px 0 12px 0;
        page-break-inside: avoid;
        break-inside: avoid;
        page-break-after: avoid;
        break-after: avoid;
    }}
    .ai-life-pdf-wrap .desc-banner h2 {{
        margin: 0 0 4px 0;
        color: #5d0b03 !important;
        font-size: 13.5pt !important;
        font-weight: 900 !important;
    }}
    .ai-life-pdf-wrap .desc-banner p {{
        margin: 0;
        color: #1f1400 !important;
        font-weight: 800 !important;
        font-size: 10.2pt !important;
    }}
    .ai-life-pdf-wrap .sub-grid {{
        display: grid;
        grid-template-columns: repeat(2, minmax(0, 1fr));
        gap: 10px;
        margin-bottom: 10px;
    }}
    .ai-life-pdf-wrap .rule-card {{
        background: #fdf6e3;
        border: 1.4px solid #c69a3c;
        border-radius: 8px;
        padding: 10px 12px;
        page-break-inside: avoid;
        break-inside: avoid;
    }}
    .ai-life-pdf-wrap .rule-card h4 {{
        margin: 0 0 5px 0;
        color: #5d0b03 !important;
        font-weight: 900 !important;
        font-size: 10.6pt !important;
    }}
    .ai-life-pdf-wrap .rule-card p {{
        margin: 0;
        font-weight: 700 !important;
        font-size: 10.1pt !important;
        color: {INK_BLACK} !important;
        line-height: 1.62 !important;
    }}
    .ai-life-pdf-wrap .badge-shubh {{ border-left: 5px solid #14532D !important; }}
    .ai-life-pdf-wrap .badge-paap {{ border-left: 5px solid #991B1B !important; }}
    .ai-life-pdf-wrap .badge-mixed {{ border-left: 5px solid #B45309 !important; }}

    /* ── Stylish Table-Wise Shani Sade Sati & Dhaiya (sade_sati.json) ── */
    .ss-v2-wrap {{
        color: {INK_BLACK};
        font-family: 'Noto Sans Bengali', 'Noto Sans Devanagari', 'Nirmala UI', 'Vrinda', sans-serif;
    }}
    .ss-v2-empty {{
        text-align: center; padding: 18px; font-size: 11pt; font-weight: 700; color: {SLATE_INK};
        background: #FFF9F1; border: 1.5px solid #DFC6A6; border-radius: 8px;
    }}
    .ss-v2-hero {{
        background: linear-gradient(135deg, #0F1B66 0%, #1E295E 55%, #2D1B4E 100%) !important;
        border: 2px solid #D4A644 !important;
        border-radius: 11px;
        padding: 13px 16px;
        margin-bottom: 10px;
        page-break-inside: avoid;
        break-inside: avoid;
    }}
    .ss-v2-hero-title {{
        font-size: 13.8pt !important; font-weight: 900 !important;
        color: #FDE68A !important; margin-bottom: 2px;
    }}
    .ss-v2-hero-sub {{
        font-size: 9.2pt !important; font-weight: 700 !important;
        color: #E2E8F0 !important; margin-bottom: 10px;
    }}
    .ss-v2-stats {{
        display: grid; grid-template-columns: repeat(4, 1fr); gap: 8px;
    }}
    .ss-v2-stat {{
        background: rgba(255, 255, 255, 0.96) !important;
        border: 1.5px solid #E5C97B;
        border-radius: 8px;
        padding: 7px 9px;
        text-align: center;
    }}
    .ss-v2-stat-lbl {{
        display: block; font-size: 7.8pt !important; font-weight: 800 !important;
        color: #5D4037 !important; text-transform: uppercase; letter-spacing: 0.2px;
        margin-bottom: 2px;
    }}
    .ss-v2-stat-val {{
        display: block; font-size: 9.6pt !important; font-weight: 900 !important;
        color: {HEADER_NAVY} !important; line-height: 1.3;
    }}
    .ss-v2-stat.ss-stat-active {{
        background: #FEF2F2 !important; border-color: #DC2626 !important;
    }}
    .ss-v2-stat.ss-stat-active .ss-v2-stat-val {{
        color: #991B1B !important;
    }}
    .ss-v2-stat.ss-stat-safe {{
        background: #ECFDF5 !important; border-color: #16A34A !important;
    }}
    .ss-v2-stat.ss-stat-safe .ss-v2-stat-val {{
        color: #14532D !important;
    }}
    .ss-v2-cov {{
        font-size: 9pt !important; font-weight: 700 !important; color: #78350F !important;
        background: #FFFBEB; border: 1.2px solid #F59E0B; border-left: 4px solid #D97706;
        border-radius: 6px; padding: 6px 10px; margin-bottom: 9px; line-height: 1.45;
    }}
    .ss-v2-table, .ss-v2-guide-table {{
        width: 100%; border-collapse: collapse; margin-bottom: 12px;
        border: 1.8px solid #0F1B66;
    }}
    .ss-v2-table thead, .ss-v2-guide-table thead {{
        display: table-header-group;
    }}
    .ss-v2-table tr, .ss-v2-guide-table tr {{
        page-break-inside: avoid; break-inside: avoid;
    }}
    .ss-v2-table th {{
        background: linear-gradient(135deg, #0F1B66, #1E3A8A) !important;
        color: #FFFFFF !important; font-size: 8.6pt !important; font-weight: 800 !important;
        padding: 6.5px 5px !important; border: 1px solid #1E295E !important;
        text-align: center !important;
    }}
    .ss-v2-table td {{
        padding: 5.5px 5px !important; border: 1px solid #CBD5E1 !important;
        font-size: 8.7pt !important; font-weight: 700 !important;
        color: {INK_BLACK} !important; text-align: center !important;
        vertical-align: middle; line-height: 1.32;
    }}
    .ss-v2-table tbody tr:nth-child(even) td {{
        background: #F8FAFC;
    }}
    .ss-v2-table tr.ss-row-active td {{
        background: #FEF3C7 !important;
        border-top: 2px solid #D97706 !important;
        border-bottom: 2px solid #D97706 !important;
        color: #451A03 !important;
        font-weight: 800 !important;
    }}
    .ss-v2-table tr.ss-row-peak td {{
        background: #FFF1F2 !important;
    }}
    .ss-v2-table tr.ss-row-dhaiya td {{
        background: #F0FDFA !important;
    }}
    .ss-v2-table tr.ss-row-past td {{
        background: #F1F5F9 !important;
        color: #334155 !important;
    }}
    .ss-v2-table td.ss-rashi {{
        font-weight: 900 !important; color: {HEADER_NAVY} !important;
    }}
    .ss-v2-table td.ss-phase {{
        text-align: left !important; padding-left: 7px !important;
    }}
    .ss-phase-main {{
        font-weight: 800 !important; color: {INK_BLACK} !important; font-size: 8.7pt !important;
    }}
    .ss-phase-sub {{
        font-size: 7.6pt !important; font-weight: 700 !important; color: #475569 !important;
    }}
    .ss-v2-table td.ss-date {{
        white-space: nowrap; font-weight: 800 !important; font-size: 8.5pt !important;
    }}
    .ss-v2-table td.ss-dur {{
        white-space: nowrap; font-size: 8.4pt !important; font-weight: 700 !important;
    }}
    .ss-badge {{
        display: inline-block; padding: 2px 7px; border-radius: 999px;
        font-size: 7.8pt !important; font-weight: 800 !important; white-space: nowrap;
    }}
    .ss-badge-ss {{
        background: #9A1B0C !important; color: #FFFFFF !important;
    }}
    .ss-badge-dh {{
        background: #0F766E !important; color: #FFFFFF !important;
    }}
    .ss-st {{
        display: inline-block; padding: 2px 7px; border-radius: 999px;
        font-size: 7.6pt !important; font-weight: 800 !important; white-space: nowrap;
    }}
    .ss-st-active {{
        background: #DC2626 !important; color: #FFFFFF !important;
    }}
    .ss-st-past {{
        background: #CBD5E1 !important; color: #0F172A !important;
    }}
    .ss-st-upcoming {{
        background: #DBEAFE !important; color: #0F1B66 !important;
    }}
    .ss-v2-guide-head {{
        font-size: 12.2pt !important; font-weight: 900 !important;
        color: {HEADER_NAVY} !important;
        background: linear-gradient(90deg, #FFEAD2 0%, #FFF9F0 100%) !important;
        border-left: 5px solid {ORANGE} !important;
        border-bottom: 1.8px solid #E69A50 !important;
        border-radius: 5px;
        padding: 6px 12px;
        margin: 6px 0 8px;
        page-break-before: always;
        break-before: page;
        page-break-after: avoid;
        break-after: avoid;
    }}
    .ss-v2-guide-table th {{
        background: linear-gradient(135deg, #9A1B0C, #C2410C) !important;
        color: #FFFFFF !important; font-size: 9.8pt !important; font-weight: 800 !important;
        padding: 7px 9px !important; border: 1px solid #7C2D12 !important;
        text-align: left !important;
    }}
    .ss-v2-guide-table td {{
        padding: 8px 10px !important; border: 1.2px solid #D6BFA0 !important;
        text-align: left !important; vertical-align: top;
        font-size: 10.1pt !important; font-weight: 700 !important;
        color: {INK_BLACK} !important; line-height: 1.56 !important;
    }}
    .ss-v2-guide-table td.ss-g-phase {{
        width: 24%; background: #FFF8EE !important;
    }}
    .ss-v2-guide-table tr.ss-guide-peak td.ss-g-phase {{
        background: #FEE2E2 !important;
    }}
    .ss-v2-guide-table tr.ss-guide-dhaiya td.ss-g-phase {{
        background: #CCFBF1 !important;
    }}
    .ss-g-title {{
        font-size: 10.3pt !important; font-weight: 900 !important; color: {HEADER_NAVY} !important;
        margin-bottom: 2px;
    }}
    .ss-g-sub {{
        font-size: 8.6pt !important; font-weight: 700 !important; color: #5D4037 !important;
    }}
    .ss-v2-guide-table td.ss-g-rem {{
        color: #0F4A23 !important;
    }}
    .ss-v2-note {{
        background: #FFF3E0 !important; border: 1.8px solid #D97706 !important;
        border-left: 5px solid {ORANGE} !important;
        border-radius: 7px; padding: 9px 13px; margin-top: 8px;
        font-size: 10pt !important; font-weight: 700 !important;
        color: {INK_BLACK} !important; line-height: 1.6 !important;
        page-break-inside: avoid; break-inside: avoid;
    }}
    .ss-v2-note strong {{
        color: {ACCENT_CRIMSON} !important; font-weight: 900 !important;
    }}

    .footer {{
        margin-top: 10px; padding-top: 6px; border-top: 2px solid {ORANGE};
        text-align: center; font-size: 7.5pt; font-weight: 700; color: {SLATE_INK};
    }}
</style>
</head>
<body>

<div class="header">
    <div class="header-left">
        <h1>🌟 {t('pdf_title')}</h1>
        <div class="sub">{t('pdf_subtitle')}</div>
    </div>
    {top_right_html}
</div>
<hr class="divider">

<!-- ═══════════════ <!-- ═════════════ INVOCATORY SHLOKAS ═════════════ -->
<div class="shloka-section">
    <div class="shloka-outer-box">
        <div class="ganesh-image-container">
            {ganesh_image_html}
        </div>
        <div class="shloka-title">{t('pdf_shloka_title')}</div>

        <div class="shloka-block">
            <div class="shloka-text">
                {t('pdf_shloka_block1')}
            </div>
        </div>

        <div class="shloka-divider">{t('pdf_shloka_om')}</div>

        <div class="shloka-block">
            <div class="shloka-text">
                {t('pdf_shloka_block2')}
            </div>
        </div>

        <div class="shloka-footer-text">{t('pdf_shloka_footer')}</div>
    </div>
</div>
<!-- ═══════════════════════════════════════════ -->

<!-- ═══════════════ জন্মপত্ৰিকা TITLE ═══════════════ -->
<div class="patrika-title-section">
    <div class="patrika-ornament">❖  ॐ  ❖</div>
    <div class="patrika-main-title">{t('pdf_patrika_title')}</div>
</div>

<!-- ═══════════ প্ৰকাশিত নাম ও তথ্য ═══════════ -->
<div style="text-align:center;">
    <div class="patrika-info-card">
        <div class="patrika-published-label">{t('pdf_patrika_published')}</div>
        <div class="patrika-name">{user_name}</div>
        <div class="patrika-details">
            <b>{t('pdf_patrika_dob_label')}</b> <span>{user_dob_formatted}</span> &nbsp;&nbsp;|&nbsp;&nbsp; <b>{t('pdf_patrika_tob_label')}</b> <span>{user_tob}</span><br>
            <b>{t('pdf_patrika_place_label')}</b> <span>{user_place}</span>
        </div>
    </div>
</div>
<!-- ═══════════════════════════════════════════════════ -->

<!-- ═══════════════ PAGE BREAK → ২য় পৃষ্ঠা ═══════════════ -->
<div style="page-break-before: always;"></div>

<h2 class="section-heading">📋 {t('pdf_personal_info')}</h2>
<div class="info-grid">
    <div class="info-item"><b>{t('pdf_name')}:</b> {user_name}</div>
    <div class="info-item"><b>{t('pdf_gender')}:</b> {t('pdf_gender_female') if gender == "female" else t('pdf_gender_male')}</div>
    <div class="info-item"><b>{t('pdf_birth_place')}:</b> {user_place}</div>
    <div class="info-item"><b>{t('pdf_birth_date')}:</b> {user_dob_formatted}</div>
    <div class="info-item"><b>{t('pdf_birth_time')}:</b> {user_tob}</div>
    <div class="info-item"><b>{t('pdf_lagna')}:</b> {asc_rasi}</div>
    <div class="info-item"><b>{t('pdf_lagna_lord')}:</b> {lagna_lord}</div>
    <div class="info-item"><b>{t('pdf_moon_rashi')}:</b> {moon_rasi}</div>
    <div class="info-item"><b>{t('pdf_moon_rashi_lord')}:</b> {moon_rashi_lord}</div>
    <div class="info-item"><b>{t('pdf_rashi_yoga')}:</b> {panchanga.get('rashi_yoga', '—')}</div>
    <div class="info-item"><b>{t('pdf_nakshatra_yoga')}:</b> {panchanga.get('yoga', {}).get('name', '—')}</div>
    <div class="info-item"><b>{t('panchanga_varna')}:</b> {panchanga.get('varna', '—')}</div>
    <div class="info-item"><b>{t('panchanga_gana')}:</b> {panchanga.get('gana', '—')}</div>
    <div class="info-item"><b>{t('panchanga_yoni')}:</b> {panchanga.get('yoni', '—')}</div>
    <div class="info-item"><b>{t('panchanga_nadi')}:</b> {panchanga.get('nadi', '—')}</div>
    <div class="info-item"><b>{t('panchanga_jata_danda')}:</b> {panchanga.get('jata_danda', '—')}</div>
    <div class="info-item"><b>{t('panchanga_divaman')}:</b> {panchanga.get('divaman', '—')}</div>
    <div class="info-item"><b>{t('panchanga_ratriman')}:</b> {panchanga.get('ratriman', '—')}</div>
</div>
"""

    # Build body sections using string concatenation (not f-string inline conditionals)
    if _include('panchanga'):
        daily_pair_html = ""
        try:
            from datetime import datetime as _dt_cls
            from panchanga_data import get_daily_panchanga_for_pdf as _get_daily_pair
            _lat_val = lat
            _lon_val = lon
            _tz_val = 5.5 if tz_offset is None else float(tz_offset)
            if _lat_val is None or _lon_val is None:
                try:
                    from app import get_coordinates as _get_coords
                    _coords = _get_coords(user_place) if user_place else None
                    _lat_val, _lon_val = _coords if _coords else (26.1445, 91.7362)
                except Exception:
                    _lat_val, _lon_val = 26.1445, 91.7362
            _tob_clean = (user_tob or "12:00").strip()[:5]
            _dob_clean = (user_dob or "").strip()
            _birth_dt = None
            for _fmt in ("%Y-%m-%d %H:%M", "%d-%m-%Y %H:%M", "%d/%m/%Y %H:%M"):
                try:
                    _birth_dt = _dt_cls.strptime(f"{_dob_clean} {_tob_clean}", _fmt)
                    break
                except ValueError:
                    continue
            if _birth_dt:
                _pair = _get_daily_pair(_birth_dt, float(_lat_val), float(_lon_val), _tz_val, lang)
                _day_titles = {
                    'as': ("🌅 আজিৰ পঞ্চাঙ্গ", "🌄 অহাকালিৰ পঞ্চাঙ্গ"),
                    'bn': ("🌅 আজকের পঞ্চাঙ্গ", "🌄 আগামীকালের পঞ্চাঙ্গ"),
                    'hi': ("🌅 आज का पंचांग", "🌄 कल का पंचांग"),
                    'en': ("🌅 Birth Day Panchanga", "🌄 Next Day Panchanga"),
                }
                _t_left, _t_right = _day_titles.get(lang, _day_titles['as'])

                def _render_dp_col(info, head_title, col_cls):
                    return (
                        f'<div class="dp-col {col_cls}">'
                        f'<div class="dp-col-head"><span>{head_title}</span><span class="dp-col-date">{info["date_str"]}</span></div>'
                        f'<div class="dp-col-body">'
                        f'<div class="dp-line dp-c-sr"><span class="dp-lbl">☀️ {t("panchanga_sunrise")}:</span> <span class="dp-val">{info["sunrise"]}</span></div>'
                        f'<div class="dp-line dp-c-ss"><span class="dp-lbl">🌇 {t("panchanga_sunset")}:</span> <span class="dp-val">{info["sunset"]}</span></div>'
                        f'<div class="dp-line dp-c-vr"><span class="dp-lbl">📅 {t("panchanga_vaar")}:</span> <span class="dp-val">{info["vaar"]}</span></div>'
                        f'<div class="dp-line dp-c-ti"><span class="dp-lbl">🌙 {t("panchanga_tithi")}:</span> <span class="dp-val">{info["tithi_name"]}</span><span class="dp-time-sub">⏰ {info["tithi_from"]} – {info["tithi_to"]}</span></div>'
                        f'<div class="dp-line dp-c-nk"><span class="dp-lbl">⭐ {t("panchanga_nakshatra")}:</span> <span class="dp-val">{info["nak_name"]}</span><span class="dp-time-sub">⏰ {info["nak_from"]} – {info["nak_to"]}</span></div>'
                        f'<div class="dp-line dp-c-yg"><span class="dp-lbl">🕉️ {t("panchanga_yoga")}:</span> <span class="dp-val">{info["yoga_name"]}</span><span class="dp-time-sub">⏰ {info["yoga_from"]} – {info["yoga_to"]}</span></div>'
                        f'<div class="dp-line dp-c-kr"><span class="dp-lbl">🔱 {t("panchanga_karana")}:</span> <span class="dp-val">{info["karana_name"]}</span><span class="dp-time-sub">⏰ {info["karana_from"]} – {info["karana_to"]}</span></div>'
                        f'</div></div>'
                    )

                daily_pair_html = (
                    '<div class="daily-panchanga-pair">'
                    + _render_dp_col(_pair["today"], _t_left, "dp-today")
                    + _render_dp_col(_pair["tomorrow"], _t_right, "dp-tomorrow")
                    + '</div>'
                )
        except Exception:
            daily_pair_html = ""

        html += '<h2 class="section-heading">🕉️ ' + t('pdf_panchanga_section') + '</h2><div class="p-grid">' + panchanga_html + '</div>' + daily_pair_html

    # ═══════════════ PAGE BREAK → ৩য় পৃষ্ঠা (গ্ৰহৰ অৱস্থান + কৰ্তৰী যোগ) ═══════════════
    if _include('planets_table') or _include('kartari'):
        html += '<div style="page-break-before: always;"></div>'

    if _include('planets_table'):
        html += '<h2 class="section-heading" style="margin-top:4px;">🪐 ' + t('pdf_planets_section') + '</h2><table class="planets-table"><thead><tr><th>' + t('pdf_planet_col') + '</th><th>' + t('pdf_rashi_col') + '</th><th>' + t('pdf_degree_col') + '</th><th>' + t('pdf_nakshatra_col') + '</th><th>' + t('pdf_nak_lord_col') + '</th><th>' + t('pdf_state_col') + '</th></tr></thead><tbody>' + planet_rows + '</tbody></table>'

    if _include('kartari'):
        html += '<div class="pdf-kartari-wrap">'
        html += '<h2 class="section-heading" style="margin:10px 0 8px;">🔮 ' + t('pdf_kartari_section') + '</h2>' + kartari_html
        html += '</div>'

    # ═══════════════ PAGE BREAK → ৪ৰ্থ পৃষ্ঠা (জন্ম কুণ্ডলী) ═══════════════
    if _include('kundli_chart'):
        html += '<div style="page-break-before: always;"></div>'
        html += '<h2 class="section-heading">📊 ' + t('pdf_kundli_section') + '</h2>'
        html += '<div class="chart-large-page3">' + d1_svg + '</div>'
        # Patrika text below D1 chart
        if patrika_text:
            patrika_html = patrika_text.replace('\n', '<br>')
            html += '<div style="margin:10px 0;padding:11px 15px;background:linear-gradient(135deg,#FFFBEB,#FFF3E0);border:2px solid #D97706;border-radius:8px;font-size:9.1pt;font-weight:700;color:#0F172A;line-height:1.82;text-align:justify;font-family:\'Noto Sans Bengali\',\'Noto Sans Devanagari\',\'Nirmala UI\',sans-serif;">' + patrika_html + '</div>'

    # ═══════════════ PAGE BREAK → ৫ম পৃষ্ঠা (বিভাগীয় কুণ্ডলী — ৪টা প্ৰতি পৃষ্ঠা A4) ═══════════════
    if _include('varga_charts') and varga_pages_html:
        html += varga_pages_html

    shani_sare_sati_html = _render_shani_sare_sati_html(moon_rasi, planets_data, user_dob, lang=lang)
    if _include('shani_sare_sati'):
        html += '<div style="page-break-before: always;"></div>'
        html += '<h2 class="section-heading reading-heading">🌑 ' + t('pdf_shani_section') + '</h2><div class="pdf-reading-section pdf-sadesati-section">' + shani_sare_sati_html + '</div>'

    if _include('dosha'):
        html += '<div style="page-break-before: always;"></div>'
        html += '<h2 class="section-heading">⚠️ ' + t('pdf_dosha_section') + '</h2>' + dosha_html

    if _include('yoga'):
        html += '<h2 class="section-heading">✨ ' + t('pdf_yoga_section') + '</h2>' + yoga_html

    if _include('sannari'):
        html += '<h2 class="section-heading">🌀 ' + t('pdf_sannari_section') + '</h2>' + sannari_html

    if _include('navatara') or _include('tripap'):
        html += '<div class="navatara-tripap-page">'
        if _include('navatara'):
            html += '<h2 class="section-heading nt-page-heading">🌀 ' + t('pdf_navatara_section') + '</h2>' + navatara_html
        if _include('navatara') and _include('tripap'):
            html += '<div class="nt-tripap-gap"></div>'
        if _include('tripap'):
            html += '<h2 class="section-heading nt-page-heading">☠️ ' + t('pdf_tripap_section') + '</h2>' + tripap_html
        html += '</div>'

    if _include('graha_maitri'):
        html += '<div style="page-break-before: always;"></div>'
        html += '<h2 class="section-heading">🤝 ' + t('pdf_graha_maitri_section') + '</h2>' + graha_maitri_html

    if _include('ashtakavarga'):
        html += '<div style="page-break-before: always;"></div>'
        html += '<h2 class="section-heading">🔢 ' + t('pdf_ashtakavarga_section') + '</h2>' + ashtakavarga_html

    if _include('prastara_ashtakavarga'):
        html += '<div style="page-break-before: always;"></div>'
        html += '<h2 class="section-heading">📋 ' + t('pdf_prastara_ashtakavarga_section') + '</h2>' + prastara_ashtakavarga_html

    if _include('nakshatra_phala'):
        html += '<h2 class="section-heading reading-heading">🌟 ' + t('pdf_nakshatra_phala_section') + '</h2><div class="pdf-reading-section pdf-prose-section">' + nakshatra_phala_html + '</div>'

    if your_characteristics_html and _include('your_characteristics'):
        html += '<h2 class="section-heading reading-heading">✨ ' + t('pdf_your_characteristics_section') + '</h2><div class="pdf-reading-section pdf-prose-section">' + your_characteristics_html + '</div>'

    if your_nature_html and _include('your_nature'):
        html += '<h2 class="section-heading reading-heading">👤 ' + t('pdf_your_nature_section') + '</h2><div class="pdf-reading-section pdf-prose-section">' + your_nature_html + '</div>'

    if _include('lagna_phala'):
        html += '<h2 class="section-heading reading-heading">🌅 ' + t('pdf_lagna_phala_section') + '</h2><div class="pdf-reading-section pdf-prose-section">' + lagna_phala_html + '</div>'

    if _include('rashi_phala'):
        html += '<h2 class="section-heading reading-heading">🌙 ' + t('pdf_rashi_phala_section') + '</h2><div class="pdf-reading-section pdf-rashi-section">' + rashi_phala_html + '</div>'

    if _include('graha_bichar'):
        html += '<h2 class="section-heading reading-heading">🪐 ' + t('pdf_graha_bichar_section') + '</h2><div class="pdf-reading-section pdf-graha-section">' + graha_bichar_html + '</div>'

    if _include('dwadash_bhab_phala'):
        html += '<div style="page-break-before: always;"></div>'
        html += '<h2 class="section-heading reading-heading">🏠 ' + t('pdf_dwadash_section') + '</h2><div class="pdf-reading-section pdf-dwadash-section">' + dwadash_html + '</div>'

    if ai_life_report_html and selected_sections and 'ai_life_report' in selected_sections:
        html += '<div style="page-break-before: always;"></div>'
        html += '<div class="ai-life-pdf-wrap">' + ai_life_report_html + '</div>'

    if vimsottari_summary and _include('dasha_summary'):
        html += '<h2 class="section-heading">📊 ' + t('pdf_dasha_summary_section') + '</h2><div style="background:#FFF8EE;border-left:5px solid #D84315;padding:12px 16px;font-size:9.2pt;font-weight:600;color:#0F172A;line-height:1.8;border-radius:6px;margin-bottom:10px;text-align:justify;font-family:\'Noto Sans Bengali\',\'Noto Sans Devanagari\',\'Nirmala UI\',sans-serif;">' + vimsottari_summary.replace('\n', '<br>') + '</div>'
        html += '<table class="dasha-table"><thead><tr><th>' + t('pdf_dasha_mahadasha') + '</th><th>' + t('pdf_dasha_start') + '</th><th>' + t('pdf_dasha_end') + '</th><th>' + t('pdf_dasha_first3') + '</th></tr></thead><tbody>' + dasha_rows + '</tbody></table>'
    elif _include('dasha_summary'):
        html += '<h2 class="section-heading">⏳ ' + t('pdf_dasha_summary_section') + '</h2><table class="dasha-table"><thead><tr><th>' + t('pdf_dasha_mahadasha') + '</th><th>' + t('pdf_dasha_start') + '</th><th>' + t('pdf_dasha_end') + '</th><th>' + t('pdf_dasha_first3') + '</th></tr></thead><tbody>' + dasha_rows + '</tbody></table>'

    if _include('dasha_full'):
        html += '<h2 class="section-heading">⏳ ' + t('pdf_dasha_full_section') + '</h2>' + full_dasha_html

    if _include('dasha_predictions'):
        html += '<h2 class="section-heading reading-heading">📝 ' + t('pdf_dasha_predictions_section') + '</h2><div class="pdf-reading-section pdf-antardasha-section">' + dasha_predictions_html + '</div>'

    # Language-specific font for content text
    if lang == 'hi':
        content_font = "'Noto Sans Devanagari', 'Noto Sans Bengali', sans-serif"
    elif lang == 'bn':
        content_font = "'Noto Sans Bengali', 'Nirmala UI', sans-serif"
    else:
        content_font = "'Noto Sans Bengali', 'Nirmala UI', sans-serif"

    if _include('antardasha_phala'):
        html += '<h2 class="section-heading reading-heading">📖 ' + t('pdf_antardasha_section') + '</h2>'
        html += f'<div class="pdf-reading-section pdf-antardasha-inline" style="font-family:{content_font};font-size:11.2pt;font-weight:700;color:{INK_BLACK};line-height:1.74;">' + antardasha_phala_html + '</div>'
    
    if _include('pratyantar_dasha'):
        html += '<div style="page-break-before: always;"></div>'
        html += '<h2 class="section-heading reading-heading">🔮 ' + t('pdf_pratyantar_section') + '</h2>'
        html += f'<div class="pdf-reading-section pdf-pratyantar-section" style="font-family:{content_font};font-size:11pt;font-weight:700;color:{INK_BLACK};line-height:1.72;">' + pratyantar_dasha_html + '</div>'

    if _include('ratna'):
        html += '<div style="page-break-before: always;"></div>'
        html += '<h2 class="section-heading reading-heading">💎 ' + t('pdf_ratna_section') + '</h2><div class="pdf-reading-section pdf-ratna-section">' + ratna_html + '</div>'

    if _include('ai'):
        html += ai_html

    html += f"""
<div class="footer">
</div>

</body>
</html>"""

    # ── Build Astrologer Footer HTML for Playwright footer_template ──
    astro_footer_html = ""
    if astrologer_profile:
        name = astrologer_profile.get('astrologer_name', '').strip()
        mob = astrologer_profile.get('mobile', '').strip()
        parts = []
        if name:
            parts.append(f'<span style="font-weight:800;color:#D84315;font-size:8.5px;">{name}</span>')
        if mob:
            parts.append(f'<span style="font-weight:800;color:#0F1B66;font-size:8.5px;">📞 {mob}</span>')
        if parts:
            astro_footer_html = ' &nbsp;|&nbsp; '.join(parts)

    return html, astro_footer_html


def generate_pdf_report(
    user_name: str, user_dob: str, user_tob: str, user_place: str,
    planets_data: list, panchanga: dict, dosha_results: list,
    yoga_results: list, dasa_data: list, ai_interpretation: str = "",
    all_vargas: dict = None, tripap_data: dict = None,
    tripap_ages: list = None, asc_rasi: str = "",
    all_dasha_predictions: list = None,
    sannari_html: str = "",
    navatara_html: str = "",
    nakshatra_phala_html: str = "",
    lagna_phala_html: str = "",
    rashi_phala_html: str = "",
    graha_bichar_html: str = "",
    antardasha_phala_html: str = "",
    dwadash_html: str = "",
    vimsottari_summary: str = "",
    selected_sections: list = None,
    lagna_lord: str = "",
    moon_rashi_lord: str = "",
    moon_rasi: str = "",
    gender: str = "male",
    astrologer_profile: dict = None,
    patrika_text: str = "",
    pratyantar_dasha_html: str = "",
    graha_maitri_html: str = "",
    kartari_html: str = "",
    ashtakavarga_html: str = "",
    prastara_ashtakavarga_html: str = "",
    ratna_html: str = "",
    your_nature_html: str = "",
    your_characteristics_html: str = "",
    lang: str = "as",
    lat: float = None,
    lon: float = None,
    tz_offset: float = 5.5,
    chart_style: str = "bengali",
    ai_life_report_html: str = ""
) -> bytes:
    """
    Generate a complete professional PDF astrology report.
    Uses Playwright (Chromium) via subprocess for perfect text rendering.
    Returns PDF as bytes.
    lang: language code ('as', 'bn', 'hi', 'en')
    chart_style: 'bengali' (default) or 'north' (North Indian Diamond)
    """
    html_content, astro_footer_html = _build_html(
        user_name, user_dob, user_tob, user_place,
        planets_data, panchanga, dosha_results,
        yoga_results, dasa_data, ai_interpretation,
        all_vargas, tripap_data, tripap_ages, asc_rasi,
        all_dasha_predictions, sannari_html, navatara_html,
        nakshatra_phala_html, lagna_phala_html, rashi_phala_html,
        graha_bichar_html=graha_bichar_html,
        antardasha_phala_html=antardasha_phala_html,
        dwadash_html=dwadash_html,
        vimsottari_summary=vimsottari_summary,
        selected_sections=selected_sections,
        lagna_lord=lagna_lord,
        moon_rashi_lord=moon_rashi_lord,
        moon_rasi=moon_rasi,
        gender=gender,
        astrologer_profile=astrologer_profile,
        patrika_text=patrika_text,
        pratyantar_dasha_html=pratyantar_dasha_html,
        graha_maitri_html=graha_maitri_html,
        kartari_html=kartari_html,
        ashtakavarga_html=ashtakavarga_html,
        prastara_ashtakavarga_html=prastara_ashtakavarga_html,
        ratna_html=ratna_html,
        your_nature_html=your_nature_html,
        your_characteristics_html=your_characteristics_html,
        lang=lang,
        lat=lat,
        lon=lon,
        tz_offset=tz_offset,
        chart_style=chart_style,
        ai_life_report_html=ai_life_report_html
    )

    # Write HTML to temp file, call pdf_worker.py in subprocess, read PDF back
    worker_script = os.path.join(os.path.dirname(__file__), 'pdf_worker.py')
    python_exe = sys.executable

    with tempfile.NamedTemporaryFile(mode='w', suffix='.html', encoding='utf-8', delete=False) as html_file:
        html_file.write(html_content)
        html_path = html_file.name

    pdf_path = html_path + '.pdf'

    # Write astrologer footer to temp file if present
    footer_path = None
    if astro_footer_html:
        footer_file = tempfile.NamedTemporaryFile(mode='w', suffix='.html', encoding='utf-8', delete=False)
        footer_file.write(astro_footer_html)
        footer_file.close()
        footer_path = footer_file.name

    try:
        cmd = [python_exe, worker_script, html_path, pdf_path]
        if footer_path:
            cmd.append(footer_path)
        result = subprocess.run(
            cmd,
            capture_output=True, text=True, timeout=120
        )
        if result.returncode != 0:
            raise RuntimeError(f"PDF worker failed: {result.stderr}")

        with open(pdf_path, 'rb') as f:
            pdf_bytes = f.read()
        return pdf_bytes
    finally:
        # Clean up temp files
        for path in [html_path, pdf_path, footer_path]:
            if path:
                try:
                    os.unlink(path)
                except OSError:
                    pass
