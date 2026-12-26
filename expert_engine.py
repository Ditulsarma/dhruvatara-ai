"""
Dhrubatara Vedic Astrology Expert Engine (Server-Side Read-Only SQLite)
=====================================================================
Integrates the 24-table multilingual expert database
(`private_data/dhrubatara_expert_master.db`) directly with my-web-app's
Swiss Ephemeris (Sidereal Lahiri) natal chart, live Gochar transits,
and Vimshottari Mahadasha/Antardasha calculations.

Security:
- Strictly server-side inside private_data/ (never exposed publicly)
- Opens SQLite in read-only URI mode (`mode=ro`)
- Uses parameterized SQL queries only
"""

import os
import re
import sqlite3
from datetime import datetime, timedelta
from typing import Any, Dict, List, Optional, Tuple

import swisseph as swe

try:
    from dasha_engine import check_bakri_by_degree_diff
except ImportError:
    check_bakri_by_degree_diff = None

from expert_domain_builders import (
    build_accident_enrichment,
    build_career_enrichment,
    build_child_enrichment,
    build_father_enrichment,
    build_health_enrichment,
    build_love_preamble,
    build_marriage_d9_enrichment,
    build_wealth_enrichment,
)

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
EXPERT_DB_PATH = os.path.join(BASE_DIR, "private_data", "dhrubatara_expert_master.db")
RAILWAY_VOLUME_EXPERT_DB = "/data/dhrubatara_expert_master.db"

SUPPORTED_LANGS = ("as", "bn", "hi", "en")

PLANET_ORDER = ("Sun", "Moon", "Mars", "Mercury", "Jupiter", "Venus", "Saturn", "Rahu", "Ketu")
SIGN_LORDS = (
    "Mars", "Venus", "Mercury", "Moon", "Sun", "Mercury",
    "Venus", "Mars", "Jupiter", "Saturn", "Saturn", "Jupiter",
)
NATURAL_BENEFICS = {"Moon", "Mercury", "Jupiter", "Venus"}
NATURAL_MALEFICS = {"Sun", "Mars", "Saturn", "Rahu", "Ketu"}
DUSTHANA_HOUSES = {6, 8, 12}
GOOD_NAK_LORD_HOUSES = {1, 2, 4, 5, 7, 9, 10, 11}
MANGLIK_HOUSES = {1, 4, 7, 8, 12}  # House 2 strictly excluded per classical & user rule
DIGBALA_HOUSE = {
    "Sun": 10,
    "Mars": 10,
    "Jupiter": 1,
    "Mercury": 1,
    "Moon": 4,
    "Venus": 4,
    "Saturn": 7,
}

DOMAIN_TARGETS = (
    ("health", ["Sun", "Moon", "Mars", "Saturn", "Rahu", "Jupiter", "Mercury"]),
    ("wealth", ["Jupiter", "Venus", "Mercury", "Saturn", "Moon", "Rahu"]),
    ("child", ["Jupiter", "Moon", "Mercury", "Venus", "Mars", "Saturn"]),
    ("love", ["Venus", "Moon", "Mars", "Mercury", "Rahu"]),
    ("marriage", ["Venus", "Jupiter", "Mars", "Saturn", "Moon", "Sun", "Rahu", "Ketu"]),
    ("father", ["Sun", "Jupiter", "Saturn", "Mars", "Rahu"]),
    ("career", ["Saturn", "Sun", "Mercury", "Jupiter", "Mars", "Rahu"]),
    ("accident", ["Mars", "Saturn", "Rahu", "Ketu", "Sun"]),
    ("gochar", ["Saturn", "Jupiter", "Rahu", "Ketu"]),
    ("dasha", []),  # Populated dynamically with [maha_lord, antar_lord]
)

SWE_PLANET_IDS = {
    "Sun": swe.SUN,
    "Moon": swe.MOON,
    "Mars": swe.MARS,
    "Mercury": swe.MERCURY,
    "Jupiter": swe.JUPITER,
    "Venus": swe.VENUS,
    "Saturn": swe.SATURN,
    "Rahu": swe.MEAN_NODE,
}

DASHA_LORDS = ("Ketu", "Venus", "Sun", "Moon", "Mars", "Rahu", "Jupiter", "Saturn", "Mercury")
DASHA_YEARS = (7, 20, 6, 10, 7, 18, 16, 19, 17)

# Pure script-validated Nakshatra names (1..27) per language
# Uses \u09f0 (ৰ) and \u09f1 (ৱ) strictly for 'as', and \u09b0 (র) strictly for 'bn'.
NAKSHATRA_NAMES = {
    "en": (
        "Ashwini", "Bharani", "Krittika", "Rohini", "Mrigashira", "Ardra", "Punarvasu",
        "Pushya", "Ashlesha", "Magha", "Purva Phalguni", "Uttara Phalguni", "Hasta",
        "Chitra", "Swati", "Vishakha", "Anuradha", "Jyeshtha", "Mula", "Purva Ashadha",
        "Uttara Ashadha", "Shravana", "Dhanishta", "Shatabhisha", "Purva Bhadrapada",
        "Uttara Bhadrapada", "Revati",
    ),
    "as": (
        "অশ্বিনী", "ভৰণী", "কৃত্তিকা", "ৰোহিণী", "মৃগশিৰা", "আৰ্দ্ৰা", "পুনৰ্বসু",
        "পুষ্যা", "অশ্লেষা", "মঘা", "পূৰ্বফাল্গুনী", "উত্তৰফাল্গুনী", "হস্তা",
        "চিত্ৰা", "স্বাতী", "বিশাখা", "অনুৰাধা", "জ্যেষ্ঠা", "মূলা", "পূৰ্বাষাঢ়া",
        "উত্তৰাষাঢ়া", "শ্ৰৱণা", "ধনিষ্ঠা", "শতভিষা", "পূৰ্বভাদ্ৰপদ",
        "উত্তৰভাদ্ৰপদ", "ৰেৱতী",
    ),
    "bn": (
        "অশ্বিনী", "ভরণী", "কৃত্তিকা", "রোহিণী", "মৃগশিরা", "আর্দ্রা", "পুনর্বসু",
        "পুষ্যা", "অশ্লেষা", "মঘা", "পূর্বফল্গুনী", "উত্তরফল্গুনী", "হস্তা",
        "চিত্রা", "স্বাতী", "বিশাখা", "অনুরাধা", "জ্যেষ্ঠা", "মূলা", "পূর্বাষাঢ়া",
        "উত্তরাষাঢ়া", "শ্রবণা", "ধনিষ্ঠা", "শতভিষা", "পূর্বভাদ্রপদ",
        "উত্তরভাদ্রপদ", "রেবতী",
    ),
    "hi": (
        "अश्विनी", "भरणी", "कृत्तिका", "रोहिणी", "मृगशिरा", "आर्द्रा", "पुनर्वसु",
        "पुष्य", "आश्लेषा", "मघा", "पूर्व फाल्गुनी", "उत्तर फाल्गुनी", "हस्त",
        "चित्रा", "स्वाती", "विशाखा", "अनुराधा", "ज्येष्ठा", "मूल", "पूर्वाषाढ़ा",
        "उत्तराषाढ़ा", "श्रवण", "धनिष्ठा", "शतभिषा", "पूर्व भाद्रपद",
        "उत्तर भाद्रपद", "रेवती",
    ),
}

HOUSE_ORDINAL = {
    "en": ("1st", "2nd", "3rd", "4th", "5th", "6th", "7th", "8th", "9th", "10th", "11th", "12th"),
    "as": ("১ম", "২য়", "৩য়", "৪ৰ্থ", "৫ম", "৬ষ্ঠ", "৭ম", "৮ম", "৯ম", "১০ম", "১১শ", "১২শ"),
    "bn": ("১ম", "২য়", "৩য়", "৪র্থ", "৫ম", "৬ষ্ঠ", "৭ম", "৮ম", "৯ম", "১০ম", "১১শ", "১২শ"),
    "hi": ("१म", "२रा", "३रा", "४था", "५वाँ", "६ठा", "७वाँ", "८वाँ", "९वाँ", "१०वाँ", "११वाँ", "१२वाँ"),
}

UI_TEXT = {
    "en": {
        "report_title": "Comprehensive Vedic Astrology Life & Dasha Report",
        "no_owned_house": "sign dispositor influence (node)",
        "male": "Male",
        "female": "Female",
        "and": "and",
        "dignity_exalted": "Exalted",
        "dignity_debil": "Debilitated",
        "dignity_mt": "Moolatrikona",
        "dignity_own": "Own Sign",
        "dignity_friend": "Friendly Sign",
        "dignity_enemy": "Enemy Sign",
        "dignity_neutral": "Neutral Sign",
        "status_tikshna": "Tikshna Nakshatra",
        "status_dusthana": "Dusthana",
        "status_weak": "weak / afflicted",
        "gem_safe_benefic": "consult an expert before wearing Ratna for the Lagna Lord ({l1}) or 7th Lord ({l7}) only if non-afflicted",
        "gem_avoid_coral": "avoid Red Coral without expert evaluation due to sharp Mars/Manglik influence",
        "gochar_header_lagna": "Transit from Lagna ({lagna})",
        "gochar_header_moon": "Transit from Moon ({moon})",
        "dasha_active": "Running Period: {maha} Mahadasha → {antar} Antardasha",
        "dasha_position": "{planet} in your natal chart sits in {house} ({rashi}, {nakshatra} Nakshatra).",
        "dasha_default_positive": "Balanced planetary period supporting steady progress with disciplined effort.",
        "summary_strong": "Strong & Auspicious",
        "summary_balanced": "Balanced / Mixed",
        "summary_challenged": "Needs Attention & Caution",
        "occupants": "Occupants",
        "lord": "Lord",
        "none": "Empty",
        "aspects_label": "Aspects",
        "house_good": "Favorable Indications",
        "house_bad": "Caution Areas",
        "table_title": "12-House Summary Table",
        "col_house": "House",
        "col_lord": "Lord & Placement",
        "col_planets": "Occupants & Aspects",
        "col_nature": "Significations & Status",
    },
    "as": {
        "report_title": "বৈদিক জ্যোতিষৰ সম্পূৰ্ণ জীৱন আৰু দশা বিশ্লেষণ ৰিপৰ্ট",
        "no_owned_house": "নিজস্ব ৰাশি নাই (স্থিত ৰাশি অনুসৰি ফল)",
        "male": "পুৰুষ",
        "female": "মহিলা",
        "and": "আৰু",
        "dignity_exalted": "উচ্চস্থ",
        "dignity_debil": "নীচস্থ",
        "dignity_mt": "মূলত্ৰিকোণ",
        "dignity_own": "স্বগৃহী",
        "dignity_friend": "মিত্ৰ ৰাশি",
        "dignity_enemy": "শত্ৰু ৰাশি",
        "dignity_neutral": "সম ৰাশি",
        "status_tikshna": "তীক্ষ্ণ নক্ষত্ৰ",
        "status_dusthana": "দুস্থান",
        "status_weak": "দুৰ্বল / পীড়িত",
        "gem_safe_benefic": "অভিজ্ঞ জ্যোতিষীৰ পৰামৰ্শ লৈ কেৱল লগ্নপতি ({l1}) বা সপ্তমপতি ({l7}) যদি অশুভ নহয় তেতিয়াহে শুভ ৰত্ন ধাৰণ কৰিব",
        "gem_avoid_coral": "তীক্ষ্ণ বা মাংগলিক মংগল থকাত অভিজ্ঞ বিচাৰ অবিহনে ৰঙা প্ৰৱাল (মুংগা) পিন্ধা অনুচিত",
        "gochar_header_lagna": "লগ্নৰ পৰা গোচৰ ({lagna})",
        "gochar_header_moon": "জন্ম ৰাশিৰ পৰা গোচৰ ({moon})",
        "dasha_active": "বৰ্তমান দশা: {maha} মহাদশা → {antar} অন্তৰ্দশা",
        "dasha_position": "জন্মকুণ্ডলীত {planet} {house}-ত ({rashi} ৰাশি, {nakshatra} নক্ষত্ৰত) অৱস্থিত।",
        "dasha_default_positive": "সংযম আৰু শৃংখলাবদ্ধ প্ৰচেষ্টাৰে এই সময়ত সুস্থিৰ অগ্ৰগতি সম্ভৱ।",
        "summary_strong": "শক্তিশালী আৰু শুভ",
        "summary_balanced": "মধ্যম / মিশ্ৰিত",
        "summary_challenged": "সাৱধানতা ও উপায় আৱশ্যক",
        "occupants": "স্থিত গ্ৰহ",
        "lord": "অধিপতি",
        "none": "শূন্য",
        "aspects_label": "দৃষ্টি",
        "house_good": "শুভ ফলাফল",
        "house_bad": "সাৱধানতাৰ ক্ষেত্ৰ",
        "table_title": "দ্বাদশ ভাবৰ সংক্ষিপ্ত তালিকা",
        "col_house": "ভাব / স্থান",
        "col_lord": "অধিপতি ও স্থান",
        "col_planets": "স্থিত গ্ৰহ ও দৃষ্টি",
        "col_nature": "কাৰকত্ব ও স্থিতি",
    },
    "bn": {
        "report_title": "বৈদিক জ্যোতিষের সম্পূর্ণ জীবন ও দশা বিশ্লেষণ রিপোর্ট",
        "no_owned_house": "নিজস্ব রাশি নেই (স্থিত রাশি অনুযায়ী ফল)",
        "male": "পুরুষ",
        "female": "মহিলা",
        "and": "এবং",
        "dignity_exalted": "উচ্চস্থ",
        "dignity_debil": "নীচস্থ",
        "dignity_mt": "মূলত্রিকোণ",
        "dignity_own": "স্বগৃহী",
        "dignity_friend": "মিত্র রাশি",
        "dignity_enemy": "শত্রু রাশি",
        "dignity_neutral": "সম রাশি",
        "status_tikshna": "তীক্ষ্ণ নক্ষত্র",
        "status_dusthana": "দুঃস্থান",
        "status_weak": "দুর্বল / পীড়িত",
        "gem_safe_benefic": "অভিজ্ঞ জ্যোতিষীর পরামর্শ নিয়ে কেবল লগ্নপতি ({l1}) বা সপ্তমপতি ({l7}) শুভ থাকলে রত্ন ধারণ করুন",
        "gem_avoid_coral": "তীক্ষ্ণ বা মাঙ্গলিক মঙ্গল থাকার কারণে বিশেষজ্ঞের বিচার ছাড়া রক্তপ্রবাল ধারণ এড়িয়ে চলুন",
        "gochar_header_lagna": "লগ্ন থেকে গোচর ({lagna})",
        "gochar_header_moon": "চন্দ্র রাশি থেকে গোচর ({moon})",
        "dasha_active": "বর্তমান দশা: {maha} মহাদশা → {antar} অন্তর্দশা",
        "dasha_position": "জন্মকুণ্ডলীতে {planet} {house}-এ ({rashi} রাশি, {nakshatra} নক্ষত্রে) অবস্থান করছে।",
        "dasha_default_positive": "শৃঙ্খলাবদ্ধ প্রচেষ্টা ও ধৈর্যের মাধ্যমে এই সময়কালে স্থিতিশীল উন্নতি সম্ভব।",
        "summary_strong": "শক্তিশালী ও শুভ",
        "summary_balanced": "মধ্যম / মিশ্র",
        "summary_challenged": "সতর্কতা ও প্রতিকার প্রয়োজন",
        "occupants": "স্থিত গ্রহ",
        "lord": "অধিপতি",
        "none": "শূন্য",
        "aspects_label": "দৃষ্টি",
        "house_good": "শুভ ফল",
        "house_bad": "সতর্কতার ক্ষেত্র",
        "table_title": "দ্বাদশ ভাবের সংক্ষিপ্ত তালিকা",
        "col_house": "ভাব / স্থান",
        "col_lord": "অধিপতি ও অবস্থান",
        "col_planets": "স্থিত গ্রহ ও দৃষ্টি",
        "col_nature": "কারকত্ব ও স্থিতি",
    },
    "hi": {
        "report_title": "वैदिक ज्योतिष संपूर्ण जीवन एवं दशा विश्लेषण रिपोर्ट",
        "no_owned_house": "स्वयं की राशि नहीं (स्थित राशि अनुसार फल)",
        "male": "पुरुष",
        "female": "महिला",
        "and": "और",
        "dignity_exalted": "उच्च",
        "dignity_debil": "नीच",
        "dignity_mt": "मूलत्रिकोण",
        "dignity_own": "स्वगृही",
        "dignity_friend": "मित्र राशि",
        "dignity_enemy": "शत्रु राशि",
        "dignity_neutral": "सम राशि",
        "status_tikshna": "तीक्ष्ण नक्षत्र",
        "status_dusthana": "दुःस्थान",
        "status_weak": "कमजोर / पीड़ित",
        "gem_safe_benefic": "योग्य ज्योतिषी की सलाह से ही लग्नेश ({l1}) या सप्तमेश ({l7}) के शुभ होने पर रत्न धारण करें",
        "gem_avoid_coral": "तीक्ष्ण या मांगलिक मंगल होने पर विशेषज्ञ परामर्श के बिना मूंगा धारण न करें",
        "gochar_header_lagna": "लग्न से गोचर ({lagna})",
        "gochar_header_moon": "चन्द्र राशि से गोचर ({moon})",
        "dasha_active": "वर्तमान दशा: {maha} महादशा → {antar} अन्तर्दशा",
        "dasha_position": "जन्मकुंडली में {planet} {house} भाव में ({rashi} राशि, {nakshatra} नक्षत्र) स्थित है।",
        "dasha_default_positive": "संयम और नियमित प्रयासों से इस दशा काल में संतुलित प्रगति संभव है।",
        "summary_strong": "मजबूत एवं शुभ",
        "summary_balanced": "मध्यम / मिश्रित",
        "summary_challenged": "सावधानी एवं उपाय आवश्यक",
        "occupants": "स्थित ग्रह",
        "lord": "अधिपति",
        "none": "रिक्त",
        "aspects_label": "दृष्टि",
        "house_good": "शुभ संकेत",
        "house_bad": "सावधानी क्षेत्र",
        "table_title": "द्वादश भाव संक्षिप्त तालिका",
        "col_house": "भाव",
        "col_lord": "भावाधिपति एवं स्थिति",
        "col_planets": "स्थित ग्रह एवं दृष्टि",
        "col_nature": "कारकत्व एवं स्थिति",
    },
}


def normalize_lang(lang: Optional[str]) -> str:
    code = (lang or "as").strip().lower()[:2]
    return code if code in SUPPORTED_LANGS else "as"


def normalize_gender(gender: Optional[str]) -> str:
    g = (gender or "Male").strip().lower()
    if any(tok in g for tok in ("female", "woman", "girl", "মহিলা", "স্ত্রী", "নারী", "নৰী", "महिला", "स्त्री")):
        return "Female"
    return "Female" if g.startswith("f") else "Male"


def sanitize_script(text: str, lang: str, strip: bool = True) -> str:
    """Enforce zero Assamese/Bengali cross-script bleed and zero 'offline' wording."""
    if not text:
        return ""
    out = str(text)
    if lang == "as":
        out = out.replace("\u09b0", "\u09f0")  # Bengali র -> Assamese ৰ
    elif lang == "bn":
        out = out.replace("\u09f0", "\u09b0").replace("\u09f1", "\u09ac")
    # Remove any accidental 'offline' marketing banner text if present
    out = re.sub(r"(?i)\bDhrubatara\s+Offline\b", "Dhrubatara AI", out)
    out = out.replace("ধ্ৰুৱতাৰা অফলাইন", "ধ্ৰুৱতৰা AI").replace("অফলাইন", "")
    # Strip markdown bold/heading markers if any slipped in
    out = re.sub(r"\*\*(.+?)\*\*", r"\1", out)
    out = re.sub(r"(?m)^#{1,6}\s+", "", out)
    return out.strip() if strip else out


def clean_unfinished_placeholders(text: str) -> str:
    return re.sub(r"\{[A-Za-z0-9_]+\}", "", text).strip()


def clamp_score(score: float) -> int:
    return max(12, min(98, int(round(score))))


def get_bar_color(score: int) -> str:
    if score >= 80:
        return "#1b7a3d"
    if score >= 60:
        return "#2e8b57"
    if score >= 45:
        return "#d48806"
    return "#b3261e"


def house_from_signs(sign_idx: int, ref_sign_idx: int) -> int:
    return ((sign_idx - ref_sign_idx + 12) % 12) + 1


def format_dms(deg_in_sign: float) -> str:
    d = int(deg_in_sign)
    rem_m = (deg_in_sign - d) * 60.0
    m = int(rem_m)
    s = int(round((rem_m - m) * 60.0))
    if s >= 60:
        s -= 60
        m += 1
    if m >= 60:
        m -= 60
        d += 1
    return f"{d:02d}°{m:02d}'{s:02d}\""


def angular_distance(lon_a: float, lon_b: float) -> float:
    diff = abs((lon_a - lon_b) % 360.0)
    return 360.0 - diff if diff > 180.0 else diff


def _resolve_expert_db_path() -> str:
    if os.path.exists(EXPERT_DB_PATH):
        return EXPERT_DB_PATH
    if os.path.exists(RAILWAY_VOLUME_EXPERT_DB):
        return RAILWAY_VOLUME_EXPERT_DB
    raise FileNotFoundError(f"Expert SQLite database missing at {EXPERT_DB_PATH}")


def _open_readonly_db() -> sqlite3.Connection:
    db_file = _resolve_expert_db_path()
    norm_path = db_file.replace("\\", "/")
    conn = sqlite3.connect(f"file:{norm_path}?mode=ro", uri=True)
    conn.row_factory = sqlite3.Row
    return conn


def _parse_birth_datetime(dob: str, tob: str) -> datetime:
    dob_clean = (dob or "").strip()
    tob_clean = (tob or "12:00").strip()
    for fmt in ("%Y-%m-%d %H:%M:%S", "%Y-%m-%d %H:%M", "%d-%m-%Y %H:%M", "%d/%m/%Y %H:%M"):
        try:
            return datetime.strptime(f"{dob_clean} {tob_clean}", fmt)
        except ValueError:
            continue
    # Try parsing date & time separately
    dt_date = datetime.strptime(dob_clean[:10], "%Y-%m-%d")
    parts = [int(x) for x in re.findall(r"\d+", tob_clean)[:3]]
    hh = parts[0] if len(parts) > 0 else 12
    mm = parts[1] if len(parts) > 1 else 0
    ss = parts[2] if len(parts) > 2 else 0
    return datetime(dt_date.year, dt_date.month, dt_date.day, hh, mm, ss)


def _compute_vimshottari_fallback(moon_lon: float, birth_dt: datetime) -> List[Dict[str, Any]]:
    nak_span = 360.0 / 27.0
    nak_idx_0 = int(moon_lon // nak_span) % 27
    frac_remaining = 1.0 - ((moon_lon % nak_span) / nak_span)
    start_lord_idx = nak_idx_0 % 9

    timeline = []
    cur_dt = birth_dt
    for step in range(9):
        idx = (start_lord_idx + step) % 9
        md_lord = DASHA_LORDS[idx]
        md_years = DASHA_YEARS[idx] * (frac_remaining if step == 0 else 1.0)
        md_days = md_years * 365.2425
        md_end = cur_dt + timedelta(days=md_days)
        subs = []
        sub_cur = cur_dt
        for a_step in range(9):
            a_idx = (idx + a_step) % 9
            ad_lord = DASHA_LORDS[a_idx]
            full_ad_days = (DASHA_YEARS[idx] * (DASHA_YEARS[a_idx] / 120.0)) * 365.2425
            sub_end = sub_cur + timedelta(days=full_ad_days)
            if sub_end > md_end:
                sub_end = md_end
            subs.append({
                "ad_lord_en": ad_lord,
                "start": sub_cur.strftime("%d/%m/%Y"),
                "end": sub_end.strftime("%d/%m/%Y"),
            })
            sub_cur = sub_end
        timeline.append({
            "md_lord_en": md_lord,
            "start": cur_dt.strftime("%d/%m/%Y"),
            "end": md_end.strftime("%d/%m/%Y"),
            "sub_dasas": subs,
        })
        cur_dt = md_end
    return timeline


def _find_active_dasha(dasa_hierarchy: List[Dict[str, Any]], now_date=None) -> Tuple[str, str]:
    target = now_date or datetime.now().date()
    maha_lord = "Jupiter"
    antar_lord = "Saturn"

    def _pdate(s: str):
        return datetime.strptime(s.strip(), "%d/%m/%Y").date()

    for md in dasa_hierarchy or []:
        try:
            s_dt = _pdate(md["start"])
            e_dt = _pdate(md["end"])
            if s_dt <= target <= e_dt:
                maha_lord = md.get("md_lord_en") or md.get("md_lord") or maha_lord
                for ad in md.get("sub_dasas", []):
                    try:
                        as_dt = _pdate(ad["start"])
                        ae_dt = _pdate(ad["end"])
                        if as_dt <= target <= ae_dt:
                            antar_lord = ad.get("ad_lord_en") or ad.get("ad_lord") or antar_lord
                            return maha_lord, antar_lord
                    except Exception:
                        continue
                if md.get("sub_dasas"):
                    antar_lord = md["sub_dasas"][0].get("ad_lord_en", antar_lord)
                return maha_lord, antar_lord
        except Exception:
            continue
    if dasa_hierarchy:
        maha_lord = dasa_hierarchy[0].get("md_lord_en", maha_lord)
        subs = dasa_hierarchy[0].get("sub_dasas") or []
        if subs:
            antar_lord = subs[0].get("ad_lord_en", antar_lord)
    return maha_lord, antar_lord


class ExpertDatabaseEngine:
    """Encapsulates DB reference lookup & complete Vedic prediction rules."""

    def __init__(self, conn: sqlite3.Connection, lang: str):
        self.conn = conn
        self.lang = normalize_lang(lang)
        self.ui = UI_TEXT[self.lang]
        self._load_reference_tables()

    def _load_reference_tables(self) -> None:
        c = self.conn.cursor()
        self.planets_ref: Dict[str, Dict[str, Any]] = {}
        for row in c.execute("SELECT * FROM planets_ref ORDER BY sort_order").fetchall():
            d = dict(row)
            d["own_signs_set"] = {int(x) for x in (d.get("own_signs") or "").split(",") if x.strip() != ""}
            d["friends_set"] = {x.strip() for x in (d.get("friends") or "").split(",") if x.strip()}
            d["enemies_set"] = {x.strip() for x in (d.get("enemies") or "").split(",") if x.strip()}
            d["neutrals_set"] = {x.strip() for x in (d.get("neutrals") or "").split(",") if x.strip()}
            self.planets_ref[d["planet_code"]] = d

        self.planet_names: Dict[str, Tuple[str, str]] = {}
        for row in c.execute(
            "SELECT planet_code, display_name, karakattva_summary FROM planet_names WHERE language=?",
            (self.lang,),
        ).fetchall():
            self.planet_names[row["planet_code"]] = (
                sanitize_script(row["display_name"], self.lang),
                sanitize_script(row["karakattva_summary"], self.lang),
            )

        self.rashi_names: Dict[int, str] = {}
        for row in c.execute(
            "SELECT sign_idx, display_name FROM rashi_names WHERE language=?",
            (self.lang,),
        ).fetchall():
            self.rashi_names[int(row["sign_idx"])] = sanitize_script(row["display_name"], self.lang)

        self.nak_ref: Dict[int, Dict[str, Any]] = {}
        nak_list = NAKSHATRA_NAMES[self.lang]
        for row in c.execute("SELECT * FROM nakshatra_ref ORDER BY nak_idx").fetchall():
            d = dict(row)
            idx = int(d["nak_idx"])
            d["display_name"] = nak_list[idx - 1] if 1 <= idx <= 27 else d["name_en"]
            d["is_tikshna_flag"] = bool(d["is_tikshna"])
            self.nak_ref[idx] = d

        self.stitch: Dict[str, str] = {}
        for row in c.execute(
            "SELECT slot_key, connector_text FROM stitch_connectors WHERE language=?",
            (self.lang,),
        ).fetchall():
            self.stitch[row["slot_key"]] = sanitize_script(row["connector_text"], self.lang, strip=False)

        self.house_descs: Dict[int, Dict[str, str]] = {}
        for row in c.execute(
            "SELECT * FROM house_descriptions WHERE language=? ORDER BY house_num",
            (self.lang,),
        ).fetchall():
            h_num = int(row["house_num"])
            self.house_descs[h_num] = {
                "house_name": sanitize_script(row["house_name"], self.lang),
                "significations": sanitize_script(row["significations"], self.lang),
                "good_effect_text": sanitize_script(row["good_effect_text"], self.lang),
                "bad_effect_text": sanitize_script(row["bad_effect_text"], self.lang),
            }

        self.health_bodyparts: Dict[int, Dict[str, str]] = {}
        for row in c.execute(
            "SELECT * FROM health_house_bodyparts WHERE language=? ORDER BY house_num",
            (self.lang,),
        ).fetchall():
            self.health_bodyparts[int(row["house_num"])] = {
                k: sanitize_script(row[k], self.lang) if isinstance(row[k], str) else row[k]
                for k in row.keys()
            }

        self.health_karakas: Dict[str, Dict[str, str]] = {}
        for row in c.execute(
            "SELECT * FROM health_planet_karakas WHERE language=?",
            (self.lang,),
        ).fetchall():
            self.health_karakas[row["planet_code"]] = {
                k: sanitize_script(row[k], self.lang) if isinstance(row[k], str) else row[k]
                for k in row.keys()
            }

        self.health_templates: Dict[str, str] = {}
        for row in c.execute(
            "SELECT template_key, template_text FROM health_medical_templates WHERE language=?",
            (self.lang,),
        ).fetchall():
            self.health_templates[row["template_key"]] = sanitize_script(row["template_text"], self.lang)

        self.kartari_rules: Dict[str, Dict[str, Any]] = {}
        for row in c.execute(
            "SELECT * FROM kartari_surround_rules WHERE language=?",
            (self.lang,),
        ).fetchall():
            self.kartari_rules[row["rule_code"]] = {
                "rule_code": row["rule_code"],
                "category": row["category"],
                "score_delta": int(row["score_delta"]),
                "heading": sanitize_script(row["heading"], self.lang),
                "template_text": sanitize_script(row["template_text"], self.lang),
            }

        self.yogas_catalog: Dict[str, Dict[str, Any]] = {}
        for row in c.execute(
            "SELECT * FROM yogas_catalog WHERE language=?",
            (self.lang,),
        ).fetchall():
            self.yogas_catalog[row["yoga_code"]] = {
                "yoga_code": row["yoga_code"],
                "yoga_name": sanitize_script(row["yoga_name"], self.lang),
                "category": row["category"],
                "score_delta": int(row["score_delta"]),
                "affected_domains": {d.strip() for d in (row["affected_domains"] or "").split(",") if d.strip()},
                "description_text": sanitize_script(row["description_text"], self.lang),
            }

        # Verify nakshatra_predictions accessible in all 4 languages (schema completeness)
        c.execute("SELECT COUNT(*) FROM nakshatra_predictions WHERE language=?", (self.lang,)).fetchone()

    def p_name(self, code: str) -> str:
        return self.planet_names.get(code, (code, ""))[0]

    def p_karak(self, code: str) -> str:
        return self.planet_names.get(code, (code, ""))[1]

    def r_name(self, sign_idx: int) -> str:
        return self.rashi_names.get(sign_idx % 12, f"Sign {sign_idx}")

    def h_ord(self, h: int) -> str:
        ords = HOUSE_ORDINAL[self.lang]
        return ords[h - 1] if 1 <= h <= 12 else str(h)

    def h_name_full(self, h: int) -> str:
        if h in self.house_descs:
            return self.house_descs[h]["house_name"]
        return self.h_ord(h)

    def get_owned_houses_text(self, planet_code: str) -> str:
        houses = [h for h in range(1, 13) if self._house_lord_of_planet(h, planet_code)]
        # Helper needs lagna sign; overridden in context formatting via owned_houses field
        return ", ".join(self.h_ord(h) for h in houses) if houses else self.ui["no_owned_house"]

    def _house_lord_of_planet(self, house_num: int, planet_code: str) -> bool:
        return False

    def build_chart_context(
        self,
        name: str,
        gender: str,
        dob: str,
        tob: str,
        place: str,
        lat: float,
        lon: float,
        timezone: float,
        dasa_hierarchy: Optional[List[Dict[str, Any]]] = None,
        maha_lord_override: Optional[str] = None,
        antar_lord_override: Optional[str] = None,
    ) -> Dict[str, Any]:
        birth_dt = _parse_birth_datetime(dob, tob)
        hour_val = birth_dt.hour + birth_dt.minute / 60.0 + birth_dt.second / 3600.0
        jd = swe.julday(birth_dt.year, birth_dt.month, birth_dt.day, hour_val - float(timezone))
        swe.set_sid_mode(swe.SIDM_LAHIRI, 0, 0)
        ayanamsa = swe.get_ayanamsa(jd)

        _, ascmc = swe.houses(jd, float(lat), float(lon), b"P")
        asc_lon = (ascmc[0] - ayanamsa) % 360.0
        lagna_sign = int(asc_lon // 30.0) % 12
        lagna_deg = asc_lon % 30.0

        # Calculate 9 planet positions
        raw_lon: Dict[str, float] = {}
        raw_retro: Dict[str, bool] = {}
        for code in PLANET_ORDER:
            if code == "Ketu":
                raw_lon["Ketu"] = (raw_lon["Rahu"] + 180.0) % 360.0
                raw_retro["Ketu"] = True
                continue
            pid = SWE_PLANET_IDS[code]
            pos, _ = swe.calc_ut(jd, pid, swe.FLG_SIDEREAL | swe.FLG_SWIEPH)
            raw_lon[code] = pos[0] % 360.0
            if code == "Rahu":
                raw_retro[code] = True
            elif code in ("Sun", "Moon"):
                raw_retro[code] = False
            else:
                if check_bakri_by_degree_diff is not None:
                    raw_retro[code] = bool(check_bakri_by_degree_diff(birth_dt, pid))
                else:
                    raw_retro[code] = bool(pos[3] < 0)

        sun_lon = raw_lon["Sun"]
        moon_sign = int(raw_lon["Moon"] // 30.0) % 12

        # Compute House Lords (1..12)
        house_lords: Dict[int, str] = {}
        for h in range(1, 13):
            h_sign = (lagna_sign + h - 1) % 12
            house_lords[h] = SIGN_LORDS[h_sign]

        planets: Dict[str, Dict[str, Any]] = {}
        nak_span = 360.0 / 27.0
        pada_span = 360.0 / 108.0

        for code in PLANET_ORDER:
            lon_val = raw_lon[code]
            sign_idx = int(lon_val // 30.0) % 12
            deg_in_sign = lon_val % 30.0
            nak_idx = max(1, min(27, int(lon_val // nak_span) + 1))
            pada = max(1, min(4, int((lon_val % nak_span) // pada_span) + 1))
            nak_info = self.nak_ref[nak_idx]
            nak_lord = nak_info["lord_planet"]

            house = house_from_signs(sign_idx, lagna_sign)
            moon_house = house_from_signs(sign_idx, moon_sign)
            is_retro = raw_retro[code]

            # Combust calculation
            is_combust = False
            ref = self.planets_ref[code]
            if code not in ("Sun", "Rahu", "Ketu"):
                c_raw = ref.get("combust_deg_retro") if is_retro else ref.get("combust_deg")
                c_deg = float(c_raw) if c_raw is not None else 0.0
                if c_deg > 0 and angular_distance(lon_val, sun_lon) <= c_deg:
                    is_combust = True

            # Dignity
            dignity = self._compute_dignity(code, sign_idx, deg_in_sign, ref)
            func_nature = self._compute_functional_nature(lagna_sign, code)
            digbala = DIGBALA_HOUSE.get(code, 0) == house
            owned = [h for h in range(1, 13) if house_lords[h] == code]
            owned_txt = (
                ", ".join(self.h_ord(h) for h in owned)
                if owned
                else self.ui["no_owned_house"]
            )

            planets[code] = {
                "code": code,
                "name": self.p_name(code),
                "karak": self.p_karak(code),
                "lon": lon_val,
                "sign": sign_idx,
                "rashi": self.r_name(sign_idx),
                "deg": deg_in_sign,
                "dms": format_dms(deg_in_sign),
                "house": house,
                "moon_house": moon_house,
                "nak_idx": nak_idx,
                "nak_name": nak_info["display_name"],
                "nak_pada": pada,
                "nak_lord": nak_lord,
                "nak_lord_name": self.p_name(nak_lord),
                "is_tikshna": bool(nak_info["is_tikshna_flag"]),
                "is_retrograde": is_retro,
                "is_combust": is_combust,
                "dignity": dignity,
                "func_nature": func_nature,
                "has_digbala": digbala,
                "owned_houses": owned,
                "owned_houses_text": owned_txt,
                "dispositor": SIGN_LORDS[sign_idx],
            }

        # Attach nakshatra_lord_house now that all 9 planets are built
        for code, p in planets.items():
            nl = planets[p["nak_lord"]]
            p["nak_lord_house"] = nl["house"]
            p["nak_lord_nak"] = nl["nak_name"]
            p["nak_lord_is_tikshna"] = nl["is_tikshna"]

        # House occupants
        house_occupants: Dict[int, List[str]] = {h: [] for h in range(1, 13)}
        for code in PLANET_ORDER:
            house_occupants[planets[code]["house"]].append(code)

        # Planetary aspects
        aspects = self._compute_aspects(planets)

        # Live Gochar (current UTC sky in Sidereal Lahiri)
        now_utc = datetime.utcnow()
        jd_now = swe.julday(
            now_utc.year,
            now_utc.month,
            now_utc.day,
            now_utc.hour + now_utc.minute / 60.0 + now_utc.second / 3600.0,
        )
        transit_signs: Dict[str, int] = {}
        for code in PLANET_ORDER:
            if code == "Ketu":
                transit_signs["Ketu"] = (transit_signs["Rahu"] + 6) % 12
                continue
            pos_t, _ = swe.calc_ut(jd_now, SWE_PLANET_IDS[code], swe.FLG_SIDEREAL | swe.FLG_SWIEPH)
            transit_signs[code] = int((pos_t[0] % 360.0) // 30.0) % 12

        # Active Dasha / Antardasha
        timeline = dasa_hierarchy if dasa_hierarchy else _compute_vimshottari_fallback(raw_lon["Moon"], birth_dt)
        auto_maha, auto_antar = _find_active_dasha(timeline)
        maha_lord = (maha_lord_override or "").strip() or auto_maha
        antar_lord = (antar_lord_override or "").strip() or auto_antar
        if maha_lord not in planets:
            maha_lord = auto_maha
        if antar_lord not in planets:
            antar_lord = auto_antar

        ctx = {
            "name": (name or "").strip() or "Native",
            "gender": normalize_gender(gender),
            "dob": birth_dt.strftime("%Y-%m-%d"),
            "tob": birth_dt.strftime("%H:%M"),
            "place": (place or "").strip(),
            "lat": float(lat),
            "lon": float(lon),
            "timezone": float(timezone),
            "lagna_sign": lagna_sign,
            "lagna_rashi": self.r_name(lagna_sign),
            "lagna_deg": lagna_deg,
            "lagna_dms": format_dms(lagna_deg),
            "moon_sign": moon_sign,
            "moon_rashi": self.r_name(moon_sign),
            "house_lords": house_lords,
            "lagna_lord": house_lords[1],
            "l5_lord": house_lords[5],
            "l7_lord": house_lords[7],
            "planets": planets,
            "house_occupants": house_occupants,
            "aspects": aspects,
            "transit_signs": transit_signs,
            "maha_lord": maha_lord,
            "antar_lord": antar_lord,
            "auto_maha_lord": auto_maha,
            "auto_antar_lord": auto_antar,
            "dasha_timeline": timeline,
        }
        return ctx

    def _compute_dignity(self, code: str, sign_idx: int, deg_in_sign: float, ref: Dict[str, Any]) -> str:
        ex_s = int(ref["exalt_sign"]) if ref.get("exalt_sign") is not None else -1
        db_s = int(ref["debil_sign"]) if ref.get("debil_sign") is not None else -1
        mt_s = int(ref["moolatrikona_sign"]) if ref.get("moolatrikona_sign") is not None else -1
        mt_from = float(ref["mt_deg_from"]) if ref.get("mt_deg_from") is not None else 0.0
        mt_to = float(ref["mt_deg_to"]) if ref.get("mt_deg_to") is not None else 30.0
        if ex_s >= 0 and sign_idx == ex_s:
            return "EXALTED"
        if db_s >= 0 and sign_idx == db_s:
            return "DEBILITATED"
        if mt_s >= 0 and sign_idx == mt_s and mt_from <= deg_in_sign <= mt_to:
            return "MOOLATRIKONA"
        if sign_idx in ref["own_signs_set"]:
            return "OWN_SIGN"
        lord = SIGN_LORDS[sign_idx]
        if lord == code:
            return "OWN_SIGN"
        if lord in ref["friends_set"]:
            return "FRIEND_SIGN"
        if lord in ref["enemies_set"]:
            return "ENEMY_SIGN"
        return "NEUTRAL_SIGN"

    def _compute_functional_nature(self, lagna_sign: int, planet_code: str) -> str:
        if planet_code in ("Rahu", "Ketu"):
            return "MALEFIC"
        ruled = []
        for h in range(1, 13):
            if SIGN_LORDS[(lagna_sign + h - 1) % 12] == planet_code:
                ruled.append(h)
        if not ruled:
            return "NEUTRAL"
        has_trikona = any(h in (1, 5, 9) for h in ruled)
        has_kendra = any(h in (4, 7, 10) for h in ruled)
        if 1 in ruled:
            return "BENEFIC"
        if has_trikona and has_kendra:
            return "YOGAKARAKA"
        if has_trikona:
            return "BENEFIC"
        if any(h in (3, 6, 8, 11, 12) for h in ruled):
            return "MALEFIC"
        return "NEUTRAL"

    def _compute_aspects(self, planets: Dict[str, Dict[str, Any]]) -> List[Dict[str, Any]]:
        by_house: Dict[int, List[str]] = {h: [] for h in range(1, 13)}
        for code, p in planets.items():
            by_house[p["house"]].append(code)

        aspects: List[Dict[str, Any]] = []
        for code in PLANET_ORDER:
            h = planets[code]["house"]
            offsets = [7]
            if code == "Mars":
                offsets.extend([4, 8])
            elif code in ("Jupiter", "Rahu", "Ketu"):
                offsets.extend([5, 9])
            elif code == "Saturn":
                offsets.extend([3, 10])
            for off in offsets:
                target_h = ((h - 1 + off - 1) % 12) + 1
                aspects.append({
                    "aspecting": code,
                    "offset": off,
                    "target_house": target_h,
                    "target_planets": list(by_house[target_h]),
                })
        return aspects

    def _dignity_label(self, dignity: str) -> str:
        mapping = {
            "EXALTED": self.ui["dignity_exalted"],
            "DEBILITATED": self.ui["dignity_debil"],
            "MOOLATRIKONA": self.ui["dignity_mt"],
            "OWN_SIGN": self.ui["dignity_own"],
            "FRIEND_SIGN": self.ui["dignity_friend"],
            "ENEMY_SIGN": self.ui["dignity_enemy"],
            "NEUTRAL_SIGN": self.ui["dignity_neutral"],
        }
        return mapping.get(dignity, dignity)

    def _format_placeholders(
        self,
        text: str,
        ctx: Dict[str, Any],
        p: Optional[Dict[str, Any]] = None,
        extra: Optional[Dict[str, Any]] = None,
    ) -> str:
        if not text:
            return ""
        p = p or ctx["planets"]["Sun"]
        l1 = ctx["lagna_lord"]
        l5 = ctx["l5_lord"]
        l7 = ctx["l7_lord"]
        p_l1 = ctx["planets"][l1]
        p_l5 = ctx["planets"][l5]
        p_l7 = ctx["planets"][l7]

        replacements = {
            "{PLANET}": p["name"],
            "{HOUSE}": self.h_ord(p["house"]),
            "{HOUSE_NAME}": self.h_name_full(p["house"]),
            "{RASHI}": p["rashi"],
            "{DEGREE}": p["dms"],
            "{NAK_NAME}": p["nak_name"],
            "{NAK_PADA}": str(p["nak_pada"]),
            "{NAK_LORD}": p["nak_lord_name"],
            "{NAK_LORD_HOUSE}": self.h_ord(p["nak_lord_house"]),
            "{NAK_LORD_NAK}": p["nak_lord_nak"],
            "{KARAK}": p["karak"],
            "{OWNED_HOUSES}": p["owned_houses_text"],
            "{DIGNITY}": self._dignity_label(p["dignity"]),
            "{L1_NAME}": p_l1["name"],
            "{L5_NAME}": p_l5["name"],
            "{L5_HOUSE}": self.h_ord(p_l5["house"]),
            "{L5_DEG}": f"{p_l5['deg']:.1f}°",
            "{L7_NAME}": p_l7["name"],
            "{MARS_H_LAGNA}": self.h_ord(ctx["planets"]["Mars"]["house"]),
            "{MARS_H_MOON}": self.h_ord(ctx["planets"]["Mars"]["moon_house"]),
            "{MARS_NAK}": ctx["planets"]["Mars"]["nak_name"],
            "{RAHU_NAK}": ctx["planets"]["Rahu"]["nak_name"],
            "{MAHA_LORD}": self.p_name(ctx["maha_lord"]),
            "{ANTAR_LORD}": self.p_name(ctx["antar_lord"]),
            "{LAGNA_RASHI}": ctx["lagna_rashi"],
            "{MOON_RASHI}": ctx["moon_rashi"],
        }
        if extra:
            for k, v in extra.items():
                key = k if k.startswith("{") else "{" + k + "}"
                replacements[key] = str(v)

        res = text
        for k, v in replacements.items():
            if k in res:
                res = res.replace(k, v)
        return sanitize_script(clean_unfinished_placeholders(res), self.lang)

    # ─── SQL QUERY HELPERS (All parameterized, read-only) ──────────────

    def _query_base_prediction(self, planet_code: str, house_num: int, domain_key: str) -> Optional[Dict[str, Any]]:
        c = self.conn.cursor()
        row = c.execute(
            "SELECT base_score, title, prediction_text, remedy_hint FROM base_predictions "
            "WHERE language=? AND planet_code=? AND house_num=? AND domain_key=? LIMIT 1",
            (self.lang, planet_code, house_num, domain_key),
        ).fetchone()
        if row:
            d = dict(row)
            d["is_domain_specific"] = True
            return d
        row = c.execute(
            "SELECT base_score, title, prediction_text, remedy_hint FROM base_predictions "
            "WHERE language=? AND planet_code=? AND house_num=? AND domain_key='general' LIMIT 1",
            (self.lang, planet_code, house_num),
        ).fetchone()
        if row:
            d = dict(row)
            d["is_domain_specific"] = False
            return d
        return None

    def _query_modifier(self, modifier_type: str, planet_code: str = "ALL") -> Optional[Dict[str, Any]]:
        c = self.conn.cursor()
        row = c.execute(
            "SELECT score_delta, connector_text, effect_text FROM planet_modifiers "
            "WHERE language=? AND modifier_type=? AND planet_code=? LIMIT 1",
            (self.lang, modifier_type, planet_code),
        ).fetchone()
        if not row and planet_code != "ALL":
            row = c.execute(
                "SELECT score_delta, connector_text, effect_text FROM planet_modifiers "
                "WHERE language=? AND modifier_type=? AND planet_code='ALL' LIMIT 1",
                (self.lang, modifier_type),
            ).fetchone()
        return dict(row) if row else None

    def _query_special_nak(self, rule_code: str, planet_code: str = "ALL") -> Optional[Dict[str, Any]]:
        c = self.conn.cursor()
        row = c.execute(
            "SELECT score_delta, severity, heading, template_text FROM special_nakshatra_rules "
            "WHERE language=? AND rule_code=? AND planet_code=? LIMIT 1",
            (self.lang, rule_code, planet_code),
        ).fetchone()
        if not row and planet_code != "ALL":
            row = c.execute(
                "SELECT score_delta, severity, heading, template_text FROM special_nakshatra_rules "
                "WHERE language=? AND rule_code=? AND planet_code='ALL' LIMIT 1",
                (self.lang, rule_code),
            ).fetchone()
        return dict(row) if row else None

    def _query_aspect_rule(self, aspecting: str, target_planet: str) -> Optional[Dict[str, Any]]:
        c = self.conn.cursor()
        row = c.execute(
            "SELECT score_delta, effect_text FROM aspect_rules "
            "WHERE language=? AND aspecting_planet=? AND target_planet_or_house=? LIMIT 1",
            (self.lang, aspecting, target_planet),
        ).fetchone()
        return dict(row) if row else None

    def _query_domain_score_template(self, domain_key: str, score: int) -> Optional[Dict[str, Any]]:
        c = self.conn.cursor()
        row = c.execute(
            "SELECT tier_label, domain_title, verdict_text, remedy_text FROM domain_score_templates "
            "WHERE language=? AND domain_key=? AND ? BETWEEN min_score AND max_score LIMIT 1",
            (self.lang, domain_key, score),
        ).fetchone()
        if not row:
            row = c.execute(
                "SELECT tier_label, domain_title, verdict_text, remedy_text FROM domain_score_templates "
                "WHERE language=? AND domain_key=? ORDER BY min_score DESC LIMIT 1",
                (self.lang, domain_key),
            ).fetchone()
        return dict(row) if row else None

    def _query_conjunction_pair(self, p1: str, p2: str) -> Optional[Dict[str, Any]]:
        c = self.conn.cursor()
        row = c.execute(
            "SELECT * FROM conjunction_pair_rules "
            "WHERE language=? AND ((planet_a=? AND planet_b=?) OR (planet_a=? AND planet_b=?)) LIMIT 1",
            (self.lang, p1, p2, p2, p1),
        ).fetchone()
        return dict(row) if row else None

    def _query_love_rule(self, rule_code: str) -> Optional[Dict[str, Any]]:
        c = self.conn.cursor()
        row = c.execute(
            "SELECT * FROM love_yoga_rules WHERE language=? AND rule_code=? LIMIT 1",
            (self.lang, rule_code),
        ).fetchone()
        return dict(row) if row else None

    def _query_marriage_sutra(self, rule_code: str) -> Optional[Dict[str, Any]]:
        c = self.conn.cursor()
        row = c.execute(
            "SELECT * FROM marriage_sutra_rules WHERE language=? AND rule_code=? LIMIT 1",
            (self.lang, rule_code),
        ).fetchone()
        return dict(row) if row else None

    def _query_marriage_profile(self, category: str, key_code: str) -> Optional[Dict[str, Any]]:
        c = self.conn.cursor()
        row = c.execute(
            "SELECT title, prediction_text FROM marriage_planet_h7_lord_rules "
            "WHERE language=? AND category=? AND key_code=? LIMIT 1",
            (self.lang, category, key_code),
        ).fetchone()
        return dict(row) if row else None

    # ─── RULE EVALUATORS ─────────────────────────────────────────────

    def _evaluate_special_nak_rules(
        self,
        ctx: Dict[str, Any],
        p: Dict[str, Any],
        skip_tikshna: bool = False,
        include_custom_rules: bool = True,
    ) -> Tuple[int, List[str]]:
        delta = 0
        texts: List[str] = []
        nl_house = p["nak_lord_house"]

        # Sutra 1: Nakshatra lord house quality
        if nl_house in DUSTHANA_HOUSES:
            if p["house"] in (1, 2, 4, 5, 7, 9, 10, 11):
                pass  # NAK_LORD_BAD still applies below cleanly
            rule = self._query_special_nak("NAK_LORD_BAD", p["code"])
            if rule:
                delta += int(round(int(rule["score_delta"]) * 0.65))
                texts.append(self._format_placeholders(rule["template_text"], ctx, p))
        elif nl_house in GOOD_NAK_LORD_HOUSES:
            code_to_use = "BAD_PLANET_GOOD_NAK_LORD" if p["code"] in ("Saturn", "Rahu", "Ketu", "Mars") and p["house"] in DUSTHANA_HOUSES else "NAK_LORD_GOOD"
            rule = self._query_special_nak(code_to_use, p["code"])
            if rule:
                delta += int(round(int(rule["score_delta"]) * 0.65))
                texts.append(self._format_placeholders(rule["template_text"], ctx, p))
        else:
            rule = self._query_special_nak("NAK_LORD_NEUTRAL", p["code"])
            if rule:
                delta += int(round(int(rule["score_delta"]) * 0.65))
                texts.append(self._format_placeholders(rule["template_text"], ctx, p))

        # Sutra 2 & 3: Tikshna rules (strictly omitted in Love domain per spec)
        if not skip_tikshna:
            if p["is_tikshna"]:
                rule = self._query_special_nak("TIKSHNA_NAKSHATRA", p["code"])
                if rule:
                    delta += int(round(int(rule["score_delta"]) * 0.75))
                    texts.append(self._format_placeholders(rule["template_text"], ctx, p))
            if p["nak_lord_is_tikshna"] and p["nak_lord"] != p["code"]:
                rule = self._query_special_nak("TIKSHNA_NAK_LORD", p["code"])
                if rule:
                    delta += int(round(int(rule["score_delta"]) * 0.5))
                    texts.append(self._format_placeholders(rule["template_text"], ctx, p))

        # Custom Conditional Rules (skipped in Marriage domain, where Marriage sutras govern)
        if include_custom_rules:
            fired_h9_bad = False
            if p["house"] == 9 and nl_house in DUSTHANA_HOUSES:
                r = self._query_special_nak("HOUSE9_NAK_LORD_BAD", p["code"])
                if r:
                    delta += int(round(int(r["score_delta"]) * 0.65))
                    texts.append(self._format_placeholders(r["template_text"], ctx, p))
                    fired_h9_bad = True

            if (not fired_h9_bad) and p["house"] in (1, 2, 4, 5, 7, 10, 11) and nl_house in DUSTHANA_HOUSES:
                r = self._query_special_nak("GOOD_HOUSE_NAK_LORD_BAD", p["code"])
                if r:
                    delta += int(round(int(r["score_delta"]) * 0.65))
                    texts.append(self._format_placeholders(r["template_text"], ctx, p))
                r_age = self._query_special_nak("MATURITY_AGE_GOOD_HOUSE", p["code"])
                if r_age:
                    texts.append(self._format_placeholders(r_age["template_text"], ctx, p))

            if p["code"] == "Jupiter" and p["dignity"] == "DEBILITATED" and p["house"] in (5, 7, 9) and nl_house in GOOD_NAK_LORD_HOUSES:
                r_j = self._query_special_nak("DEBIL_JUP_579_NAK_GOOD", "Jupiter")
                if r_j:
                    delta += int(round(int(r_j["score_delta"]) * 0.65))
                    texts.append(self._format_placeholders(r_j["template_text"], ctx, p))

            if p["code"] == "Jupiter" and p["house"] == 12:
                r_12 = self._query_special_nak("JUPITER_HOUSE_12", "Jupiter")
                if r_12:
                    delta += int(round(int(r_12["score_delta"]) * 0.65))
                    texts.append(self._format_placeholders(r_12["template_text"], ctx, p))

        return delta, texts

    def _detect_yogas_and_doshas(self, ctx: Dict[str, Any]) -> List[Dict[str, Any]]:
        planets = ctx["planets"]
        occ = ctx["house_occupants"]
        lagna_sign = ctx["lagna_sign"]
        hl = ctx["house_lords"]
        detected: List[Dict[str, Any]] = []

        def _add(code: str, p_for_fmt: Optional[Dict[str, Any]] = None) -> None:
            y = self.yogas_catalog.get(code)
            if not y:
                return
            item = dict(y)
            item["description_text"] = self._format_placeholders(y["description_text"], ctx, p_for_fmt)
            detected.append(item)

        jup = planets["Jupiter"]
        moon = planets["Moon"]
        sun = planets["Sun"]
        merc = planets["Mercury"]
        mars = planets["Mars"]
        ven = planets["Venus"]
        sat = planets["Saturn"]
        rahu = planets["Rahu"]
        ketu = planets["Ketu"]

        # Gajakesari: Jupiter in Kendra from Moon (1, 4, 7, 10)
        if house_from_signs(jup["sign"], moon["sign"]) in (1, 4, 7, 10):
            _add("GAJAKESARI", jup)

        # Budhaditya: Sun + Mercury same house
        if sun["house"] == merc["house"]:
            _add("BUDHADITYA", merc)

        # Chandra-Mangala: Moon + Mars same house
        if moon["house"] == mars["house"]:
            _add("CHANDRA_MANGALA", mars)

        # Pancha Mahapurusha Yogas (Kendra + Own/Exalted/Moolatrikona)
        for p_code, y_code in (("Mars", "RUCHAKA"), ("Mercury", "BHADRA"), ("Jupiter", "HAMSA"), ("Venus", "MALAVYA"), ("Saturn", "SHASHA")):
            pl = planets[p_code]
            if pl["house"] in (1, 4, 7, 10) and pl["dignity"] in ("EXALTED", "OWN_SIGN", "MOOLATRIKONA"):
                _add(y_code, pl)

        # Dhana Yoga: connection between lords of 2/11 with 1/5/9/10
        l1, l2, l5, l9, l11 = hl[1], hl[2], hl[5], hl[9], hl[11]
        wealth_lords = {l2, l11}
        trine_lords = {l1, l5, l9}
        for wl in wealth_lords:
            for tl in trine_lords:
                if wl != tl and planets[wl]["house"] == planets[tl]["house"]:
                    _add("DHANA_YOGA", planets[wl])
                    break
            else:
                continue
            break

        # Raja Yoga: Kendra lord (1,4,7,10) conjunct Trikona lord (1,5,9) or exchange
        kendra_lords = {hl[1], hl[4], hl[7], hl[10]}
        trik_lords = {hl[1], hl[5], hl[9]}
        raja_found = False
        for kl in kendra_lords:
            for tl in trik_lords:
                if kl != tl and (planets[kl]["house"] == planets[tl]["house"] or (planets[kl]["sign"] in self.planets_ref[tl]["own_signs_set"] and planets[tl]["sign"] in self.planets_ref[kl]["own_signs_set"])):
                    _add("RAJA_YOGA", planets[kl])
                    raja_found = True
                    break
            if raja_found:
                break

        # Neecha Bhanga: debilitated planet conjunct exalted planet OR dispositor in Kendra from Lagna/Moon
        for p_code in ("Sun", "Moon", "Mars", "Mercury", "Jupiter", "Venus", "Saturn"):
            pl = planets[p_code]
            if pl["dignity"] == "DEBILITATED":
                same_h_ex = any(
                    planets[other]["dignity"] == "EXALTED"
                    for other in occ[pl["house"]]
                    if other != p_code
                )
                disp_p = planets[pl["dispositor"]]
                if same_h_ex or disp_p["house"] in (1, 4, 7, 10) or disp_p["moon_house"] in (1, 4, 7, 10):
                    _add("NEECHA_BHANGA", pl)
                    break

        # Viparita Raja Yoga: lord of 6, 8, or 12 placed inside 6, 8, or 12
        for dh in (6, 8, 12):
            dl = hl[dh]
            if planets[dl]["house"] in (6, 8, 12):
                _add("VIPARITA_RAJA", planets[dl])
                break

        # Benefics in 6th AND 12th (Jupiter/Venus/Mercury)
        b_list = {"Jupiter", "Venus", "Mercury"}
        if any(p in b_list for p in occ[6]) and any(p in b_list for p in occ[12]):
            _add("BENEFICS_IN_6_AND_12", jup)

        # Manglik Dosha (House 2 STRICTLY EXCLUDED -> {1, 4, 7, 8, 12} only)
        if mars["house"] in MANGLIK_HOUSES:
            _add("MANGLIK_HIGH", mars)
        elif mars["moon_house"] in MANGLIK_HOUSES:
            _add("MANGLIK_LOW", mars)

        # Kaal Sarp Dosha: all 7 planets hemmed on one side of Rahu-Ketu axis
        r_lon = rahu["lon"]
        k_lon = ketu["lon"]
        arc_rk = (k_lon - r_lon) % 360.0
        cw_all = all(0.0 <= ((planets[c]["lon"] - r_lon) % 360.0) <= arc_rk for c in ("Sun", "Moon", "Mars", "Mercury", "Jupiter", "Venus", "Saturn"))
        ccw_all = all(0.0 <= ((planets[c]["lon"] - k_lon) % 360.0) <= (360.0 - arc_rk) for c in ("Sun", "Moon", "Mars", "Mercury", "Jupiter", "Venus", "Saturn"))
        if cw_all or ccw_all:
            _add("KAAL_SARP", rahu)

        # Guru Chandala: Jupiter + Rahu or Jupiter + Ketu
        if jup["house"] == rahu["house"] or jup["house"] == ketu["house"]:
            _add("GURU_CHANDALA", jup)

        # Grahana Dosha
        if sun["house"] in (rahu["house"], ketu["house"]):
            _add("GRAHANA_SUN", sun)
        if moon["house"] in (rahu["house"], ketu["house"]):
            _add("GRAHANA_MOON", moon)

        # Angaraka Dosha: Mars + Rahu or Mars + Ketu
        if mars["house"] in (rahu["house"], ketu["house"]):
            _add("ANGARAKA", mars)

        # Vish Yoga: Saturn + Moon
        if sat["house"] == moon["house"]:
            _add("VISH_YOGA", sat)

        # Kemadruma Dosha: no planets in 2nd and 12th from Moon (excluding Sun/Rahu/Ketu) and Moon not in Kendra with benefics
        m_prev = (moon["sign"] - 1) % 12
        m_next = (moon["sign"] + 1) % 12
        flank_planets = [
            c for c in ("Mars", "Mercury", "Jupiter", "Venus", "Saturn")
            if planets[c]["sign"] in (m_prev, m_next)
        ]
        if not flank_planets and len(occ[moon["house"]]) == 1:
            _add("KEMADRUMA", moon)

        # Shakata Dosha: Jupiter in 6, 8, or 12 from Moon
        if house_from_signs(jup["sign"], moon["sign"]) in (6, 8, 12):
            _add("SHAKATA", jup)

        return detected

    # ─── SPECIAL DOMAIN ENGINES ──────────────────────────────────────

    def _build_medical_health_analysis(self, ctx: Dict[str, Any]) -> Tuple[int, List[str], List[str]]:
        paragraphs: List[str] = []
        remedies: List[str] = []
        delta = 0

        if "MED_SECTION_HEAD" in self.health_templates:
            paragraphs.append(self.health_templates["MED_SECTION_HEAD"])

        # Deep medical chart calculation: Lagna/Tridosha, Sun/Moon, 6th, 8th, 12th house/lords
        enr_delta, enr_paras, enr_rems = build_health_enrichment(self, ctx)
        delta += enr_delta
        paragraphs.extend(enr_paras)
        remedies.extend(enr_rems)

        planets = ctx["planets"]
        occ = ctx["house_occupants"]
        l1 = ctx["lagna_lord"]

        # 1. Immunity Score across Lagna Lord, Sun, Moon
        sig_strength = 0
        for code in (l1, "Sun", "Moon"):
            pl = planets[code]
            if pl["dignity"] in ("EXALTED", "MOOLATRIKONA", "OWN_SIGN", "FRIEND_SIGN"):
                sig_strength += 2
            elif pl["dignity"] in ("DEBILITATED", "ENEMY_SIGN") or pl["house"] in DUSTHANA_HOUSES or pl["is_combust"]:
                sig_strength -= 2
        if sig_strength >= 2:
            paragraphs.append(self.health_templates.get("IMMUNITY_STRONG", ""))
            delta += 4
        elif sig_strength >= -1:
            paragraphs.append(self.health_templates.get("IMMUNITY_MODERATE", ""))
        else:
            paragraphs.append(self.health_templates.get("IMMUNITY_WEAK", ""))
            delta -= 6

        # 2. Dusthana cautions (6, 8, 12)
        for dh, key in ((6, "DUSTHANA_6_CAUTION"), (8, "DUSTHANA_8_CAUTION"), (12, "DUSTHANA_12_CAUTION")):
            if occ[dh] or planets[ctx["house_lords"][dh]]["house"] in (1, dh):
                t = self.health_templates.get(key)
                if t:
                    paragraphs.append(t)

        # 3. Tikshna health caution
        for p_code in (l1, "Moon", *(occ[6])):
            pl = planets[p_code]
            if pl["is_tikshna"]:
                t = self.health_templates.get("TIKSHNA_HEALTH_CAUTION")
                hb = self.health_bodyparts.get(pl["house"], {})
                if t:
                    paragraphs.append(
                        self._format_placeholders(
                            t,
                            ctx,
                            pl,
                            {
                                "BODY_PARTS": hb.get("body_parts", ""),
                            },
                        )
                    )
                    delta -= 4
                break

        # 4. Score all 12 houses for health vulnerability and pick TOP 3 with distinct Karaka planets
        candidates: List[Tuple[int, int, str, str]] = []
        default_house_karaka = {
            1: "Sun", 2: "Mercury", 3: "Mars", 4: "Moon",
            5: "Jupiter", 6: "Saturn", 7: "Venus", 8: "Saturn",
            9: "Jupiter", 10: "Saturn", 11: "Jupiter", 12: "Ketu",
        }
        for h in range(1, 13):
            vscore = 0
            drivers: List[str] = []
            afflicting_planet = ""
            if h in DUSTHANA_HOUSES:
                vscore += 6
            for oc in occ[h]:
                if oc in NATURAL_MALEFICS:
                    vscore += 5
                    drivers.append(self.p_name(oc))
                    if not afflicting_planet:
                        afflicting_planet = oc
                if planets[oc]["dignity"] == "DEBILITATED":
                    vscore += 4
                    if self.p_name(oc) not in drivers:
                        drivers.append(self.p_name(oc))
                    if not afflicting_planet:
                        afflicting_planet = oc
                if planets[oc]["is_tikshna"]:
                    vscore += 3
            hl_code = ctx["house_lords"][h]
            hl_p = planets[hl_code]
            if hl_p["house"] in DUSTHANA_HOUSES or hl_p["dignity"] in ("DEBILITATED", "ENEMY_SIGN") or hl_p["is_combust"]:
                vscore += 4
                drivers.append(self.p_name(hl_code))
                if not afflicting_planet:
                    afflicting_planet = hl_code
            for asp in ctx["aspects"]:
                if asp["target_house"] == h and asp["aspecting"] in NATURAL_MALEFICS:
                    vscore += 2
                    aname = self.p_name(asp["aspecting"])
                    if aname not in drivers:
                        drivers.append(aname)
                    if not afflicting_planet:
                        afflicting_planet = asp["aspecting"]
            if vscore > 0:
                if not afflicting_planet:
                    afflicting_planet = default_house_karaka.get(h, "Saturn")
                candidates.append((vscore, h, ", ".join(drivers[:3]) or self.p_name(hl_code), afflicting_planet))

        candidates.sort(key=lambda x: (-x[0], x[1]))

        if candidates and "VULNERABLE_INTRO" in self.health_templates:
            paragraphs.append(self.health_templates["VULNERABLE_INTRO"])

        used_karakas = set()
        shown = 0
        line_tmpl = self.health_templates.get("VULNERABLE_HOUSE_LINE", "")
        for _, h, drivers_str, kar_code in candidates:
            if kar_code in used_karakas:
                fallback_k = default_house_karaka.get(h, kar_code)
                if fallback_k not in used_karakas:
                    kar_code = fallback_k
                else:
                    continue
            used_karakas.add(kar_code)
            hb = self.health_bodyparts.get(h, {})
            hk = self.health_karakas.get(kar_code, {})
            if line_tmpl:
                paragraphs.append(
                    self._format_placeholders(
                        line_tmpl,
                        ctx,
                        extra={
                            "HOUSE_NAME": hb.get("house_name") or hb.get("house_title") or self.h_name_full(h),
                            "DRIVERS": drivers_str,
                            "BODY_PARTS": hb.get("body_parts", ""),
                            "PROBLEMS": hb.get("health_problems", ""),
                            "KARAKA_TITLE": hk.get("planet_title", self.p_name(kar_code)),
                            "DOSHA": hk.get("dosha_humour", ""),
                            "KARAKA_NATURE": hk.get("disease_nature", ""),
                            "TIP": hk.get("preventive_tip", "") or hb.get("caution_text", ""),
                        },
                    )
                )
            if hk.get("preventive_tip"):
                remedies.append(hk["preventive_tip"])
            shown += 1
            if shown >= 4:
                break

        if "RECOVERY_VERDICT_SUFFIX" in self.health_templates:
            paragraphs.append(self.health_templates["RECOVERY_VERDICT_SUFFIX"])

        return delta, [x for x in paragraphs if x], remedies

    def _build_love_yoga_analysis(self, ctx: Dict[str, Any]) -> Tuple[int, List[str], List[str]]:
        paragraphs: List[str] = []
        remedies: List[str] = []
        planets = ctx["planets"]
        occ = ctx["house_occupants"]
        l5 = ctx["l5_lord"]
        l7 = ctx["l7_lord"]
        p_l5 = planets[l5]
        p_l7 = planets[l7]
        ven = planets["Venus"]
        mars = planets["Mars"]
        moon = planets["Moon"]
        rahu = planets["Rahu"]
        sat = planets["Saturn"]

        intro = self._query_love_rule("LOVE_INTRO_NOTE")
        if intro:
            paragraphs.append(self._format_placeholders(intro["prediction_text"], ctx, p_l5))

        pos_yogas: List[Dict[str, Any]] = []
        love_marriage_yogas: List[Dict[str, Any]] = []

        # Triple deduplication for L5 & L7 love-marriage combinations
        l5_in_h7_or_conj = p_l5["house"] == 7 or p_l5["house"] == p_l7["house"]
        l5_l7_exchanged = (
            l5 != l7
            and p_l5["sign"] in self.planets_ref[l7]["own_signs_set"]
            and p_l7["sign"] in self.planets_ref[l5]["own_signs_set"]
        )

        # Love Marriage combinations
        if p_l7["house"] == 5:
            r = self._query_love_rule("LOVE_L7_IN_H5")
            if r:
                love_marriage_yogas.append(r)
        if l5 != l7 and l5_in_h7_or_conj and not l5_l7_exchanged:
            r = self._query_love_rule("LOVE_L7_CONJ_L5")
            if r:
                love_marriage_yogas.append(r)
        if l5_l7_exchanged:
            r = self._query_love_rule("LOVE_L5_L7_EXCHANGE")
            if r:
                love_marriage_yogas.append(r)
        if ven["house"] == p_l5["house"] and l5 != "Venus":
            r = self._query_love_rule("LOVE_VEN_CONJ_L5")
            if r:
                love_marriage_yogas.append(r)
        if ven["house"] == p_l7["house"] and l7 != "Venus":
            r = self._query_love_rule("LOVE_VEN_CONJ_L7")
            if r:
                love_marriage_yogas.append(r)
        if p_l5["house"] == 11:
            r = self._query_love_rule("LOVE_L5_IN_H11")
            if r:
                love_marriage_yogas.append(r)

        # Pure Love yogas
        if ven["house"] == 5:
            r = self._query_love_rule("LOVE_VEN_H5")
            if r:
                pos_yogas.append(r)
        if ven["house"] == 7:
            r = self._query_love_rule("LOVE_VEN_H7")
            if r:
                pos_yogas.append(r)
        if ven["house"] == 11:
            r = self._query_love_rule("LOVE_VEN_H11")
            if r:
                pos_yogas.append(r)
        if ven["house"] == 12:
            r = self._query_love_rule("LOVE_VEN_H12")
            if r:
                pos_yogas.append(r)

        ven_h = ven["house"]
        if mars["house"] == ven_h and moon["house"] == ven_h:
            r = self._query_love_rule("LOVE_VEN_MARS_MOON")
            if r:
                pos_yogas.append(r)
        elif mars["house"] == ven_h and rahu["house"] == ven_h:
            r = self._query_love_rule("LOVE_VEN_MARS_RAHU")
            if r:
                pos_yogas.append(r)
        else:
            if mars["house"] == ven_h:
                r = self._query_love_rule("LOVE_VEN_MARS")
                if r:
                    pos_yogas.append(r)
            if moon["house"] == ven_h:
                r = self._query_love_rule("LOVE_VEN_MOON")
                if r:
                    pos_yogas.append(r)
            if rahu["house"] == ven_h:
                r = self._query_love_rule("LOVE_VEN_RAHU")
                if r:
                    pos_yogas.append(r)

        if mars["house"] == p_l5["house"] and rahu["house"] == mars["house"]:
            r = self._query_love_rule("LOVE_MARS_L5_WITH_RAHU")
            if r:
                pos_yogas.append(r)
        if rahu["house"] == 7:
            r = self._query_love_rule("LOVE_RAHU_H7")
            if r:
                pos_yogas.append(r)
        if rahu["house"] == 1 and planets["Ketu"]["house"] == 7:
            r = self._query_love_rule("LOVE_RAHU_H1_KETU_H7")
            if r:
                pos_yogas.append(r)
        if rahu["house"] == moon["house"]:
            r = self._query_love_rule("LOVE_RAHU_MOON")
            if r:
                pos_yogas.append(r)
        if ven["house"] == sat["house"]:
            r = self._query_love_rule("LOVE_VEN_SAT")
            if r:
                pos_yogas.append(r)

        total_pos = len(pos_yogas) + len(love_marriage_yogas)
        pos_delta = 0

        if pos_yogas:
            hdr = self._query_love_rule("LOVE_YOGA_YES_HEADER")
            if hdr:
                paragraphs.append(self._format_placeholders(hdr["prediction_text"], ctx, p_l5))
            for item in pos_yogas:
                pos_delta += int(item["score_delta"])
                paragraphs.append(self._format_placeholders(item["prediction_text"], ctx, p_l5))
                if item.get("remedy_text"):
                    remedies.append(self._format_placeholders(item["remedy_text"], ctx, p_l5))

        if love_marriage_yogas:
            lm_hdr = self._query_love_rule("LOVE_MARRIAGE_YOGA_HEADER")
            if lm_hdr:
                paragraphs.append(self._format_placeholders(lm_hdr["prediction_text"], ctx, p_l5))
            for item in love_marriage_yogas:
                pos_delta += int(item["score_delta"])
                paragraphs.append(self._format_placeholders(item["prediction_text"], ctx, p_l5))
                if item.get("remedy_text"):
                    remedies.append(self._format_placeholders(item["remedy_text"], ctx, p_l5))

        if len(love_marriage_yogas) >= 2 or (len(love_marriage_yogas) >= 1 and total_pos >= 3):
            if p_l5["dignity"] in ("EXALTED", "OWN_SIGN", "MOOLATRIKONA"):
                st = self._query_love_rule("LOVE_MARRIAGE_YOGA_STRONG")
                if st:
                    pos_delta += int(st["score_delta"])
                    paragraphs.append(self._format_placeholders(st["prediction_text"], ctx, p_l5))

        if total_pos == 0:
            no_y = self._query_love_rule("LOVE_NO_STRONG_YOGA")
            if no_y:
                paragraphs.append(self._format_placeholders(no_y["prediction_text"], ctx, p_l5))

        # Cap positive Love Yoga score contribution at +22
        pos_delta = min(22, pos_delta)
        neg_delta = 0

        # 3 Negative Love Rules
        if p_l5["house"] in DUSTHANA_HOUSES:
            nr = self._query_love_rule("LOVE_NEG_L5_DUSTHANA")
            if nr:
                neg_delta += int(nr["score_delta"])
                paragraphs.append(self._format_placeholders(nr["prediction_text"], ctx, p_l5))
        if p_l5["dignity"] == "DEBILITATED":
            nr = self._query_love_rule("LOVE_NEG_L5_DEBIL")
            if nr:
                neg_delta += int(nr["score_delta"])
                paragraphs.append(self._format_placeholders(nr["prediction_text"], ctx, p_l5))
        if p_l5["deg"] < 3.0 or p_l5["deg"] > 27.0:
            nr = self._query_love_rule("LOVE_NEG_L5_LOW_DEG")
            if nr:
                neg_delta += int(nr["score_delta"])
                paragraphs.append(self._format_placeholders(nr["prediction_text"], ctx, p_l5))

        # 12 Lagna-wise remedies (based on Lagna sign 0..11)
        lagna_rem = self._query_love_rule(f"LOVE_REMEDY_LAGNA_{ctx['lagna_sign']}")
        if lagna_rem:
            rem_txt = lagna_rem.get("remedy_text") or lagna_rem.get("prediction_text") or ""
            if rem_txt:
                remedies.append(self._format_placeholders(rem_txt, ctx, planets[ctx["lagna_lord"]]))

        return (pos_delta + neg_delta), [x for x in paragraphs if x], [x for x in remedies if x]

    def _build_marriage_sutra_analysis(self, ctx: Dict[str, Any]) -> Tuple[int, List[str], List[str]]:
        paragraphs: List[str] = []
        remedies: List[str] = []
        delta = 0

        planets = ctx["planets"]
        occ = ctx["house_occupants"]
        l1 = ctx["lagna_lord"]
        l7 = ctx["l7_lord"]
        p_l1 = planets[l1]
        p_l7 = planets[l7]
        mars = planets["Mars"]
        ven = planets["Venus"]
        sat = planets["Saturn"]
        rahu = planets["Rahu"]
        jup = planets["Jupiter"]
        sun = planets["Sun"]
        moon = planets["Moon"]

        def _apply_sutra(code: str, p_fmt: Optional[Dict[str, Any]] = None, extra: Optional[Dict[str, Any]] = None) -> bool:
            nonlocal delta
            s = self._query_marriage_sutra(code)
            if not s:
                return False
            delta += int(s["score_delta"])
            paragraphs.append(self._format_placeholders(s["prediction_text"], ctx, p_fmt or p_l7, extra))
            if s.get("remedy_text"):
                remedies.append(self._format_placeholders(s["remedy_text"], ctx, p_fmt or p_l7, extra))
            if s.get("gemstone_text"):
                remedies.append(self._format_placeholders(s["gemstone_text"], ctx, p_fmt or p_l7, extra))
            return True

        _apply_sutra("MAR_INTRO_NOTE")

        # 21 H7 & L7 Profiles
        for occ_code in occ[7]:
            mp = self._query_marriage_profile("PLANET_IN_H7", occ_code)
            if mp:
                paragraphs.append(self._format_placeholders(mp["prediction_text"], ctx, planets[occ_code]))

        l7_prof = self._query_marriage_profile("L7_IN_HOUSE", f"H{p_l7['house']}")
        if l7_prof:
            paragraphs.append(self._format_placeholders(l7_prof["prediction_text"], ctx, p_l7))

        # Tikshna rules in Marriage
        for occ_code in occ[7]:
            occ_p = planets[occ_code]
            if occ_p["is_tikshna"]:
                _apply_sutra("MAR_H7_OCC_TIKSHNA", occ_p)
            disp_p = planets[occ_p["dispositor"]]
            if disp_p["is_tikshna"] or disp_p["house"] in DUSTHANA_HOUSES or disp_p["dignity"] == "DEBILITATED":
                disp_status = (
                    self.ui["status_tikshna"]
                    if disp_p["is_tikshna"]
                    else self.ui["status_dusthana"]
                    if disp_p["house"] in DUSTHANA_HOUSES
                    else self._dignity_label(disp_p["dignity"])
                )
                _apply_sutra(
                    "MAR_H7_DISP_BAD_OR_TIKSHNA",
                    occ_p,
                    {"DISP": disp_p["name"], "DISP_STATUS": disp_status},
                )

        if p_l7["is_tikshna"] and p_l7["nak_lord_is_tikshna"]:
            _apply_sutra("MAR_L7_DOUBLE_TIKSHNA", p_l7)
        else:
            if p_l7["is_tikshna"]:
                _apply_sutra("MAR_L7_IN_TIKSHNA", p_l7)
            if p_l7["nak_lord_is_tikshna"]:
                _apply_sutra("MAR_L7_NAK_LORD_IN_TIKSHNA", p_l7)

        if p_l7["nak_lord"] == "Rahu" and rahu["is_tikshna"]:
            _apply_sutra("MAR_L7_IN_RAHU_NAK_RAHU_TIKSHNA", p_l7)

        # Female Moon Ardra
        if ctx["gender"] == "Female" and moon["nak_idx"] == 6:
            _apply_sutra("MAR_FEMALE_MOON_ARDRA", moon)

        # Mars in Jyeshtha & Scorpio
        if mars["nak_idx"] == 18 and mars["sign"] == 7:
            _apply_sutra("MAR_MARS_JYESHTHA_SCORPIO_HIGH", mars)

        # Venus debilitated in Virgo
        if ven["sign"] == 5 and ven["dignity"] == "DEBILITATED":
            _apply_sutra("MAR_VENUS_DEBIL_VIRGO", ven)

        # Exalted-conjunction Debilitation Cancellation
        for code in ("Sun", "Moon", "Mars", "Mercury", "Jupiter", "Venus", "Saturn"):
            pl = planets[code]
            if pl["dignity"] == "DEBILITATED":
                ex_list = [planets[o] for o in occ[pl["house"]] if o != code and planets[o]["dignity"] == "EXALTED"]
                if ex_list:
                    _apply_sutra("MAR_DEBIL_CANCELLED_BY_EXALT", pl, {"EXALT_PLANET": ex_list[0]["name"]})

        # Specific Marriage House Placements
        if sat["house"] == 4 and mars["house"] == 4:
            _apply_sutra("MAR_SATURN_MARS_H4", sat)
        if sat["house"] == 8:
            _apply_sutra("MAR_SATURN_H8", sat)
        if mars["house"] == 2:
            _apply_sutra("MAR_MARS_H2", mars)
        if mars["house"] == 5:
            _apply_sutra("MAR_MARS_H5_DELAY", mars)
        if rahu["house"] == 5:
            _apply_sutra("MAR_RAHU_H5_DELAY", rahu)
        if mars["house"] == 3 and not any(o in NATURAL_BENEFICS for o in occ[4]):
            _apply_sutra("MAR_MARS_H3_NO_BEN_H4", mars)
        if mars["house"] == 3 and rahu["house"] == 3:
            has_ben_aspect = any(
                asp["target_house"] == 3 and asp["aspecting"] in NATURAL_BENEFICS
                for asp in ctx["aspects"]
            )
            _apply_sutra("MAR_MARS_RAHU_H3_MITIGATED" if has_ben_aspect else "MAR_MARS_RAHU_H3", mars)
        if p_l7["house"] == 12 and p_l1["house"] == 12:
            _apply_sutra("MAR_L7_AND_L1_IN_H12", p_l7)
        if p_l7["house"] == 6:
            _apply_sutra("MAR_L7_IN_H6", p_l7)

        if occ[4]:
            has_ben_4 = any(o in NATURAL_BENEFICS for o in occ[4])
            has_mal_4 = any(o in NATURAL_MALEFICS for o in occ[4])
            if has_ben_4 and not has_mal_4:
                _apply_sutra("MAR_H4_BENEFIC_ONLY", planets[occ[4][0]])
            elif has_ben_4 and has_mal_4:
                _apply_sutra("MAR_H4_MIXED", planets[occ[4][0]])

        if jup["house"] == 7:
            _apply_sutra("MAR_JUPITER_H7", jup)
        if sun["house"] == 7:
            _apply_sutra("MAR_SUN_H7", sun)

        # Custom Manglik Priority (STRICTLY EXCLUDES HOUSE 2 — ONLY {1, 4, 7, 8, 12})
        severe_manglik = False
        if mars["house"] == 7 and mars["dignity"] == "DEBILITATED":
            severe_manglik = True
            if mars["nak_idx"] == 9:  # Ashlesha
                _apply_sutra("MAR_MARS_H7_DEBIL_ASHLESHA", mars)
            else:
                _apply_sutra("MAR_MARS_H7_DEBIL", mars)
        elif mars["house"] in MANGLIK_HOUSES:
            if mars["is_tikshna"]:
                severe_manglik = True
                _apply_sutra("MAR_MANGLIK_LAGNA_TIKSHNA", mars)
            else:
                _apply_sutra("MAR_MANGLIK_LAGNA", mars)
        elif mars["moon_house"] in MANGLIK_HOUSES:
            if mars["is_tikshna"]:
                severe_manglik = True
                _apply_sutra("MAR_MANGLIK_MOON_ONLY_TIKSHNA", mars)
            else:
                _apply_sutra("MAR_MANGLIK_MOON_ONLY", mars)
        elif mars["is_tikshna"]:
            severe_manglik = True
            _apply_sutra("MAR_MARS_TIKSHNA_HIGH_MANGLIK", mars)

        # Kartari on H7 and H1 (Strict flanking houses)
        for h, p_code, s_code in ((7, "MAR_H7_PAAP_KARTARI", "MAR_H7_SHUBH_KARTARI"), (1, "MAR_H1_PAAP_KARTARI", "MAR_H1_SHUBH_KARTARI")):
            prev_h = 12 if h == 1 else h - 1
            next_h = 1 if h == 12 else h + 1
            po, no = occ[prev_h], occ[next_h]
            if po and no:
                p_all_mal = all(x in NATURAL_MALEFICS for x in po)
                n_all_mal = all(x in NATURAL_MALEFICS for x in no)
                p_all_ben = all(x in NATURAL_BENEFICS for x in po)
                n_all_ben = all(x in NATURAL_BENEFICS for x in no)
                if p_all_mal and n_all_mal:
                    _apply_sutra(p_code, p_l7)
                elif p_all_ben and n_all_ben:
                    _apply_sutra(s_code, p_l7)

        # H2 & H8 Two-Malefic conjunctions
        h2_mals = [self.p_name(x) for x in occ[2] if x in NATURAL_MALEFICS]
        if len(h2_mals) >= 2:
            _apply_sutra("MAR_H2_TWO_MALEFICS", p_l7, {"H2_MALS": ", ".join(h2_mals)})
        h8_mals = [self.p_name(x) for x in occ[8] if x in NATURAL_MALEFICS]
        if len(h8_mals) >= 2:
            _apply_sutra("MAR_H8_TWO_MALEFICS", p_l7, {"H8_MALS": ", ".join(h8_mals)})

        # Remedy expansion + Gemstone safety guide + Summary note
        _apply_sutra("MAR_REMEDY_EXPANSION", p_l7)
        gem_hint = (
            self.ui["gem_avoid_coral"]
            if severe_manglik
            else self.ui["gem_safe_benefic"].format(l1=self.p_name(l1), l7=self.p_name(l7))
        )
        _apply_sutra("MAR_GEMSTONE_GUIDE", p_l7, {"GEM_SUGGESTION": gem_hint})
        _apply_sutra("MAR_SUMMARY_NOTE", p_l7)

        return delta, [x for x in paragraphs if x], [x for x in remedies if x]

    def _append_domain_special_conditions(self, ctx: Dict[str, Any], domain_key: str) -> Tuple[int, List[str], List[str]]:
        if domain_key == "health":
            return self._build_medical_health_analysis(ctx)
        if domain_key == "wealth":
            return build_wealth_enrichment(self, ctx)
        if domain_key == "child":
            return build_child_enrichment(self, ctx)
        if domain_key == "love":
            l_delta, l_paras, l_rems = self._build_love_yoga_analysis(ctx)
            return l_delta, build_love_preamble(self, ctx) + l_paras, l_rems
        if domain_key == "marriage":
            m_delta, m_paras, m_rems = self._build_marriage_sutra_analysis(ctx)
            d9_paras = build_marriage_d9_enrichment(self, ctx)
            if m_paras:
                return m_delta, [m_paras[0]] + d9_paras + m_paras[1:], m_rems
            return m_delta, d9_paras, m_rems

        delta = 0
        paragraphs: List[str] = []
        remedies: List[str] = []
        planets = ctx["planets"]
        occ = ctx["house_occupants"]

        if domain_key == "father":
            f_delta, f_paras, f_rems = build_father_enrichment(self, ctx)
            delta += f_delta
            paragraphs.extend(f_paras)
            remedies.extend(f_rems)
            for code in occ[9]:
                if planets[code]["nak_lord_house"] in DUSTHANA_HOUSES:
                    r = self._query_special_nak("HOUSE9_NAK_LORD_BAD", code)
                    if r:
                        delta += int(round(int(r["score_delta"]) * 0.5))
                        paragraphs.append(self._format_placeholders(r["template_text"], ctx, planets[code]))
            jup = planets["Jupiter"]
            if jup["dignity"] == "DEBILITATED" and jup["house"] in (5, 7, 9) and jup["nak_lord_house"] in GOOD_NAK_LORD_HOUSES:
                r = self._query_special_nak("DEBIL_JUP_579_NAK_GOOD", "Jupiter")
                if r:
                    delta += int(round(int(r["score_delta"]) * 0.5))
                    paragraphs.append(self._format_placeholders(r["template_text"], ctx, jup))

        elif domain_key == "career":
            c_delta, c_paras, c_rems = build_career_enrichment(self, ctx)
            delta += c_delta
            paragraphs.extend(c_paras)
            remedies.extend(c_rems)
            jup = planets["Jupiter"]
            if jup["house"] == 12:
                r = self._query_special_nak("JUPITER_HOUSE_12", "Jupiter")
                if r:
                    delta += int(round(int(r["score_delta"]) * 0.5))
                    paragraphs.append(self._format_placeholders(r["template_text"], ctx, jup))

        elif domain_key == "accident":
            a_delta, a_paras, a_rems = build_accident_enrichment(self, ctx)
            delta += a_delta
            paragraphs.extend(a_paras)
            remedies.extend(a_rems)

        elif domain_key == "gochar":
            # Gochar over TransitSigns (Saturn, Jupiter, Rahu, Ketu, Mars, Sun)
            c = self.conn.cursor()
            lagna_hdr = self.ui["gochar_header_lagna"].format(lagna=ctx["lagna_rashi"])
            moon_hdr = self.ui["gochar_header_moon"].format(moon=ctx["moon_rashi"])
            lagna_lines: List[str] = []
            moon_lines: List[str] = []
            for p_code in ("Saturn", "Jupiter", "Rahu", "Ketu", "Mars", "Sun"):
                t_sign = ctx["transit_signs"][p_code]
                t_h_lagna = house_from_signs(t_sign, ctx["lagna_sign"])
                t_h_moon = house_from_signs(t_sign, ctx["moon_sign"])
                t_rashi = self.r_name(t_sign)
                row_l = c.execute(
                    "SELECT score_delta, effect_text FROM gochar_rules "
                    "WHERE language=? AND planet_code=? AND ref_basis='LAGNA' AND house_num=? LIMIT 1",
                    (self.lang, p_code, t_h_lagna),
                ).fetchone()
                if row_l:
                    delta += int(round(int(row_l["score_delta"]) * 0.5))
                    lagna_lines.append(
                        f"{self.p_name(p_code)} ({t_rashi}, {self.h_ord(t_h_lagna)}): "
                        + sanitize_script(row_l["effect_text"], self.lang)
                    )
                row_m = c.execute(
                    "SELECT score_delta, effect_text FROM gochar_rules "
                    "WHERE language=? AND planet_code=? AND ref_basis='MOON' AND house_num=? LIMIT 1",
                    (self.lang, p_code, t_h_moon),
                ).fetchone()
                if row_m:
                    delta += int(round(int(row_m["score_delta"]) * 0.5))
                    moon_lines.append(
                        f"{self.p_name(p_code)} ({t_rashi}, {self.h_ord(t_h_moon)}): "
                        + sanitize_script(row_m["effect_text"], self.lang)
                    )
            if lagna_lines:
                paragraphs.append(lagna_hdr)
                paragraphs.extend(lagna_lines)
            if moon_lines:
                paragraphs.append(moon_hdr)
                paragraphs.extend(moon_lines)

        elif domain_key == "dasha":
            c = self.conn.cursor()
            ml = ctx["maha_lord"]
            al = ctx["antar_lord"]
            paragraphs.append(
                self.ui["dasha_active"].format(maha=self.p_name(ml), antar=self.p_name(al))
            )
            row_d = c.execute(
                "SELECT score_delta, template_text FROM dasha_rules "
                "WHERE language=? AND maha_lord=? AND antar_lord=? LIMIT 1",
                (self.lang, ml, al),
            ).fetchone()
            if row_d:
                delta += int(row_d["score_delta"])
                paragraphs.append(self._format_placeholders(row_d["template_text"], ctx, planets[ml]))
            else:
                paragraphs.append(self.ui["dasha_default_positive"])

            for label_p in (planets[ml], planets[al]):
                paragraphs.append(
                    self.ui["dasha_position"].format(
                        planet=label_p["name"],
                        house=self.h_ord(label_p["house"]),
                        rashi=label_p["rashi"],
                        nakshatra=label_p["nak_name"],
                    )
                )
                if label_p["is_tikshna"] and "TIKSHNA_WARN" in self.stitch:
                    w = self.stitch["TIKSHNA_WARN"] + " " + label_p["name"] + " (" + label_p["nak_name"] + ")"
                    paragraphs.append(sanitize_script(w, self.lang))
                    delta -= 4

        return delta, paragraphs, remedies

    def _build_single_domain(self, ctx: Dict[str, Any], domain_key: str, target_planets: List[str], detected_yogas: List[Dict[str, Any]]) -> Dict[str, Any]:
        score = 55
        paragraphs: List[str] = []
        remedies: List[str] = []
        seen_paras = set()
        seen_rems = set()

        def _add_p(txt: str) -> None:
            s = sanitize_script(clean_unfinished_placeholders(txt), self.lang)
            if s and s not in seen_paras:
                seen_paras.add(s)
                paragraphs.append(s)

        def _add_r(txt: str) -> None:
            s = sanitize_script(clean_unfinished_placeholders(txt), self.lang)
            if s and s not in seen_rems:
                seen_rems.add(s)
                remedies.append(s)

        skip_tikshna = domain_key == "love"
        skip_custom_nak = domain_key == "marriage"
        planets = ctx["planets"]

        # Domain-specific deep analysis FIRST (Health / Wealth / Child / Father / Love / Marriage / Career / Accident / Gochar / Dasha)
        sp_delta, sp_paras, sp_rems = self._append_domain_special_conditions(ctx, domain_key)
        for sp in sp_paras:
            _add_p(sp)
        for sr in sp_rems:
            _add_r(sr)

        domain_specific_paras: List[str] = []
        key_driver_paras: List[str] = []

        p_sum = 0
        p_count = 0

        for idx, p_code in enumerate(target_planets):
            p = planets[p_code]
            p_delta = 0

            # 1. Base house prediction (only display text if explicitly written for this domain; general rows score only!)
            base = self._query_base_prediction(p_code, p["house"], domain_key)
            if base:
                p_delta += int(round((int(base["base_score"]) - 50) * 0.5))
                if base.get("is_domain_specific"):
                    body = self._format_placeholders(base["prediction_text"], ctx, p)
                    domain_specific_paras.append(body)
                    if base.get("remedy_hint"):
                        _add_r(self._format_placeholders(base["remedy_hint"], ctx, p))

            # 2. Dignity (with EXALTED_VAKRI / DEBILITATED_VAKRI priority)
            dig_key = p["dignity"]
            if p["is_retrograde"] and dig_key == "EXALTED":
                dig_key = "EXALTED_VAKRI"
            elif p["is_retrograde"] and dig_key == "DEBILITATED":
                dig_key = "DEBILITATED_VAKRI"

            m_dig = self._query_modifier(dig_key, p_code)
            if m_dig:
                p_delta += int(round(int(m_dig["score_delta"]) * 0.75))
                if idx < 2 and dig_key in ("EXALTED", "EXALTED_VAKRI", "DEBILITATED", "DEBILITATED_VAKRI", "MOOLATRIKONA", "OWN_SIGN"):
                    key_driver_paras.append(self._format_placeholders(m_dig["effect_text"], ctx, p))

            # 3. Combust / Vakri
            if p["is_combust"]:
                m_c = self._query_modifier("COMBUST", p_code)
                if m_c:
                    p_delta += int(round(int(m_c["score_delta"]) * 0.75))
                    if idx < 2:
                        key_driver_paras.append(self._format_placeholders(m_c["effect_text"], ctx, p))
            if p["is_retrograde"] and p_code not in ("Rahu", "Ketu") and dig_key not in ("EXALTED_VAKRI", "DEBILITATED_VAKRI"):
                m_v = self._query_modifier("VAKRI", p_code)
                if m_v:
                    p_delta += int(round(int(m_v["score_delta"]) * 0.5))

            # 4. Functional nature
            fn = p["func_nature"]
            if fn in ("YOGAKARAKA", "BENEFIC", "MALEFIC"):
                m_f = self._query_modifier(f"FUNC_{fn}", p_code)
                if m_f:
                    p_delta += int(round(int(m_f["score_delta"]) * 0.5))

            # 5. Digbala
            if p["has_digbala"]:
                p_delta += 5
                m_db = self._query_modifier("DIGBALA", p_code)
                if m_db and idx < 2 and domain_key not in ("love", "health", "gochar", "dasha"):
                    key_driver_paras.append(self._format_placeholders(m_db["effect_text"], ctx, p))

            # 6. Special Nakshatra & Conditional rules
            n_delta, n_texts = self._evaluate_special_nak_rules(
                ctx,
                p,
                skip_tikshna=skip_tikshna,
                include_custom_rules=not skip_custom_nak,
            )
            p_delta += n_delta
            if idx < 2 and domain_key not in ("health", "gochar", "dasha"):
                key_driver_paras.extend(n_texts[:1])

            # 7. Incoming planetary aspects on this planet (score weighted; surface only primary significator aspects cleanly)
            for asp in ctx["aspects"]:
                if asp["aspecting"] != p_code and p_code in asp["target_planets"]:
                    ar = self._query_aspect_rule(asp["aspecting"], p_code)
                    if ar:
                        p_delta += int(round(int(ar["score_delta"]) * 0.6))
                        if idx == 0 and domain_key not in ("health", "gochar", "dasha") and abs(int(ar["score_delta"])) >= 5:
                            joiner = self.stitch.get("ASPECT_JOIN", "")
                            key_driver_paras.append(f"{joiner}{self._format_placeholders(ar['effect_text'], ctx, p)}".strip())

            p_sum += p_delta
            p_count += 1

        if p_count > 0:
            score += int(round(p_sum / p_count))

        score += sp_delta

        # Append domain-specific DB house predictions cleanly BEFORE high-signal planetary drivers
        for dp in domain_specific_paras:
            _add_p(dp)
        if domain_key not in ("health", "gochar", "dasha"):
            for kd in key_driver_paras[:3]:
                _add_p(kd)

        # Applicable Yogas & Doshas
        for y in detected_yogas:
            if domain_key in y["affected_domains"]:
                if domain_key == "marriage" and y["yoga_code"] in ("MANGLIK_HIGH", "MANGLIK_LOW"):
                    continue
                score += int(round(y["score_delta"] * 0.55))
                pref = self.stitch.get("YOGA_JOIN" if y["category"] == "YOGA" else "DOSHA_JOIN", "")
                _add_p(f"{pref}{y['yoga_name']}: {y['description_text']}".strip())

        final_score = clamp_score(score)
        tmpl = self._query_domain_score_template(domain_key, final_score)
        title = domain_key.title()
        tier_label = ""
        remedy_text = ""

        if tmpl:
            title = sanitize_script(tmpl["domain_title"], self.lang)
            tier_label = sanitize_script(tmpl["tier_label"], self.lang)
            vj = self.stitch.get("VERDICT_JOIN", "")
            combined_verdict = self._format_placeholders(
                f"{vj}{tmpl['verdict_text']}",
                ctx,
                extra={"SCORE": str(final_score), "TIER": tier_label},
            )
            _add_p(combined_verdict)
            tmpl_rem = self._format_placeholders(tmpl["remedy_text"], ctx)
            if tmpl_rem:
                _add_r(tmpl_rem)

        if remedies:
            pref = self.stitch.get("REMEDY_PREFIX", "")
            remedy_text = (pref + " " if pref else "") + " ".join(remedies[:6])
        else:
            remedy_text = self.stitch.get("NO_REMEDY_FALLBACK", "")

        return {
            "key": domain_key,
            "title": sanitize_script(title, self.lang),
            "score": final_score,
            "tierLabel": sanitize_script(tier_label, self.lang),
            "barColor": get_bar_color(final_score),
            "paragraphs": paragraphs,
            "remedyText": sanitize_script(clean_unfinished_placeholders(remedy_text), self.lang),
        }

    def _build_full_description(self, ctx: Dict[str, Any]) -> Dict[str, Any]:
        occ = ctx["house_occupants"]
        planets = ctx["planets"]

        banner = self.kartari_rules.get("DESC_BANNER", {})
        g_mal = self.kartari_rules.get("GENERAL_TWO_MALEFICS", {})
        g_ben = self.kartari_rules.get("GENERAL_TWO_BENEFICS", {})

        # A. Multi-Planet Conjunctions
        conjunctions: List[Dict[str, str]] = []
        for h in range(1, 13):
            pl_list = occ[h]
            if len(pl_list) < 2:
                continue
            for i in range(len(pl_list)):
                for j in range(i + 1, len(pl_list)):
                    p1, p2 = pl_list[i], pl_list[j]
                    pair = self._query_conjunction_pair(p1, p2)
                    if pair:
                        conjunctions.append({
                            "house": self.h_name_full(h),
                            "planets": f"{self.p_name(p1)} + {self.p_name(p2)}",
                            "polarity": pair["polarity"],
                            "title": sanitize_script(pair["yoga_title"], self.lang),
                            "description": self._format_placeholders(pair["pair_description"], ctx, planets[p1]),
                            "houseImpact": self._format_placeholders(pair["house_impact_note"], ctx, planets[p1]),
                            "remedy": self._format_placeholders(pair["remedy_text"], ctx, planets[p1]),
                        })

        # B. Strict Kartari Yoga & 7th Reflection
        strict_kartari: List[Dict[str, str]] = []
        for h in range(1, 13):
            prev_h = 12 if h == 1 else h - 1
            next_h = 1 if h == 12 else h + 1
            po, no = occ[prev_h], occ[next_h]
            if not po or not no:
                continue
            p_mal = any(x in NATURAL_MALEFICS for x in po)
            p_ben = any(x in NATURAL_BENEFICS for x in po)
            n_mal = any(x in NATURAL_MALEFICS for x in no)
            n_ben = any(x in NATURAL_BENEFICS for x in no)
            opp_h = ((h + 5) % 12) + 1
            extra = {
                "HOUSE_NAME": self.h_name_full(h),
                "PREV_H": self.h_name_full(prev_h),
                "NEXT_H": self.h_name_full(next_h),
                "OPP_H": self.h_ord(opp_h),
                "OPP_NAME": self.h_name_full(opp_h),
            }
            if p_mal and not p_ben and n_mal and not n_ben:
                r = self.kartari_rules.get("PAAP_KARTARI", {})
                refl = self.kartari_rules.get("SEVENTH_PAAP", {})
                strict_kartari.append({
                    "house": self.h_name_full(h),
                    "type": "PAAP",
                    "heading": self._format_placeholders(r.get("heading", ""), ctx, extra=extra),
                    "text": self._format_placeholders(r.get("template_text", ""), ctx, extra=extra),
                    "reflection": self._format_placeholders(refl.get("template_text", ""), ctx, extra=extra),
                })
            elif p_ben and not p_mal and n_ben and not n_mal:
                r = self.kartari_rules.get("SHUBH_KARTARI", {})
                refl = self.kartari_rules.get("SEVENTH_SHUBH", {})
                strict_kartari.append({
                    "house": self.h_name_full(h),
                    "type": "SHUBH",
                    "heading": self._format_placeholders(r.get("heading", ""), ctx, extra=extra),
                    "text": self._format_placeholders(r.get("template_text", ""), ctx, extra=extra),
                    "reflection": self._format_placeholders(refl.get("template_text", ""), ctx, extra=extra),
                })
            else:
                r = self.kartari_rules.get("MIXED_KARTARI", {})
                strict_kartari.append({
                    "house": self.h_name_full(h),
                    "type": "MIXED",
                    "heading": self._format_placeholders(r.get("heading", ""), ctx, extra=extra),
                    "text": self._format_placeholders(r.get("template_text", ""), ctx, extra=extra),
                    "reflection": "",
                })

        # C. Occupation + Aspect Surrounding Strength & 7th Reflection
        surrounding: List[Dict[str, str]] = []
        asp_by_house: Dict[int, List[str]] = {h: [] for h in range(1, 13)}
        for asp in ctx["aspects"]:
            asp_by_house[asp["target_house"]].append(asp["aspecting"])

        for h in range(1, 13):
            prev_h = 12 if h == 1 else h - 1
            next_h = 1 if h == 12 else h + 1
            prev_inf = set(occ[prev_h]) | set(asp_by_house[prev_h])
            next_inf = set(occ[next_h]) | set(asp_by_house[next_h])
            opp_h = ((h + 5) % 12) + 1
            extra = {
                "HOUSE_NAME": self.h_name_full(h),
                "PREV_H": self.h_name_full(prev_h),
                "NEXT_H": self.h_name_full(next_h),
                "OPP_H": self.h_ord(opp_h),
                "OPP_NAME": self.h_name_full(opp_h),
            }
            p_has_ben = any(x in NATURAL_BENEFICS for x in prev_inf)
            n_has_ben = any(x in NATURAL_BENEFICS for x in next_inf)
            p_has_mal = any(x in NATURAL_MALEFICS for x in prev_inf)
            n_has_mal = any(x in NATURAL_MALEFICS for x in next_inf)

            if p_has_ben and n_has_ben and not (p_has_mal and n_has_mal):
                r = self.kartari_rules.get("SURROUND_SHUBH", {})
                refl = self.kartari_rules.get("SEVENTH_SHUBH", {})
                surrounding.append({
                    "house": self.h_name_full(h),
                    "type": "SHUBH",
                    "heading": self._format_placeholders(r.get("heading", ""), ctx, extra=extra),
                    "text": self._format_placeholders(r.get("template_text", ""), ctx, extra=extra),
                    "reflection": self._format_placeholders(refl.get("template_text", ""), ctx, extra=extra),
                })
            elif p_has_mal and n_has_mal and not (p_has_ben and n_has_ben):
                r = self.kartari_rules.get("SURROUND_PAAP", {})
                refl = self.kartari_rules.get("SEVENTH_PAAP", {})
                surrounding.append({
                    "house": self.h_name_full(h),
                    "type": "PAAP",
                    "heading": self._format_placeholders(r.get("heading", ""), ctx, extra=extra),
                    "text": self._format_placeholders(r.get("template_text", ""), ctx, extra=extra),
                    "reflection": self._format_placeholders(refl.get("template_text", ""), ctx, extra=extra),
                })

        # D. 12-House Summary Table
        houses_summary: List[Dict[str, str]] = []
        for h in range(1, 13):
            hd = self.house_descs.get(h, {})
            lord_code = ctx["house_lords"][h]
            lord_p = planets[lord_code]
            occ_names = ", ".join(self.p_name(c) for c in occ[h]) or self.ui["none"]
            asp_names = ", ".join(self.p_name(c) for c in sorted(set(asp_by_house[h]))) or self.ui["none"]

            ben_pts = sum(1 for c in occ[h] if c in NATURAL_BENEFICS) + sum(1 for c in asp_by_house[h] if c in NATURAL_BENEFICS)
            mal_pts = sum(1 for c in occ[h] if c in NATURAL_MALEFICS) + sum(1 for c in asp_by_house[h] if c in NATURAL_MALEFICS)
            if lord_p["dignity"] in ("EXALTED", "OWN_SIGN", "MOOLATRIKONA") and ben_pts >= mal_pts:
                status = self.ui["summary_strong"]
                effect_note = hd.get("good_effect_text", "")
            elif mal_pts > ben_pts + 1 or lord_p["house"] in DUSTHANA_HOUSES or lord_p["dignity"] == "DEBILITATED":
                status = self.ui["summary_challenged"]
                effect_note = hd.get("bad_effect_text", "")
            else:
                status = self.ui["summary_balanced"]
                effect_note = hd.get("good_effect_text", "")

            houses_summary.append({
                "houseNum": str(h),
                "houseName": hd.get("house_name", self.h_name_full(h)),
                "lordName": f"{lord_p['name']} ({self.h_ord(lord_p['house'])}, {self._dignity_label(lord_p['dignity'])})",
                "occupants": occ_names,
                "aspects": asp_names,
                "significations": hd.get("significations", ""),
                "status": status,
                "effectNote": effect_note,
            })

        return {
            "bannerTitle": sanitize_script(banner.get("heading", ""), self.lang),
            "bannerSub": sanitize_script(banner.get("template_text", ""), self.lang),
            "generalTwoMaleficsHeading": sanitize_script(g_mal.get("heading", ""), self.lang),
            "generalTwoMalefics": sanitize_script(g_mal.get("template_text", ""), self.lang),
            "generalTwoBeneficsHeading": sanitize_script(g_ben.get("heading", ""), self.lang),
            "generalTwoBenefics": sanitize_script(g_ben.get("template_text", ""), self.lang),
            "conjunctions": conjunctions,
            "strictKartari": strict_kartari,
            "surrounding": surrounding,
            "housesSummary": houses_summary,
            "tableHeaders": {
                "title": self.ui["table_title"],
                "colHouse": self.ui["col_house"],
                "colLord": self.ui["col_lord"],
                "colPlanets": self.ui["col_planets"],
                "colNature": self.ui["col_nature"],
                "occupantsLabel": self.ui["occupants"],
                "aspectsLabel": self.ui["aspects_label"],
            },
        }

    def generate_report(self, ctx: Dict[str, Any]) -> Dict[str, Any]:
        detected_yogas = self._detect_yogas_and_doshas(ctx)

        domains: List[Dict[str, Any]] = []
        for d_key, p_targets in DOMAIN_TARGETS:
            targets = [ctx["maha_lord"], ctx["antar_lord"]] if d_key == "dasha" else list(p_targets)
            domains.append(self._build_single_domain(ctx, d_key, targets, detected_yogas))

        description = self._build_full_description(ctx)

        planets_summary = []
        for code in PLANET_ORDER:
            p = ctx["planets"][code]
            planets_summary.append({
                "code": code,
                "name": p["name"],
                "rashi": p["rashi"],
                "dms": p["dms"],
                "house": self.h_ord(p["house"]),
                "houseNum": p["house"],
                "moonHouse": self.h_ord(p["moon_house"]),
                "nakshatra": f"{p['nak_name']} ({p['nak_pada']})",
                "nakLord": p["nak_lord_name"],
                "dignity": self._dignity_label(p["dignity"]),
                "retrograde": p["is_retrograde"],
                "combust": p["is_combust"],
                "tikshna": p["is_tikshna"],
            })

        dasha_options = []
        for md in ctx["dasha_timeline"]:
            md_code = md.get("md_lord_en") or md.get("md_lord") or ""
            subs = []
            for ad in md.get("sub_dasas", []):
                ad_code = ad.get("ad_lord_en") or ad.get("ad_lord") or ""
                subs.append({
                    "code": ad_code,
                    "name": self.p_name(ad_code),
                    "start": ad.get("start", ""),
                    "end": ad.get("end", ""),
                })
            dasha_options.append({
                "code": md_code,
                "name": self.p_name(md_code),
                "start": md.get("start", ""),
                "end": md.get("end", ""),
                "subDasas": subs,
            })

        gender_disp = self.ui["female"] if ctx["gender"] == "Female" else self.ui["male"]

        return {
            "reportTitle": self.ui["report_title"],
            "language": self.lang,
            "profile": {
                "name": ctx["name"],
                "gender": ctx["gender"],
                "genderDisplay": gender_disp,
                "dob": ctx["dob"],
                "tob": ctx["tob"],
                "place": ctx["place"],
                "lat": ctx["lat"],
                "lon": ctx["lon"],
                "timezone": ctx["timezone"],
                "lagnaRashi": ctx["lagna_rashi"],
                "lagnaSign": ctx["lagna_sign"],
                "lagnaDms": ctx["lagna_dms"],
                "moonRashi": ctx["moon_rashi"],
                "moonSign": ctx["moon_sign"],
                "moonNakshatra": ctx["planets"]["Moon"]["nak_name"],
                "mahaLordCode": ctx["maha_lord"],
                "mahaLordName": self.p_name(ctx["maha_lord"]),
                "antarLordCode": ctx["antar_lord"],
                "antarLordName": self.p_name(ctx["antar_lord"]),
                "autoMahaLordCode": ctx["auto_maha_lord"],
                "autoAntarLordCode": ctx["auto_antar_lord"],
            },
            "planets": planets_summary,
            "dashaTimeline": dasha_options,
            "domains": domains,
            "description": description,
        }


def generate_expert_report(
    name: str,
    gender: str,
    dob: str,
    tob: str,
    place: str,
    lat: float,
    lon: float,
    timezone: float,
    language: str = "as",
    maha_lord: Optional[str] = None,
    antar_lord: Optional[str] = None,
    dasa_hierarchy: Optional[List[Dict[str, Any]]] = None,
    astro_credit: str = "",
) -> Dict[str, Any]:
    """Generate complete structured multilingual Vedic Expert Report JSON."""
    lang = normalize_lang(language)
    conn = _open_readonly_db()
    try:
        engine = ExpertDatabaseEngine(conn, lang)
        ctx = engine.build_chart_context(
            name=name,
            gender=gender,
            dob=dob,
            tob=tob,
            place=place,
            lat=lat,
            lon=lon,
            timezone=timezone,
            dasa_hierarchy=dasa_hierarchy,
            maha_lord_override=maha_lord,
            antar_lord_override=antar_lord,
        )
        result = engine.generate_report(ctx)
        result["astroCredit"] = sanitize_script(astro_credit, lang) if astro_credit else ""
        return result
    finally:
        conn.close()
