"""
KP Astrology PDF Generator (কৃষ্ণমূৰ্তি পদ্ধতি PDF)
====================================================
Generates professional, multi-page Janmakundali PDFs for KP Astrology.

Uses Playwright (Chromium) via subprocess for perfect Unicode font
rendering of Assamese, Bengali, Hindi, and English text.

Four PDF modes are supported via `dasha_mode`:
  - 'none'        : No dasha section (compact natal-only report, ~6 pages)
  - '3level'      : Mahadasha + Antardasha + Pratyantardasha (no Sookshma, ~12 pages)
  - '4level'      : All 4 levels MD + AD + PD + SD (full, ~30 pages, systematic compact tables)
  - 'custom'      : Caller selects which sections to include (cover, info, planets, cusps, sigs, preds, rp, dasha_3, dasha_4, etc.)

Author: Dhrubatara AI — KP Astrology Module
Version: 2.0.0 (multi-mode + section selection + DD/MM/YY dates + neutral branding)
"""

import io
import os
import sys
import subprocess
import tempfile
import base64
import re as _re_mod
from datetime import datetime
from typing import Dict, List, Optional, Set

# ═══════════════════════════════════════════════════════════════
# COLOR CONSTANTS
# ═══════════════════════════════════════════════════════════════
ORANGE = '#D84315'
DEEP_BLUE = '#0F1B66'
DARK_GREY = '#0F172A'
SLATE_INK = '#1E293B'
LIGHT_BG = '#FFF8EE'
WHITE = '#FFFFFF'
RED = '#B71C1C'
GREEN = '#14532D'
PURPLE = '#4A148C'
GOLD = '#9A6700'

# ═══════════════════════════════════════════════════════════════
# FONT FAMILIES BY LANGUAGE
# ═══════════════════════════════════════════════════════════════
FONT_FAMILIES = {
    'as': "'Noto Sans Bengali', 'Kalpurush', 'Nirmala UI', sans-serif",
    'bn': "'Noto Sans Bengali', 'SiyamRupali', 'Kalpurush', sans-serif",
    'hi': "'Noto Sans Devanagari', 'Nirmala UI', 'Mangal', 'Lohit Devanagari', sans-serif",
    'en': "'Noto Sans', 'Arial', 'Helvetica', sans-serif",
}

def get_font_family(lang: str) -> str:
    """Get the appropriate font-family CSS string for a language."""
    return FONT_FAMILIES.get(lang, FONT_FAMILIES['en'])


# ═══════════════════════════════════════════════════════════════
# DATE / SECTION HELPERS
# ═══════════════════════════════════════════════════════════════

def _short_date(date_str: str) -> str:
    """Convert 'DD/MM/YYYY' or 'YYYY-MM-DD' → 'DD/MM/YY' (5 chars, compact).
    Falls back to original string if not parseable."""
    if not date_str:
        return ''
    s = str(date_str).strip()
    # DD/MM/YYYY → DD/MM/YY
    m = _re_mod.match(r'^(\d{1,2})/(\d{1,2})/(\d{4})$', s)
    if m:
        return f"{int(m.group(1)):02d}/{int(m.group(2)):02d}/{m.group(3)[-2:]}"
    # YYYY-MM-DD → DD/MM/YY
    m = _re_mod.match(r'^(\d{4})-(\d{1,2})-(\d{1,2})$', s)
    if m:
        return f"{int(m.group(3)):02d}/{int(m.group(2)):02d}/{m.group(1)[-2:]}"
    return s


def _short_date_range(start: str, end: str) -> str:
    """Render a DD/MM/YY → DD/MM/YY range."""
    s = _short_date(start)
    e = _short_date(end)
    return f"{s} → {e}"


# Section identifiers used by `custom` mode
SECTION_COVER = 'cover'
SECTION_INFO = 'info'
SECTION_PLANETS = 'planets'
SECTION_CUSPS = 'cusps'
SECTION_SIGNIFICATORS = 'significators'
SECTION_PREDICTIONS = 'predictions'
SECTION_RULING = 'ruling'
SECTION_DASHA_3 = 'dasha_3'   # MD + AD + PD only
SECTION_DASHA_4 = 'dasha_4'   # MD + AD + PD + SD

ALL_SECTIONS = [
    SECTION_COVER, SECTION_INFO, SECTION_PLANETS, SECTION_CUSPS,
    SECTION_SIGNIFICATORS, SECTION_PREDICTIONS, SECTION_RULING,
    SECTION_DASHA_3, SECTION_DASHA_4,
]

PRESET_MODES = {
    'none':   [SECTION_COVER, SECTION_INFO, SECTION_PLANETS, SECTION_CUSPS,
               SECTION_SIGNIFICATORS, SECTION_PREDICTIONS, SECTION_RULING],
    '3level': [SECTION_COVER, SECTION_INFO, SECTION_PLANETS, SECTION_CUSPS,
               SECTION_SIGNIFICATORS, SECTION_PREDICTIONS, SECTION_RULING,
               SECTION_DASHA_3],
    '4level': [SECTION_COVER, SECTION_INFO, SECTION_PLANETS, SECTION_CUSPS,
               SECTION_SIGNIFICATORS, SECTION_PREDICTIONS, SECTION_RULING,
               SECTION_DASHA_4],
}


# ═══════════════════════════════════════════════════════════════
# I18N LABELS FOR PDF
# ═══════════════════════════════════════════════════════════════

PDF_LABELS = {
    'en': {
        'title': 'KP Astrology — Janmakundali',
        'subtitle': 'Krishnamurti Paddhati — Cuspal Sub-Lord Analysis',
        'birth_details': 'Birth Details',
        'name': 'Name', 'dob': 'Date of Birth', 'tob': 'Time of Birth',
        'place': 'Place', 'lat': 'Lat', 'lon': 'Lon',
        'ascendant': 'Ascendant (Lagna)', 'ayanamsa': 'KP Ayanamsa',
        'moon_nak': 'Moon Nakshatra', 'birth_dasha': 'Birth Dasha',
        'planet_positions': 'Planet Positions (KP Sidereal)',
        'col_planet': 'Planet', 'col_sign': 'Sign', 'col_deg': 'Deg',
        'col_house': 'H', 'col_star_lord': 'Star Lord',
        'col_sub_lord': 'Sub Lord', 'col_sub_sub_lord': 'Sub-Sub Lord',
        'col_retro': 'R',
        'cuspal_lords': 'Cuspal Sub-Lords (CSL)',
        'col_cusp': 'Cusp', 'col_cusp_deg': 'Cusp Deg',
        'col_nak': 'Nakshatra',
        'significators': '4-Level KP Significators',
        'col_level1': 'L1: Nak of Occupant',
        'col_level2': 'L2: Occupant',
        'col_level3': 'L3: Nak of House Lord',
        'col_level4': 'L4: House Lord',
        'col_all': 'All Houses',
        'predictions': 'KP Predictions by Cuspal Sub-Lord',
        'csl_label': 'CSL',
        'verdict': 'Verdict',
        'confidence': 'Confidence',
        'ruling_planets': 'Ruling Planets (RP)',
        'rp_day_lord': 'Day Lord',
        'rp_lagna_star': 'Lagna Star Lord',
        'rp_lagna_sign': 'Lagna Sign Lord',
        'rp_moon_star': 'Moon Star Lord',
        'rp_moon_sign': 'Moon Sign Lord',
        'dasha_title': 'Vimshottari Dasha — All 4 Levels',
        'dasha_md': 'Mahadasha',
        'dasha_ad': 'Bhukti',
        'col_pd': 'Pratyantar',
        'col_sd': 'Sookshma',
        'dasha_start': 'Start',
        'dasha_end': 'End',
        'dasha_dur': 'Duration',
        'balance': 'Balance at Birth',
        'footer': 'KP Astrology Report — Krishnamurti Paddhati',
        'page': 'Page',
        'of': 'of',
        'promised': 'STRONGLY PROMISED',
        'likely': 'LIKELY PROMISED',
        'delayed': 'DELAYED BUT POSSIBLE',
        'denied': 'DENIED / CHALLENGING',
        'mixed': 'MIXED INDICATIONS',
        'conf_high': 'HIGH',
        'conf_medium': 'MEDIUM',
        'conf_low': 'LOW',
    },
    'as': {
        'title': 'KP জ্যোতিষ — জন্মকুণ্ডলী',
        'subtitle': 'কৃষ্ণমূৰ্তি পদ্ধতি — কাস্পাল উপ-অধিপতি বিশ্লেষণ',
        'birth_details': 'জন্মৰ তথ্য',
        'name': 'নাম', 'dob': 'জন্ম তাৰিখ', 'tob': 'জন্ম সময়',
        'place': 'জন্ম স্থান', 'lat': 'অক্ষাংশ', 'lon': 'দ্ৰাঘিমাংশ',
        'ascendant': 'লগ্ন', 'ayanamsa': 'KP অয়নাংশ',
        'moon_nak': 'চন্দ্ৰ নক্ষত্ৰ', 'birth_dasha': 'জন্ম দশা',
        'planet_positions': 'গ্ৰহ অৱস্থান (KP নিৰয়ণ)',
        'col_planet': 'গ্ৰহ', 'col_sign': 'ৰাশি', 'col_deg': 'ডিগ্ৰী',
        'col_house': 'ঘৰ', 'col_star_lord': 'নক্ষত্ৰপতি',
        'col_sub_lord': 'উপ-অধিপতি', 'col_sub_sub_lord': 'উপ-উপ-অধিপতি',
        'col_retro': 'বক্ৰী',
        'cuspal_lords': 'কাস্পাল উপ-অধিপতি (CSL)',
        'col_cusp': 'কাস্প', 'col_cusp_deg': 'কাস্প ডিগ্ৰী',
        'col_nak': 'নক্ষত্ৰ',
        'significators': '৪-স্তৰীয় KP সূচক',
        'col_level1': 'স্তৰ ১: অধিবাসীৰ নক্ষত্ৰ',
        'col_level2': 'স্তৰ ২: অধিবাসী',
        'col_level3': 'স্তৰ ৩: ঘৰপতিৰ নক্ষত্ৰ',
        'col_level4': 'স্তৰ ৪: ঘৰপতি',
        'col_all': 'সকলো ঘৰ',
        'predictions': 'কাস্পাল উপ-অধিপতিৰ দ্বাৰা KP ভৱিষ্যবাণী',
        'csl_label': 'CSL',
        'verdict': 'ৰায়',
        'confidence': 'বিশ্বাসযোগ্যতা',
        'ruling_planets': 'শাসক গ্ৰহ (RP)',
        'rp_day_lord': 'বাৰপতি',
        'rp_lagna_star': 'লগ্ন নক্ষত্ৰপতি',
        'rp_lagna_sign': 'লগ্ন ৰাশিপতি',
        'rp_moon_star': 'চন্দ্ৰ নক্ষত্ৰপতি',
        'rp_moon_sign': 'চন্দ্ৰ ৰাশিপতি',
        'dasha_title': 'বিংশোত্তৰী দশা — চাৰিস্তৰীয়',
        'dasha_md': 'মহাদশা',
        'dasha_ad': 'ভুক্তি',
        'col_pd': 'প্ৰত্যন্তৰ',
        'col_sd': 'সূক্ষ্ম',
        'dasha_start': 'আৰম্ভ',
        'dasha_end': 'শেষ',
        'dasha_dur': 'সময়কাল',
        'balance': 'জন্মৰ সময়ত অৱশিষ্ট',
        'footer': 'KP জ্যোতিষ প্ৰতিবেদন — কৃষ্ণমূৰ্তি পদ্ধতি',
        'page': 'পৃষ্ঠা',
        'of': 'ৰ',
        'promised': 'দৃঢ়ভাৱে সম্ভৱ',
        'likely': 'সম্ভাৱনা প্ৰবল',
        'delayed': 'বিলম্বিত কিন্তু সম্ভৱ',
        'denied': 'অস্বীকৃত / কঠিন',
        'mixed': 'মিশ্ৰিত ইংগিত',
        'conf_high': 'উচ্চ',
        'conf_medium': 'মধ্যম',
        'conf_low': 'নিম্ন',
    },
    'bn': {
        'title': 'KP জ্যোতিষ — জন্মকুণ্ডলী',
        'subtitle': 'কৃষ্ণমূর্তি পদ্ধতি — কাস্পাল উপ-অধিপতি বিশ্লেষণ',
        'birth_details': 'জন্মের তথ্য',
        'name': 'নাম', 'dob': 'জন্ম তারিখ', 'tob': 'জন্ম সময়',
        'place': 'জন্ম স্থান', 'lat': 'অক্ষাংশ', 'lon': 'দ্রাঘিমাংশ',
        'ascendant': 'লগ্ন', 'ayanamsa': 'KP অয়নাংশ',
        'moon_nak': 'চন্দ্র নক্ষত্র', 'birth_dasha': 'জন্ম দশা',
        'planet_positions': 'গ্রহ অবস্থান (KP নিরয়ণ)',
        'col_planet': 'গ্রহ', 'col_sign': 'রাশি', 'col_deg': 'ডিগ্রী',
        'col_house': 'ঘর', 'col_star_lord': 'নক্ষত্রপতি',
        'col_sub_lord': 'উপ-অধিপতি', 'col_sub_sub_lord': 'উপ-উপ-অধিপতি',
        'col_retro': 'বক্রী',
        'cuspal_lords': 'কাস্পাল উপ-অধিপতি (CSL)',
        'col_cusp': 'কাস্প', 'col_cusp_deg': 'কাস্প ডিগ্রী',
        'col_nak': 'নক্ষত্র',
        'significators': '৪-স্তরীয় KP সূচক',
        'col_level1': 'স্তর ১: অধিবাসীর নক্ষত্র',
        'col_level2': 'স্তর ২: অধিবাসী',
        'col_level3': 'স্তর ৩: ঘরপতির নক্ষত্র',
        'col_level4': 'স্তর ৪: ঘরপতি',
        'col_all': 'সকল ঘর',
        'predictions': 'কাস্পাল উপ-অধিপতির দ্বারা KP ভবিষ্যদ্বাণী',
        'csl_label': 'CSL',
        'verdict': 'রায়',
        'confidence': 'বিশ্বাসযোগ্যতা',
        'ruling_planets': 'শাসক গ্রহ (RP)',
        'rp_day_lord': 'বারপতি',
        'rp_lagna_star': 'লগ্ন নক্ষত্রপতি',
        'rp_lagna_sign': 'লগ্ন রাশিপতি',
        'rp_moon_star': 'চন্দ্র নক্ষত্রপতি',
        'rp_moon_sign': 'চন্দ্র রাশিপতি',
        'dasha_title': 'বিংশোত্তরী দশা — চারিস্তরীয়',
        'dasha_md': 'মহাদশা',
        'dasha_ad': 'ভুক্তি',
        'col_pd': 'প্রত্যন্তর',
        'col_sd': 'সূক্ষ্ম',
        'dasha_start': 'আরম্ভ',
        'dasha_end': 'শেষ',
        'dasha_dur': 'সময়কাল',
        'balance': 'জন্মের সময় অবশিষ্ট',
        'footer': 'KP জ্যোতিষ প্রতিবেদন — কৃষ্ণমূর্তি পদ্ধতি',
        'page': 'পৃষ্ঠা',
        'of': 'এর',
        'promised': 'দৃঢ়ভাবে সম্ভব',
        'likely': 'সম্ভাবনা প্রবল',
        'delayed': 'বিলম্বিত কিন্তু সম্ভব',
        'denied': 'অস্বীকৃত / কঠিন',
        'mixed': 'মিশ্রিত ইঙ্গিত',
        'conf_high': 'উচ্চ',
        'conf_medium': 'মধ্যম',
        'conf_low': 'নিম্ন',
    },
    'hi': {
        'title': 'KP ज्योतिष — जन्मकुंडली',
        'subtitle': 'कृष्णमूर्ति पद्धति — कस्पल उप-स्वामी विश्लेषण',
        'birth_details': 'जन्म विवरण',
        'name': 'नाम', 'dob': 'जन्म तिथि', 'tob': 'जन्म समय',
        'place': 'जन्म स्थान', 'lat': 'अक्षांश', 'lon': 'देशांतर',
        'ascendant': 'लग्न', 'ayanamsa': 'KP अयनांश',
        'moon_nak': 'चंद्र नक्षत्र', 'birth_dasha': 'जन्म दशा',
        'planet_positions': 'ग्रह स्थिति (KP निरयण)',
        'col_planet': 'ग्रह', 'col_sign': 'राशि', 'col_deg': 'अंश',
        'col_house': 'भाव', 'col_star_lord': 'नक्षत्र स्वामी',
        'col_sub_lord': 'उप-स्वामी', 'col_sub_sub_lord': 'प्रति-उप-स्वामी',
        'col_retro': 'वक्री',
        'cuspal_lords': 'कस्पल उप-स्वामी (CSL)',
        'col_cusp': 'कस्प', 'col_cusp_deg': 'कस्प अंश',
        'col_nak': 'नक्षत्र',
        'significators': '४-स्तरीय KP सूचक',
        'col_level1': 'स्तर १: अधिवासी का नक्षत्र',
        'col_level2': 'स्तर २: अधिवासी',
        'col_level3': 'स्तर ३: भावेश का नक्षत्र',
        'col_level4': 'स्तर ४: भावेश',
        'col_all': 'सभी भाव',
        'predictions': 'कस्पल उप-स्वामी द्वारा KP भविष्यवाणी',
        'csl_label': 'CSL',
        'verdict': 'निर्णय',
        'confidence': 'विश्वसनीयता',
        'ruling_planets': 'शासक ग्रह (RP)',
        'rp_day_lord': 'वारेश',
        'rp_lagna_star': 'लग्न नक्षत्र स्वामी',
        'rp_lagna_sign': 'लग्न राशि स्वामी',
        'rp_moon_star': 'चंद्र नक्षत्र स्वामी',
        'rp_moon_sign': 'चंद्र राशि स्वामी',
        'dasha_title': 'विंशोत्तरी दशा — चार-स्तरीय',
        'dasha_md': 'महादशा',
        'dasha_ad': 'भुक्ति',
        'col_pd': 'प्रत्यन्तर',
        'col_sd': 'सूक्ष्म',
        'dasha_start': 'प्रारंभ',
        'dasha_end': 'समाप्त',
        'dasha_dur': 'अवधि',
        'balance': 'जन्म के समय शेष',
        'footer': 'KP ज्योतिष रिपोर्ट — कृष्णमूर्ति पद्धति',
        'page': 'पृष्ठ',
        'of': 'का',
        'promised': 'दृढ़ता से संभव',
        'likely': 'संभावना प्रबल',
        'delayed': 'विलंबित किंतु संभव',
        'denied': 'अस्वीकृत / कठिन',
        'mixed': 'मिश्रित संकेत',
        'conf_high': 'उच्च',
        'conf_medium': 'मध्यम',
        'conf_low': 'निम्न',
    }
}


# ═══════════════════════════════════════════════════════════════
# HTML BUILDER
# ═══════════════════════════════════════════════════════════════

def _build_kp_pdf_html(chart: Dict, analysis: Dict, user_name: str,
                        user_dob: str, user_tob: str, user_place: str,
                        lat: float, lon: float, tz_offset: float,
                        lang: str = 'en',
                        dasha_mode: str = '4level',
                        sections: Optional[Set[str]] = None) -> str:
    """
    Build the complete HTML document for the KP PDF report.

    The HTML is designed for A4 printing with proper page breaks.
    Uses CSS page-break-before/after and break-inside: avoid to
    prevent tables from being cut in half.

    Args:
        chart: Complete KP chart dict from kp_engine.calculate_kp_chart()
        analysis: Analysis dict from kp_prediction_engine.analyze_chart()
        user_name, user_dob, user_tob, user_place: Birth details
        lat, lon, tz_offset: Geographic coordinates
        lang: Language code

        dasha_mode: 'none' | '3level' | '4level' | 'custom'
                    - 'none'   : no dasha section at all
                    - '3level' : MD + AD + PD only (no Sookshma)
                    - '4level' : MD + AD + PD + SD (full systematic compact)
                    - 'custom' : uses the explicit `sections` set

        sections: explicit set of section IDs (only used when dasha_mode='custom').
                  Each entry must be in ALL_SECTIONS.

    Returns:
        Complete HTML string ready for PDF rendering
    """
    L = PDF_LABELS.get(lang, PDF_LABELS['en'])
    font = get_font_family(lang)

    planets = chart['planets']
    cusps = chart['cusps']
    kp_sigs = chart['kp_significators']
    dasha = chart['dasha']
    predictions = analysis['predictions']
    asc = chart['ascendant']

    planet_order = ['Sun', 'Moon', 'Mars', 'Mercury', 'Jupiter',
                    'Venus', 'Saturn', 'Rahu', 'Ketu']

    # ── Planet Table Rows ──
    planet_rows = ''
    for p_name in planet_order:
        p = planets.get(p_name, {})
        retro = f' <span style="color:{RED};font-weight:700;">R</span>' if p.get('is_retrograde') else ''
        planet_rows += f'''
        <tr>
            <td><b>{p.get('name_local', p_name)}</b>{retro}</td>
            <td>{p.get('rasi_name', '')}</td>
            <td>{p.get('degree_dms', p.get('degree_in_rasi', 0))}</td>
            <td>{p.get('house_num', '')}</td>
            <td>{p.get('star_lord_local', '')}</td>
            <td style="color:{ORANGE};font-weight:700;">{p.get('sub_lord_local', '')}</td>
            <td>{p.get('sub_sub_lord_local', '')}</td>
        </tr>'''

    # ── Cusp Table Rows ──
    cusp_rows = ''
    for c in cusps:
        cusp_rows += f'''
        <tr>
            <td><b>{c['house_name']}</b></td>
            <td>{c.get('degree_dms', c.get('degree_in_rasi', 0))}</td>
            <td>{c['star_lord_local']}</td>
            <td style="color:{ORANGE};font-weight:700;">{c['sub_lord_local']}</td>
            <td>{c['sub_sub_lord_local']}</td>
            <td>{c['nak_name']}</td>
        </tr>'''

    # ── Significator Table Rows ──
    sig_rows = ''
    for p_name in planet_order:
        s = kp_sigs['by_planet'].get(p_name, {})
        p = planets.get(p_name, {})
        sig_rows += f'''
        <tr>
            <td><b>{p.get('name_local', p_name)}</b></td>
            <td>{', '.join(str(h) for h in s.get('level1', [])) or '—'}</td>
            <td>{', '.join(str(h) for h in s.get('level2', [])) or '—'}</td>
            <td>{', '.join(str(h) for h in s.get('level3', [])) or '—'}</td>
            <td>{', '.join(str(h) for h in s.get('level4', [])) or '—'}</td>
            <td style="color:{ORANGE};font-weight:700;">{', '.join(str(h) for h in s.get('all_houses', []))}</td>
        </tr>'''

    # ── Prediction Cards ──
    pred_cards = ''
    verdict_colors = {
        'promised': GREEN, 'likely': '#1565C0',
        'delayed': '#E65100', 'denied': RED, 'mixed': PURPLE
    }
    # Light tints for header background
    verdict_bg = {
        'promised': '#E8F5E9', 'likely': '#E3F2FD',
        'delayed': '#FFF3E0', 'denied': '#FFEBEE', 'mixed': '#F3E5F5'
    }
    verdict_emoji = {
        'promised': '✅', 'likely': '👍', 'delayed': '⏳',
        'denied': '⚠️', 'mixed': '🔀'
    }
    for ek, pred in predictions.items():
        vc = verdict_colors.get(pred.get('verdict_key', 'mixed'), PURPLE)
        bg = verdict_bg.get(pred.get('verdict_key', 'mixed'), '#F5F5F5')
        emoji = verdict_emoji.get(pred.get('verdict_key', 'mixed'), '◆')
        factors_html = ''
        for f in pred.get('factors', []):
            fc = {'positive': GREEN, 'negative': RED, 'neutral': DARK_GREY,
                  'info': DEEP_BLUE}.get(f.get('type', 'neutral'), DARK_GREY)
            factors_html += f'<div style="color:{fc};padding:2px 0;font-size:8.5pt;font-weight:600;line-height:1.45;">{f["text"]}</div>'

        pred_cards += f'''
        <div class="pred-card">
            <div class="pred-header" style="background:linear-gradient(135deg,{bg} 0%,{vc}10 100%);color:{vc};border-left:4px solid {vc};">
                <span>{emoji} {pred['section_title']}</span>
                <span class="conf-badge" style="background:{vc};color:white;">{pred['confidence']}</span>
            </div>
            <div class="pred-body">
                <p style="font-weight:700;margin-bottom:6px;color:{DEEP_BLUE};font-size:9pt;">{L['csl_label']}: {pred['csl_planet']} • {L['col_cusp']} {pred['primary_cusp']}</p>
                {factors_html}
                <p style="margin-top:8px;padding-top:6px;border-top:1px solid #CBD5E1;font-weight:700;font-style:italic;color:{DEEP_BLUE};font-size:8.5pt;">{pred['summary']}</p>
            </div>
            {f'<div class="pred-footer">⏳ {pred["timing_hint"]}</div>' if pred.get('timing_hint') else ''}
        </div>'''

    # ── Ruling Planets ──
    rp = chart.get('_ruling_planets', {})
    rp_html = ''
    rp_items = [
        (L['rp_day_lord'], rp.get('day_lord_local', '—')),
        (L['rp_lagna_star'], rp.get('lagna_star_lord_local', '—')),
        (L['rp_lagna_sign'], rp.get('lagna_rasi_lord_local', '—')),
        (L['rp_moon_star'], rp.get('moon_star_lord_local', '—')),
        (L['rp_moon_sign'], rp.get('moon_rasi_lord_local', '—')),
    ]
    for label, value in rp_items:
        rp_html += f'''
        <div class="rp-card">
            <div class="rp-label">{label}</div>
            <div class="rp-value">{value}</div>
        </div>'''

    # ── Dasha Section — Builds both 3-level and 4-level renderers ──
    # 4-level: MD + AD + PD + SD (each PD row shows all 9 SDs inline)
    # 3-level: MD + AD + PD (no Sookshma column)
    # Dates are normalized to DD/MM/YY format

    def _build_dasha_html(level: int) -> str:
        """level: 3 for MD+AD+PD, 4 for MD+AD+PD+SD."""
        out = ''
        md_count = 0
        for md in dasha['mahadashas']:
            md_count += 1
            page_break_html = '' if md_count == 1 else '<div class="page-break"></div>'
            md_start = _short_date(md['start'])
            md_end = _short_date(md['end'])
            block = f'''
            {page_break_html}
            <div class="md-block">
                <div class="md-head">
                    <span class="md-label">◆ {md_count}. Mahadasha: {md['lord']}</span>
                    <span class="md-meta">{md_start} → {md_end} ({md['duration_years']}y)</span>
                </div>'''
            if level == 4:
                # 4-level table: 1 header + 9 AD rows × 9 PDs each = 81 PD rows
                block += f'''
                <table class="md-table">
                    <thead>
                        <tr>
                            <th class="ad-h" rowspan="2" style="width:9%;">AD<br>{L['dasha_ad']}</th>
                            <th class="pd-h" rowspan="2" style="width:9%;">PD<br>{L['col_pd']}</th>
                            <th rowspan="2" style="width:11%;">{L['dasha_start']}</th>
                            <th rowspan="2" style="width:11%;">{L['dasha_end']}</th>
                            <th rowspan="2" style="width:7%;">{L['dasha_dur']}</th>
                            <th colspan="3" class="sd-h" style="width:53%;">Sookshmadasa ({L['col_sd']}) — 9 sub-periods</th>
                        </tr>
                        <tr>
                            <th class="sd-h" style="width:6%;">SD</th>
                            <th class="sd-h" style="width:23%;">Range</th>
                            <th class="sd-h" style="width:24%;">All 9 SDs</th>
                        </tr>
                    </thead>
                    <tbody>'''
            else:
                # 3-level table: simpler, no SD columns
                block += f'''
                <table class="md-table md-table-3lvl">
                    <thead>
                        <tr>
                            <th class="ad-h" rowspan="2" style="width:14%;">AD<br>{L['dasha_ad']}</th>
                            <th class="pd-h" rowspan="2" style="width:14%;">PD<br>{L['col_pd']}</th>
                            <th colspan="2" style="width:32%;">{L['dasha_start']} → {L['dasha_end']}</th>
                            <th colspan="2" style="width:40%;">{L['dasha_dur']} Distribution</th>
                        </tr>
                        <tr>
                            <th style="width:16%;">{L['dasha_start']}</th>
                            <th style="width:16%;">{L['dasha_end']}</th>
                            <th style="width:20%;">{L['dasha_dur']}</th>
                            <th style="width:20%;">PD Info</th>
                        </tr>
                    </thead>
                    <tbody>'''

            for ad_idx, ad in enumerate(md['bhuktis'], 1):
                ad_start = _short_date(ad['start'])
                ad_end = _short_date(ad['end'])
                ad_cell = f'''
                        <td rowspan="9" class="ad-cell">
                            <b>{ad['lord']}</b><br>
                            <span class="ad-meta">AD {ad_idx}/9</span><br>
                            <span class="ad-dates">{ad_start}<br>→ {ad_end}</span><br>
                            <span class="dur">{int(ad['duration_days'])}d</span>
                        </td>'''
                for pd_idx, pd in enumerate(ad['antaras'], 1):
                    pd_start = _short_date(pd['start'])
                    pd_end = _short_date(pd['end'])
                    if level == 4:
                        sd_list = pd['sookshmas']
                        sd_summary = ' '.join(
                            f"{sd['lord'][:3]}" for sd in sd_list
                        ) if sd_list else '—'
                        sd_count = len(sd_list)
                        sd_range = f"{_short_date(sd_list[0]['start'])} → {_short_date(sd_list[-1]['end'])}" if sd_list else '—'
                        if pd_idx == 1:
                            block += f'''
                    <tr class="pd-row">{ad_cell}
                        <td><b>{pd['lord']}</b></td>
                        <td class="dt">{pd_start}</td>
                        <td class="dt">{pd_end}</td>
                        <td class="dur">{int(pd['duration_days'])}d</td>
                        <td>{sd_count}</td>
                        <td class="sd-range">{sd_range}</td>
                        <td class="sd-list">{sd_summary}</td>
                    </tr>'''
                        else:
                            block += f'''
                    <tr class="pd-row">
                        <td><b>{pd['lord']}</b></td>
                        <td class="dt">{pd_start}</td>
                        <td class="dt">{pd_end}</td>
                        <td class="dur">{int(pd['duration_days'])}d</td>
                        <td>{sd_count}</td>
                        <td class="sd-range">{sd_range}</td>
                        <td class="sd-list">{sd_summary}</td>
                    </tr>'''
                    else:
                        # 3-level row: simpler (no SD columns)
                        if pd_idx == 1:
                            block += f'''
                    <tr class="pd-row">{ad_cell}
                        <td><b>{pd['lord']}</b></td>
                        <td class="dt">{pd_start}</td>
                        <td class="dt">{pd_end}</td>
                        <td class="dur">{int(pd['duration_days'])}d</td>
                        <td>9 SDs inside</td>
                    </tr>'''
                        else:
                            block += f'''
                    <tr class="pd-row">
                        <td><b>{pd['lord']}</b></td>
                        <td class="dt">{pd_start}</td>
                        <td class="dt">{pd_end}</td>
                        <td class="dur">{int(pd['duration_days'])}d</td>
                        <td>9 SDs inside</td>
                    </tr>'''
            block += '''
                    </tbody>
                </table>
            </div>'''
            out += block
        return out

    # ── Resolve which sections to include based on dasha_mode ──
    if dasha_mode == 'custom' and sections is not None:
        active_sections = set(sections)
    elif dasha_mode in PRESET_MODES:
        active_sections = set(PRESET_MODES[dasha_mode])
    else:
        active_sections = set(PRESET_MODES['4level'])

    dasha_html_4 = _build_dasha_html(4) if (SECTION_DASHA_4 in active_sections) else ''
    dasha_html_3 = _build_dasha_html(3) if (SECTION_DASHA_3 in active_sections) else ''

    # ── Build section HTML blocks based on active_sections ──
    cover_section = ''
    if SECTION_COVER in active_sections:
        cover_section = f'''
<!-- ═══════════════════════════════════════════════════════ -->
<!-- COVER PAGE -->
<!-- ═══════════════════════════════════════════════════════ -->
<div class="cover-page">
    <div class="cover-badge">✦ KRISHNAMURTI PADDHATI ✦</div>
    <div class="cover-icon">🪐</div>
    <div class="cover-title"><span>KP</span> {L['title']}</div>
    <div class="cover-subtitle">{L['subtitle']}</div>
    <div class="cover-divider"></div>
    <div class="cover-name-card">
        <div class="cover-name">✦ {user_name} ✦</div>
        <div class="cover-details">
            <div class="cover-detail-item">
                <span class="icon">📅</span>
                <span class="text">{user_dob}</span>
            </div>
            <div class="cover-detail-item">
                <span class="icon">⏰</span>
                <span class="text">{user_tob}</span>
            </div>
            <div class="cover-detail-item">
                <span class="icon">📍</span>
                <span class="text">{user_place}</span>
            </div>
            <div class="cover-detail-item">
                <span class="icon">🌅</span>
                <span class="text">{asc['rasi_name']} {asc.get('degree_dms', asc.get('degree_in_rasi', ''))}</span>
            </div>
        </div>
    </div>
    <div class="cover-footer">
        <div class="tagline">{L['footer']}</div>
    </div>
</div>'''

    info_section = ''
    if SECTION_INFO in active_sections:
        info_section = '''
<!-- ═══════════════════════════════════════════════════════ -->
<!-- HEADER + BIRTH DETAILS -->
<!-- ═══════════════════════════════════════════════════════ -->
<div class="pdf-header no-break">
    <div class="main-title"><span>KP</span> ''' + L['title'] + '''</div>
    <div class="subtitle">''' + L['subtitle'] + '''</div>
</div>
<div class="no-break">
<div class="section-title"><span class="section-icon">👤</span> ''' + L['birth_details'] + '''</div>
<div class="info-grid">
    <div class="info-item"><div class="ilabel">''' + L['name'] + '''</div><div class="ivalue">''' + user_name + '''</div></div>
    <div class="info-item"><div class="ilabel">''' + L['dob'] + '''</div><div class="ivalue">''' + user_dob + '''</div></div>
    <div class="info-item"><div class="ilabel">''' + L['tob'] + '''</div><div class="ivalue">''' + user_tob + '''</div></div>
    <div class="info-item"><div class="ilabel">''' + L['place'] + '''</div><div class="ivalue">''' + user_place + '''</div></div>
    <div class="info-item"><div class="ilabel">''' + L['lat'] + '''</div><div class="ivalue">''' + str(lat) + '''°</div></div>
    <div class="info-item"><div class="ilabel">''' + L['lon'] + '''</div><div class="ivalue">''' + str(lon) + '''°</div></div>
    <div class="info-item"><div class="ilabel">''' + L['ascendant'] + '''</div><div class="ivalue">''' + asc['rasi_name'] + ' ' + asc.get('degree_dms', asc.get('degree_in_rasi', '')) + '''</div></div>
    <div class="info-item"><div class="ilabel">''' + L['ayanamsa'] + '''</div><div class="ivalue">''' + str(chart['ayanamsa']) + '''°</div></div>
    <div class="info-item"><div class="ilabel">''' + L['moon_nak'] + '''</div><div class="ivalue">''' + dasha['birth_data']['moon_nakshatra'] + '''</div></div>
    <div class="info-item"><div class="ilabel">''' + L['birth_dasha'] + '''</div><div class="ivalue">''' + dasha['birth_data']['mahadasha'] + '''</div></div>
    <div class="info-item"><div class="ilabel">''' + L['balance'] + '''</div><div class="ivalue">''' + str(dasha['birth_data']['mahadasha_balance_years']) + '''y</div></div>
</div>
</div>'''

    planets_section = ''
    if SECTION_PLANETS in active_sections:
        planets_section = '''
<div class="no-break">
<div class="section-title"><span class="section-icon">🪐</span> ''' + L['planet_positions'] + '''</div>
<table class="kp-table">
    <thead><tr>
        <th>''' + L['col_planet'] + '''</th><th>''' + L['col_sign'] + '''</th><th>''' + L['col_deg'] + '''</th>
        <th>''' + L['col_house'] + '''</th><th>''' + L['col_star_lord'] + '''</th>
        <th>''' + L['col_sub_lord'] + '''</th><th>''' + L['col_sub_sub_lord'] + '''</th>
    </tr></thead>
    <tbody>''' + planet_rows + '''</tbody>
</table>
</div>'''

    cusps_section = ''
    if SECTION_CUSPS in active_sections:
        cusps_section = '''
<div class="no-break">
<div class="section-title"><span class="section-icon">🏠</span> ''' + L['cuspal_lords'] + '''</div>
<table class="kp-table">
    <thead><tr>
        <th>''' + L['col_cusp'] + '''</th><th>''' + L['col_cusp_deg'] + '''</th>
        <th>''' + L['col_star_lord'] + '''</th><th>''' + L['col_sub_lord'] + '''</th>
        <th>''' + L['col_sub_sub_lord'] + '''</th><th>''' + L['col_nak'] + '''</th>
    </tr></thead>
    <tbody>''' + cusp_rows + '''</tbody>
</table>
</div>'''

    # Page break before significators if previous sections filled the first page
    sig_pb = '<div class="page-break"></div>' if (
        SECTION_INFO in active_sections or SECTION_PLANETS in active_sections or SECTION_CUSPS in active_sections
    ) else ''
    significators_section = ''
    if SECTION_SIGNIFICATORS in active_sections:
        significators_section = sig_pb + '''
<div class="no-break">
<div class="section-title"><span class="section-icon">🔗</span> ''' + L['significators'] + '''</div>
<table class="kp-table">
    <thead><tr>
        <th>''' + L['col_planet'] + '''</th><th>''' + L['col_level1'] + '''</th><th>''' + L['col_level2'] + '''</th>
        <th>''' + L['col_level3'] + '''</th><th>''' + L['col_level4'] + '''</th><th>''' + L['col_all'] + '''</th>
    </tr></thead>
    <tbody>''' + sig_rows + '''</tbody>
</table>
</div>'''

    predictions_section = ''
    if SECTION_PREDICTIONS in active_sections:
        predictions_section = '''
<div class="no-break">
<div class="section-title"><span class="section-icon">🔮</span> ''' + L['predictions'] + '''</div>
<div class="pred-grid">
''' + pred_cards + '''
</div>
</div>'''

    ruling_section = ''
    if SECTION_RULING in active_sections:
        rp_pb = '<div class="page-break"></div>' if (
            SECTION_SIGNIFICATORS in active_sections or SECTION_PREDICTIONS in active_sections
        ) else ''
        ruling_section = rp_pb + '''
<div class="no-break">
<div class="section-title"><span class="section-icon">👑</span> ''' + L['ruling_planets'] + '''</div>
<div class="rp-grid">''' + rp_html + '''</div>
</div>'''

    dasha_3_section = ''
    if SECTION_DASHA_3 in active_sections:
        dasha_3_section = '''
<div class="page-break"></div>
<div class="section-title"><span class="section-icon">📅</span> ''' + L['dasha_title'] + ''' (3 Levels)</div>
<p style="font-size:8.2pt;font-weight:600;color:{SLATE_INK};margin-bottom:8px;font-style:italic;">
    ✦ Vimshottari: 9 Mahadashas × 9 Bhuktis × 9 Pratyantardashas = 729 sub-periods (no Sookshma shown) ✦
</p>
<div class="dasha-legend">
    <div class="lg-item"><span class="lg-box lg-md"></span>Mahadasha</div>
    <div class="lg-item"><span class="lg-box lg-ad"></span>Bhukti (Antardasha)</div>
    <div class="lg-item"><span class="lg-box lg-pd"></span>Pratyantardasha</div>
</div>
''' + dasha_html_3

    dasha_4_section = ''
    if SECTION_DASHA_4 in active_sections:
        dasha_4_section = '''
<div class="page-break"></div>
<div class="section-title"><span class="section-icon">📅</span> ''' + L['dasha_title'] + ''' (4 Levels)</div>
<p style="font-size:8.2pt;font-weight:600;color:{SLATE_INK};margin-bottom:8px;font-style:italic;">
    ✦ Complete Vimshottari timeline: 9 Mahadashas × 9 Bhuktis × 9 Pratyantardashas × 9 Sookshmadashas = 6561 sub-periods over 120 years ✦
</p>
<div class="dasha-legend">
    <div class="lg-item"><span class="lg-box lg-md"></span>Mahadasha</div>
    <div class="lg-item"><span class="lg-box lg-ad"></span>Bhukti (Antardasha)</div>
    <div class="lg-item"><span class="lg-box lg-pd"></span>Pratyantardasha</div>
    <div class="lg-item"><span class="lg-box lg-sd"></span>Sookshmadasa</div>
</div>
''' + dasha_html_4


    # ── Assemble Full HTML ──
    html = f'''<!DOCTYPE html>
<html lang="{lang}">
<head>
<meta charset="UTF-8">
<link href="https://fonts.googleapis.com/css2?family=Noto+Sans:wght@500;600;700;800&family=Noto+Sans+Bengali:wght@500;600;700;800;900&family=Noto+Sans+Devanagari:wght@500;600;700;800;900&display=swap" rel="stylesheet">
<style>
    @page {{ size: A4; margin: 14mm 16mm; }}
    * {{ margin: 0; padding: 0; box-sizing: border-box; }}
    body {{
        font-family: {font};
        font-size: 10pt; font-weight: 600; color: {DARK_GREY}; line-height: 1.55;
        -webkit-print-color-adjust: exact;
        print-color-adjust: exact;
        position: relative;
    }}

    /* ── Page Breaks ── */
    .page-break {{ page-break-before: always; }}
    .no-break {{ page-break-inside: avoid; break-inside: avoid; }}

    /* ── Cover Page ── */
    .cover-page {{
        height: 240mm;
        background: linear-gradient(135deg, #1a237e 0%, #283593 40%, {ORANGE} 100%);
        color: white;
        padding: 30mm 20mm;
        text-align: center;
        border-radius: 0;
        position: relative;
        overflow: hidden;
        page-break-after: always;
    }}
    .cover-page::before {{
        content: '';
        position: absolute; top: -50%; right: -20%;
        width: 80%; height: 200%;
        background: radial-gradient(circle, rgba(255,255,255,0.12) 0%, transparent 60%);
    }}
    .cover-page::after {{
        content: '';
        position: absolute; bottom: -50%; left: -20%;
        width: 80%; height: 200%;
        background: radial-gradient(circle, rgba(255,255,255,0.08) 0%, transparent 60%);
    }}
    .cover-badge {{
        display: inline-block; background: rgba(255,255,255,0.18);
        padding: 6px 24px; border-radius: 20px; font-size: 10pt;
        font-weight: 600; letter-spacing: 2px; margin-bottom: 30px;
        backdrop-filter: blur(4px);
        border: 1px solid rgba(255,255,255,0.3);
    }}
    .cover-icon {{
        font-size: 70pt; margin-bottom: 18px;
        filter: drop-shadow(0 4px 12px rgba(0,0,0,0.3));
        position: relative; z-index: 1;
    }}
    .cover-title {{
        font-size: 32pt; font-weight: 800; margin-bottom: 8px;
        letter-spacing: 1px; position: relative; z-index: 1;
        text-shadow: 0 2px 8px rgba(0,0,0,0.2);
    }}
    .cover-title span {{ color: #FFD700; }}
    .cover-subtitle {{
        font-size: 14pt; opacity: 0.95; font-weight: 500;
        margin-bottom: 40px; position: relative; z-index: 1;
    }}
    .cover-divider {{
        width: 100px; height: 4px; background: rgba(255,255,255,0.4);
        margin: 0 auto 30px; border-radius: 2px; position: relative; z-index: 1;
    }}
    .cover-name-card {{
        background: rgba(255,255,255,0.15);
        backdrop-filter: blur(8px);
        border: 1px solid rgba(255,255,255,0.3);
        border-radius: 16px;
        padding: 24px 36px;
        display: inline-block;
        margin: 0 auto;
        position: relative; z-index: 1;
    }}
    .cover-name {{
        font-size: 24pt; font-weight: 800; margin-bottom: 14px;
        text-shadow: 0 2px 4px rgba(0,0,0,0.2);
    }}
    .cover-details {{
        display: grid; grid-template-columns: repeat(2, 1fr); gap: 12px 28px;
        text-align: left; font-size: 11pt;
    }}
    .cover-detail-item {{
        display: flex; align-items: center; gap: 8px;
    }}
    .cover-detail-item .icon {{ font-size: 14pt; opacity: 0.9; }}
    .cover-detail-item .text {{ font-weight: 500; }}
    .cover-footer {{
        position: absolute; bottom: 20mm; left: 0; right: 0;
        text-align: center; font-size: 9pt; opacity: 0.85;
        z-index: 1;
    }}
    .cover-footer .brand-mark {{
        font-weight: 800; letter-spacing: 2px; font-size: 11pt;
        margin-bottom: 4px;
    }}
    .cover-footer .tagline {{ opacity: 0.85; }}

    /* ── Section Header (banner per section) ── */
    .pdf-header {{
        text-align: center; padding: 18px 0 14px 0;
        background: linear-gradient(135deg, {DEEP_BLUE} 0%, #283593 50%, {ORANGE} 100%);
        color: white;
        border-radius: 10px;
        margin-bottom: 18px;
        box-shadow: 0 2px 8px rgba(0,0,0,0.08);
    }}
    .pdf-header .main-title {{
        font-size: 18pt; font-weight: 800; letter-spacing: 1px;
        text-shadow: 0 1px 3px rgba(0,0,0,0.2);
    }}
    .pdf-header .main-title span {{ color: #FFD700; }}
    .pdf-header .subtitle {{
        font-size: 9pt; opacity: 0.92; margin-top: 4px; font-weight: 500;
    }}

    /* ── Section Titles ── */
    .section-title {{
        font-size: 12pt; font-weight: 800; color: {DEEP_BLUE};
        border-bottom: 2px solid {ORANGE};
        padding: 6px 0 6px 14px; margin: 18px 0 12px 0;
        position: relative;
        background: linear-gradient(90deg, #FFF3E0 0%, transparent 80%);
        border-radius: 4px 4px 0 0;
    }}
    .section-title::before {{
        content: ''; position: absolute; left: 0; top: 6px; bottom: 6px;
        width: 5px; background: {ORANGE}; border-radius: 3px;
    }}
    .section-icon {{
        display: inline-block; margin-right: 6px; font-size: 13pt;
        vertical-align: middle;
    }}

    /* ── Info Grid (birth details) ── */
    .info-grid {{
        display: grid; grid-template-columns: repeat(4, 1fr);
        gap: 8px; margin-bottom: 16px;
    }}
    .info-item {{
        background: linear-gradient(135deg, #FFF8EE 0%, #FFF0DC 100%);
        border: 1.5px solid #D8C8B4;
        border-left: 4.5px solid {ORANGE};
        border-radius: 6px; padding: 8px 10px;
    }}
    .info-item .ilabel {{ font-size: 7.5pt; font-weight: 700; color: {SLATE_INK}; text-transform: uppercase; letter-spacing: 0.4px; }}
    .info-item .ivalue {{ font-size: 9.2pt; font-weight: 800; color: {DEEP_BLUE}; margin-top: 2px; }}

    /* ── Tables ── */
    .kp-table {{
        width: 100%; border-collapse: collapse; font-size: 8.5pt;
        margin-bottom: 12px;
        border-radius: 8px; overflow: hidden;
        border: 1.5px solid #CBD5E1;
        box-shadow: 0 1px 4px rgba(15,23,42,0.06);
    }}
    .kp-table th {{
        background: linear-gradient(135deg, {DEEP_BLUE} 0%, #1E3A8A 100%);
        color: white; padding: 8px 9px;
        text-align: left; font-weight: 800; font-size: 7.8pt;
        text-transform: uppercase; letter-spacing: 0.4px;
    }}
    .kp-table td {{ padding: 6px 9px; border-bottom: 1px solid #D8C8B4; font-weight: 600; color: {DARK_GREY}; }}
    .kp-table tr:nth-child(even) td {{ background: #FFF8EE; }}
    .kp-table tr:hover td {{ background: #FFF0DC; }}
    .kp-table .hl {{ color: {ORANGE}; font-weight: 800; }}
    .kp-table .retro {{ color: {RED}; font-weight: 800; }}

    /* ── Prediction Cards ── */
    .pred-grid {{
        display: grid; grid-template-columns: repeat(2, 1fr);
        gap: 10px;
    }}
    .pred-card {{
        border: 1.5px solid #D8C8B4; border-radius: 8px;
        overflow: hidden; page-break-inside: avoid;
        box-shadow: 0 1px 4px rgba(15,23,42,0.06);
    }}
    .pred-header {{
        padding: 9px 12px; font-weight: 800; font-size: 9.5pt;
        display: flex; justify-content: space-between; align-items: center;
        border-bottom: 1px solid rgba(15,23,42,0.12);
    }}
    .pred-body {{ padding: 10px 12px; font-size: 8.5pt; font-weight: 600; color: {DARK_GREY}; line-height: 1.5; }}
    .pred-footer {{
        padding: 6px 12px; background: linear-gradient(90deg, #F8FAFC, #F1F5F9);
        border-top: 1px solid #CBD5E1; font-size: 7.8pt; font-weight: 700; color: {SLATE_INK};
    }}
    .conf-badge {{
        padding: 3px 10px; border-radius: 12px; font-size: 7.2pt; font-weight: 800;
        letter-spacing: 0.5px;
    }}

    /* ── Ruling Planets ── */
    .rp-grid {{
        display: grid; grid-template-columns: repeat(5, 1fr);
        gap: 8px; margin-bottom: 14px;
    }}
    .rp-card {{
        background: linear-gradient(135deg, #FFF8EE 0%, #FFF0DC 100%);
        border: 1.5px solid #D8C8B4;
        border-top: 3.5px solid {ORANGE};
        border-radius: 8px; padding: 10px 6px; text-align: center;
        box-shadow: 0 1px 3px rgba(15,23,42,0.06);
    }}
    .rp-label {{ font-size: 7.5pt; font-weight: 700; color: {SLATE_INK}; text-transform: uppercase; letter-spacing: 0.4px; }}
    .rp-value {{ font-size: 10pt; font-weight: 900; color: {DEEP_BLUE}; margin-top: 3px; }}

    /* ── Dasha — Compact 4-Level Systematic Tables ── */
    .md-block {{
        border: 1px solid #f0e0c8; border-radius: 6px;
        margin-bottom: 6px; overflow: hidden;
        page-break-inside: auto; break-inside: auto;
        box-shadow: 0 1px 2px rgba(0,0,0,0.03);
    }}
    .md-head {{
        background: linear-gradient(135deg, {DEEP_BLUE} 0%, #283593 100%);
        color: white; padding: 6px 12px; font-size: 8.5pt; font-weight: 800;
        display: flex; justify-content: space-between; align-items: center;
        letter-spacing: 0.3px;
    }}
    .md-head .md-label {{ font-size: 10pt; }}
    .md-head .md-meta {{ font-size: 7pt; opacity: 0.9; font-weight: 500; }}

    .md-table {{ width: 100%; border-collapse: collapse; font-size: 6.5pt; }}
    .md-table th {{
        background: {ORANGE}; color: white; padding: 3px 5px;
        font-weight: 700; font-size: 6pt;
        text-transform: uppercase; letter-spacing: 0.3px;
        border: 1px solid #ddd;
    }}
    .md-table th.ad-h {{ background: #0F4C81; }}
    .md-table th.pd-h {{ background: #4A148C; }}
    .md-table th.sd-h {{ background: #1E293B; }}
    .md-table td {{ padding: 2px 5px; border-bottom: 1px solid #CBD5E1; vertical-align: middle; line-height: 1.25; font-weight: 600; color: {DARK_GREY}; }}

    /* Antardasha header cell (spans 9 PD rows via rowspan) */
    .md-table tr.pd-row td.ad-cell {{
        background: linear-gradient(135deg, #0F4C81 0%, #1565C0 100%);
        color: white; font-weight: 800;
        font-size: 7pt; text-align: center;
        border-left: 3px solid #0F4C81;
        padding: 6px 4px !important; line-height: 1.3;
        vertical-align: middle;
    }}
    .md-table .ad-meta {{ font-size: 5.8pt; opacity: 0.92; font-weight: 600; }}
    .md-table .ad-dates {{ font-size: 5.8pt; opacity: 0.95; font-family: monospace; font-weight: 600; }}
    .md-table tr.ad-row td {{
        background: linear-gradient(90deg, #E3F2FD 0%, #BBDEFB 100%);
        color: #0C3B6E; font-weight: 800; font-size: 7pt;
        border-left: 3px solid #0F4C81;
    }}
    /* Pratyantardasha row */
    .md-table tr.pd-row td {{
        background: #F3E5F5; color: #3B0764; font-weight: 700;
        font-size: 6.5pt;
        border-left: 2px solid #4A148C;
    }}
    /* SD cells */
    .md-table .sd-range {{ font-family: monospace; font-size: 5.8pt; font-weight: 700; color: {SLATE_INK}; white-space: nowrap; }}
    .md-table .sd-list {{ font-family: monospace; font-size: 5.5pt; font-weight: 600; color: #334155; font-style: italic; line-height: 1.2; }}

    /* Compact date format */
    .dt {{ font-family: monospace; font-size: 5.8pt; font-weight: 700; }}
    .dur {{ font-weight: 800; color: {ORANGE}; font-size: 5.8pt; }}

    .dasha-legend {{
        display: flex; gap: 10px; margin: 6px 0 8px 0;
        font-size: 7pt; font-weight: 700; color: {SLATE_INK}; flex-wrap: wrap;
    }}
    .dasha-legend .lg-item {{ display: flex; align-items: center; gap: 4px; }}
    .dasha-legend .lg-box {{
        width: 12px; height: 8px; border-radius: 2px;
    }}
    .lg-md {{ background: {ORANGE}; }}
    .lg-ad {{ background: #0F4C81; }}
    .lg-pd {{ background: #4A148C; }}
    .lg-sd {{ background: #1E293B; }}

    /* ── Footer ── */
    .pdf-footer {{
        text-align: center; font-size: 8pt; font-weight: 700; color: #334155;
        margin-top: 24px; padding-top: 10px;
        border-top: 2px solid #D8C8B4;
    }}
    .pdf-footer .brand-line {{
        font-weight: 800; color: {ORANGE}; margin-bottom: 2px;
    }}

    /* ── Section accent strip ── */
    .section-accent {{
        height: 4px; background: linear-gradient(90deg, {DEEP_BLUE}, {ORANGE});
        margin: -8px -10px 12px -10px; border-radius: 4px 4px 0 0;
    }}

    /* ── Decorative callout ── */
    .callout {{
        background: linear-gradient(135deg, #E3F2FD 0%, #BBDEFB 100%);
        border-left: 4px solid #1565C0;
        padding: 10px 14px; border-radius: 6px; margin: 10px 0;
        font-size: 9pt;
    }}
    .callout-warm {{
        background: linear-gradient(135deg, #FFF3E0 0%, #FFE0B2 100%);
        border-left-color: {ORANGE};
    }}
</style>
</head>
<body>

{cover_section}
{info_section}
{planets_section}
{cusps_section}
{significators_section}
{predictions_section}
{ruling_section}
{dasha_3_section}
{dasha_4_section}

<div class="pdf-footer">
    <div>{L['footer']} | {L['page']} <span class="pageNum"></span> {L['of']} <span class="totalPages"></span></div>
</div>

</body>
</html>'''


    return html


# ═══════════════════════════════════════════════════════════════

def generate_kp_pdf(chart: Dict, analysis: Dict,
                    user_name: str, user_dob: str, user_tob: str,
                    user_place: str, lat: float, lon: float,
                    tz_offset: float, lang: str = 'en',
                    dasha_mode: str = '4level',
                    sections: Optional[Set[str]] = None) -> bytes:
    """
    Generate a KP Astrology PDF report with configurable dasha mode and section selection.

    Uses Playwright (Chromium) via subprocess for perfect Unicode
    font rendering of Assamese, Bengali, Hindi, and English text.

    Args:
        chart: Complete KP chart dict from kp_engine.calculate_kp_chart()
        analysis: Analysis dict from kp_prediction_engine.analyze_chart()
        user_name, user_dob, user_tob, user_place: Birth details
        lat, lon, tz_offset: Geographic coordinates
        lang: Language code ('en', 'as', 'bn', 'hi')

        dasha_mode: 'none' | '3level' | '4level' | 'custom'
            - 'none'   : No dasha section (compact natal-only report)
            - '3level' : Mahadasha + Antardasha + Pratyantardasha only (no Sookshma)
            - '4level' : All 4 levels (MD + AD + PD + SD)
            - 'custom' : Use the explicit `sections` set

        sections: explicit set of section IDs (only used when dasha_mode='custom').
                  Each entry must be one of ALL_SECTIONS.

    Returns:
        PDF file as bytes

    Example:
        >>> # Mode 1: Natal-only PDF (no dasha)
        >>> pdf = generate_kp_pdf(chart, analysis, 'Test', '1990-05-15', '10:30',
        ...     'Guwahati', 26.14, 91.74, 5.5, 'en', dasha_mode='none')

        >>> # Mode 4: Custom PDF with explicit section selection
        >>> from kp_pdf_generator import (SECTION_COVER, SECTION_INFO,
        ...     SECTION_PLANETS, SECTION_DASHA_4)
        >>> pdf = generate_kp_pdf(chart, analysis, ..., dasha_mode='custom',
        ...     sections={SECTION_COVER, SECTION_INFO, SECTION_PLANETS, SECTION_DASHA_4})
    """
    # Build HTML
    html_content = _build_kp_pdf_html(
        chart, analysis, user_name, user_dob, user_tob, user_place,
        lat, lon, tz_offset, lang, dasha_mode=dasha_mode, sections=sections
    )

    # Write HTML to temp file
    worker_script = os.path.join(os.path.dirname(__file__), 'pdf_worker.py')
    python_exe = sys.executable

    with tempfile.NamedTemporaryFile(mode='w', suffix='.html',
                                     encoding='utf-8', delete=False) as html_file:
        html_file.write(html_content)
        html_path = html_file.name

    pdf_path = html_path + '.pdf'

    # Build a Playwright footer template that shows only page numbers (no branding)
    # Use the same Unicode font stack as the body for Assamese/Bengali/Hindi
    footer_html_str = (
        '<div style="width:100%;font-size:8pt;font-weight:600;color:#334155;padding:0 16mm;'
        'display:flex;justify-content:flex-end;align-items:center;'
        'font-family:\'Noto Sans\',\'Noto Sans Bengali\',\'Noto Sans Devanagari\',sans-serif;">'
        '<span>Page <span class="pageNumber"></span> of <span class="totalPages"></span></span>'
        '</div>'
    )
    footer_path = html_path + '.footer.html'
    with open(footer_path, 'w', encoding='utf-8') as f:
        f.write(footer_html_str)

    try:
        cmd = [python_exe, worker_script, html_path, pdf_path, footer_path]
        result = subprocess.run(cmd, capture_output=True, text=True, timeout=120)
        if result.returncode != 0:
            raise RuntimeError(f"PDF worker failed: {result.stderr}")

        with open(pdf_path, 'rb') as f:
            pdf_bytes = f.read()
        return pdf_bytes
    finally:
        for path in [html_path, pdf_path, footer_path]:
            if path:
                try:
                    os.unlink(path)
                except OSError:
                    pass


# ═══════════════════════════════════════════════════════════════
# SELF-TEST
# ═══════════════════════════════════════════════════════════════

if __name__ == '__main__':
    print("=" * 60)
    print("KP PDF GENERATOR — SELF-TEST")
    print("=" * 60)

    from kp_engine import calculate_kp_chart, get_ruling_planets, get_julian_day
    from kp_prediction_engine import analyze_chart

    # Sample birth data
    chart = calculate_kp_chart(
        year=1990, month=5, day=15, hour=10.5,
        lat=26.1445, lon=91.7362, tz_offset=5.5, lang='en'
    )

    # Add ruling planets to chart
    jd = get_julian_day(1990, 5, 15, 10.5, 5.5)
    rp = get_ruling_planets(jd, 26.1445, 91.7362, 'en')
    chart['_ruling_planets'] = rp

    analysis = analyze_chart(chart, 'en')

    # Generate PDF
    print("\nGenerating PDF...")
    pdf_bytes = generate_kp_pdf(
        chart, analysis,
        'Test User', '1990-05-15', '10:30 AM', 'Guwahati, Assam',
        26.1445, 91.7362, 5.5, 'en'
    )

    # Save for inspection
    output_path = os.path.join(os.path.dirname(__file__), 'kp_test_report.pdf')
    with open(output_path, 'wb') as f:
        f.write(pdf_bytes)

    print(f"PDF generated: {output_path}")
    print(f"Size: {len(pdf_bytes):,} bytes")
    print("\nSELF-TEST COMPLETE")
