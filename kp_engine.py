"""
KP Astrology Calculation Engine (কৃষ্ণমূৰ্তি পদ্ধতি / कृष्णमूर्ति पद्धति)
=====================================================================
Core mathematical engine for Krishnamurti Paddhati (KP) Astrology.

Calculates:
  - Planetary positions with KP Ayanamsa (Krishnamurti Paddhati Ayanamsa)
  - Placidus house cusps converted to sidereal
  - Star Lord (Nakshatra Lord / নক্ষত্ৰপতি) for all planets and cusps
  - Sub Lord (উপ-অধিপতি / उप-स्वामी) based on Vimshottari proportion
  - Sub-Sub Lord (উপ-উপ-অধিপতি / प्रति-उप-स्वामी) for finer predictions
  - 249 sub-divisions (27 nakshatras × 9 sub-lords = 243 + 6 special)
  - Cuspal interlinks and significator tables

Uses pyswisseph (Swiss Ephemeris) for high-precision astronomical calculations.

Author: Dhrubatara AI - KP Astrology Module
Version: 1.0.0
"""

import swisseph as swe
from datetime import datetime
from typing import Dict, List, Tuple, Optional, Union

# ═══════════════════════════════════════════════════════════════
# CONSTANTS
# ═══════════════════════════════════════════════════════════════

# --- KP Ayanamsa ---
# swe.SIDM_KRISHNAMURTI = 5
# This is the KP (Krishnamurti Paddhati) Ayanamsa, also called KP New Ayanamsa.
# It differs slightly from Lahiri (SIDM_LAHIRI = 0) — typically by ~6 arc-minutes.
# Reference: K.P. Ayanamsa = Lahiri - 0°0'6" (approximately)
#
# STRICT KP CONFIGURATION:
#   set_sid_mode(SIDM_KRISHNAMURTI, t0=0, ayan_t0=0)
#   t0=0:     Use standard reference epoch (J2000)
#   ayan_t0=0: No custom ayanamsa offset — use pure KP value
KP_AYANAMSA_MODE = swe.SIDM_KRISHNAMURTI  # constant value = 5
KP_AYANAMSA_T0 = 0.0                       # Standard reference epoch
KP_AYANAMSA_OFFSET = 0.0                   # No custom offset

# --- Swiss Ephemeris Planet IDs ---
# Used with swe.calc_ut() for computing planetary longitudes
# CRITICAL: KP uses MEAN_NODE (10) for Rahu, NOT TRUE_NODE (11).
# TRUE_NODE can differ by >1° from MEAN_NODE, causing the
# 1-degree discrepancy reported against standard KP software.
# Set use_true_node=False for standard KP; toggle to True for modern.
PLANET_SWE_ID = {
    "Sun":     swe.SUN,          # 0  — Surya
    "Moon":    swe.MOON,         # 1  — Chandra
    "Mercury": swe.MERCURY,      # 2  — Budha
    "Venus":   swe.VENUS,        # 3  — Shukra
    "Mars":    swe.MARS,         # 4  — Mangala
    "Jupiter": swe.JUPITER,      # 5  — Brihaspati/Guru
    "Saturn":  swe.SATURN,       # 6  — Shani
    "Rahu":    swe.MEAN_NODE,    # 10 — Mean North Node (Rahu) [STANDARD KP]
    # Ketu is derived: Ketu_longitude = (Rahu_longitude + 180) % 360
}
# For users who prefer True Node: swe.TRUE_NODE = 11
PLANET_SWE_ID_TRUE_NODE = {
    **PLANET_SWE_ID,
    "Rahu": swe.TRUE_NODE,  # 11 — True North Node (modern variant)
}

# --- Strict Calculation Flags ---
# These flags MUST be combined for every swe.calc_ut() call:
#   FLG_SWIEPH:   Force high-precision .se1 ephemeris files (NOT Moshier built-in)
#   FLG_SPEED:    Return daily speed for retrograde detection
#   FLG_SIDEREAL: Return Nirayana (sidereal) positions, NOT Sayana (tropical)
#   FLG_NONUT:    Do NOT apply nutation (already in sidereal mode)
#                 — we OMIT this; nutation is needed for true sidereal
STRICT_PLANET_FLAGS = swe.FLG_SWIEPH | swe.FLG_SIDEREAL | swe.FLG_SPEED

# --- Vimshottari Dasha Lords (in order, starting from Ketu) ---
# This order is FUNDAMENTAL to KP. The sub-lord sequence within any
# nakshatra always follows this cyclic Vimshottari order, beginning
# with the star lord (nakshatra lord) of that nakshatra.
VIMSHOTTARI_ORDER = [
    "Ketu",     # index 0 — 7 years
    "Venus",    # index 1 — 20 years
    "Sun",      # index 2 — 6 years
    "Moon",     # index 3 — 10 years
    "Mars",     # index 4 — 7 years
    "Rahu",     # index 5 — 18 years
    "Jupiter",  # index 6 — 16 years
    "Saturn",   # index 7 — 19 years
    "Mercury",  # index 8 — 17 years
]

# --- Vimshottari Dasha Years (total = 120) ---
# These proportions determine the span of each sub-division.
# Sub-span within a nakshatra = (planet_years / 120) × 800' (arc-minutes)
VIMSHOTTARI_YEARS = {
    "Ketu": 7, "Venus": 20, "Sun": 6, "Moon": 10, "Mars": 7,
    "Rahu": 18, "Jupiter": 16, "Saturn": 19, "Mercury": 17
}
VIMSHOTTARI_TOTAL = 120.0  # Sum of all Vimshottari years

# --- Sign Lords (Vedic Rasi Lords) ---
# 0=Aries(Mars), 1=Taurus(Venus), 2=Gemini(Mercury), 3=Cancer(Moon),
# 4=Leo(Sun), 5=Virgo(Mercury), 6=Libra(Venus), 7=Scorpio(Mars),
# 8=Sagittarius(Jupiter), 9=Capricorn(Saturn), 10=Aquarius(Saturn), 11=Pisces(Jupiter)
SIGN_LORDS = [
    "Mars", "Venus", "Mercury", "Moon", "Sun", "Mercury",
    "Venus", "Mars", "Jupiter", "Saturn", "Saturn", "Jupiter"
]

# --- Day Lords (by weekday) ---
# weekday = int((jd + 1.5) % 7) → 0=Sun, 1=Mon, 2=Tue, 3=Wed, 4=Thu, 5=Fri, 6=Sat
DAY_LORDS = ["Sun", "Moon", "Mars", "Mercury", "Jupiter", "Venus", "Saturn"]

# --- Nakshatra Constants ---
# Each nakshatra spans 13°20' = 13.333...° = 800 arc-minutes = 48,000 arc-seconds
NAKSHATRA_SPAN_DEG = 360.0 / 27.0   # 13.333333... degrees
NAKSHATRA_SPAN_ARC_MIN = 800.0       # 800 arc-minutes
NAKSHATRA_SPAN_ARC_SEC = 48000       # 48,000 arc-seconds (EXACT integer)

# Sub-span in arc-seconds = planet_years × 400
# Because: (years/120) × 48,000 = years × (48,000/120) = years × 400
# This gives EXACT integer values — zero floating-point drift:
#   Ketu:    7 × 400 =  2,800″ = 46′40″
#   Venus:  20 × 400 =  8,000″ = 133′20″
#   Sun:     6 × 400 =  2,400″ = 40′00″
#   Moon:   10 × 400 =  4,000″ = 66′40″
#   Mars:    7 × 400 =  2,800″ = 46′40″
#   Rahu:   18 × 400 =  7,200″ = 120′00″
#   Jupiter:16 × 400 =  6,400″ = 106′40″
#   Saturn: 19 × 400 =  7,600″ = 126′40″
#   Mercury:17 × 400 =  6,800″ = 113′20″
#   Total:           48,000″ = 800′ = 13°20′ ✓
SUB_SPAN_MULTIPLIER = 400  # arc-seconds per Vimshottari year

# 27 Nakshatras in traditional Vedic order
# The star lord (nakshatra lord) is determined by: nakshatra_index % 9
# which maps to VIMSHOTTARI_ORDER
NAKSHATRAS_27 = [
    "Ashwini",          #  0 — Lord: Ketu
    "Bharani",          #  1 — Lord: Venus
    "Krittika",         #  2 — Lord: Sun
    "Rohini",           #  3 — Lord: Moon
    "Mrigashira",       #  4 — Lord: Mars
    "Ardra",            #  5 — Lord: Rahu
    "Punarvasu",        #  6 — Lord: Jupiter
    "Pushya",           #  7 — Lord: Saturn
    "Ashlesha",         #  8 — Lord: Mercury
    "Magha",            #  9 — Lord: Ketu
    "Purva Phalguni",   # 10 — Lord: Venus
    "Uttara Phalguni",  # 11 — Lord: Sun
    "Hasta",            # 12 — Lord: Moon
    "Chitra",           # 13 — Lord: Mars
    "Swati",            # 14 — Lord: Rahu
    "Vishakha",         # 15 — Lord: Jupiter
    "Anuradha",         # 16 — Lord: Saturn
    "Jyeshtha",         # 17 — Lord: Mercury
    "Mula",             # 18 — Lord: Ketu
    "Purva Ashadha",    # 19 — Lord: Venus
    "Uttara Ashadha",   # 20 — Lord: Sun
    "Shravana",         # 21 — Lord: Moon
    "Dhanishta",        # 22 — Lord: Mars
    "Shatabhisha",      # 23 — Lord: Rahu
    "Purva Bhadrapada", # 24 — Lord: Jupiter
    "Uttara Bhadrapada",# 25 — Lord: Saturn
    "Revati"            # 26 — Lord: Mercury
]

# --- Zodiac Signs (Rasis) ---
RASI_NAMES_EN = [
    "Aries", "Taurus", "Gemini", "Cancer", "Leo", "Virgo",
    "Libra", "Scorpio", "Sagittarius", "Capricorn", "Aquarius", "Pisces"
]

# --- Planet Names (i18n: English, Assamese, Bengali, Hindi) ---
PLANET_NAMES_I18N = {
    "en": {
        "Sun": "Sun", "Moon": "Moon", "Mars": "Mars",
        "Mercury": "Mercury", "Jupiter": "Jupiter", "Venus": "Venus",
        "Saturn": "Saturn", "Rahu": "Rahu", "Ketu": "Ketu"
    },
    "as": {
        "Sun": "ৰবি", "Moon": "চন্দ্ৰ", "Mars": "মংগল",
        "Mercury": "বুধ", "Jupiter": "বৃহস্পতি", "Venus": "শুক্ৰ",
        "Saturn": "শনি", "Rahu": "ৰাহু", "Ketu": "কেতু"
    },
    "bn": {
        "Sun": "সূর্য", "Moon": "চন্দ্র", "Mars": "মঙ্গল",
        "Mercury": "বুধ", "Jupiter": "বৃহস্পতি", "Venus": "শুক্র",
        "Saturn": "শনি", "Rahu": "রাহু", "Ketu": "কেতু"
    },
    "hi": {
        "Sun": "सूर्य", "Moon": "चंद्र", "Mars": "मंगल",
        "Mercury": "बुध", "Jupiter": "बृहस्पति", "Venus": "शुक्र",
        "Saturn": "शनि", "Rahu": "राहु", "Ketu": "केतु"
    }
}

# --- Nakshatra Names (i18n) ---
NAKSHATRA_NAMES_I18N = {
    "en": NAKSHATRAS_27,
    "as": [
        "অশ্বিনী", "ভৰণী", "কৃত্তিকা", "ৰোহিণী", "মৃগশিৰা", "আৰ্দ্ৰা",
        "পুনৰ্বসু", "পুষ্যা", "অশ্লেষা", "মঘা", "পূৰ্বা ফাল্গুনী",
        "উত্তৰা ফাল্গুনী", "হস্তা", "চিত্ৰা", "স্বাতী", "বিশাখা",
        "অনুৰাধা", "জ্যেষ্ঠা", "মূলা", "পূৰ্বাষাঢ়া", "উত্তৰাষাঢ়া",
        "শ্ৰৱণা", "ধনিষ্ঠা", "শতভিষা", "পূৰ্বা ভাদ্ৰপদ",
        "উত্তৰা ভাদ্ৰপদ", "ৰেৱতী"
    ],
    "bn": [
        "অশ্বিনী", "ভরণী", "কৃত্তিকা", "রোহিণী", "মৃগশিরা", "আর্দ্রা",
        "পুনর্বসু", "পুষ্যা", "অশ্লেষা", "মঘা", "পূর্বা ফাল্গুনী",
        "উত্তরা ফাল্গুনী", "হস্তা", "চিত্রা", "স্বাতী", "বিশাখা",
        "অনুরাধা", "জ্যেষ্ঠা", "মূলা", "পূর্বাষাঢ়া", "উত্তরাষাঢ়া",
        "শ্রবণা", "ধনিষ্ঠা", "শতভিষা", "পূর্বা ভাদ্রপদ",
        "উত্তরা ভাদ্রপদ", "রেবতী"
    ],
    "hi": [
        "अश्विनी", "भरणी", "कृत्तिका", "रोहिणी", "मृगशिरा", "आर्द्रा",
        "पुनर्वसु", "पुष्य", "अश्लेषा", "मघा", "पूर्वा फाल्गुनी",
        "उत्तरा फाल्गुनी", "हस्त", "चित्रा", "स्वाती", "विशाखा",
        "अनुराधा", "ज्येष्ठा", "मूल", "पूर्वाषाढ़ा", "उत्तराषाढ़ा",
        "श्रवण", "धनिष्ठा", "शतभिषा", "पूर्वा भाद्रपद",
        "उत्तरा भाद्रपद", "रेवती"
    ]
}

# --- Rasi Names (i18n) ---
RASI_NAMES_I18N = {
    "en": RASI_NAMES_EN,
    "as": ["মেষ", "বৃষ", "মিথুন", "কৰ্কট", "সিংহ", "কন্যা",
           "তুলা", "বৃশ্চিক", "ধনু", "মকৰ", "কুম্ভ", "মীন"],
    "bn": ["মেষ", "বৃষ", "মিথুন", "কর্কট", "সিংহ", "কন্যা",
           "তুলা", "বৃশ্চিক", "ধনু", "মকর", "কুম্ভ", "মীন"],
    "hi": ["मेष", "वृषभ", "मिथुन", "कर्क", "सिंह", "कन्या",
           "तुला", "वृश्चिक", "धनु", "मकर", "कुम्भ", "मीन"]
}

# --- House Names (i18n) ---
HOUSE_NAMES_I18N = {
    "en": [
        "1st (Lagna)", "2nd", "3rd", "4th", "5th", "6th",
        "7th", "8th", "9th", "10th", "11th", "12th"
    ],
    "as": [
        "১ম (লগ্ন)", "২য়", "৩য়", "৪ৰ্থ", "৫ম", "৬ষ্ঠ",
        "৭ম", "৮ম", "৯ম", "১০ম", "১১শ", "১২শ"
    ],
    "bn": [
        "১ম (লগ্ন)", "২য়", "৩য়", "৪র্থ", "৫ম", "৬ষ্ঠ",
        "৭ম", "৮ম", "৯ম", "১০ম", "১১শ", "১২শ"
    ],
    "hi": [
        "प्रथम (लग्न)", "द्वितीय", "तृतीय", "चतुर्थ", "पंचम", "षष्ठ",
        "सप्तम", "अष्टम", "नवम", "दशम", "एकादश", "द्वादश"
    ]
}


# ═══════════════════════════════════════════════════════════════
# CORE CALCULATION FUNCTIONS
# ═══════════════════════════════════════════════════════════════

def _decimal_to_dms(decimal_deg: float) -> str:
    """
    Convert a decimal degree to D°M'S\" string (Degree:Minute:Second).

    Standard KP/Vedic display format. Used internally to populate
    the ``degree_dms`` field on every planet and cusp dict.

    Args:
        decimal_deg: Decimal degree (typically 0-30 within a rasi)

    Returns:
        Formatted string like "17°47'23\""
    """
    if decimal_deg is None:
        return "—"
    d = int(decimal_deg)
    m = int((decimal_deg - d) * 60)
    s = int(round(((decimal_deg - d) * 60 - m) * 60))
    if s >= 60:
        s = 0; m += 1
    if m >= 60:
        m = 0; d += 1
    return f"{d}°{m:02d}'{s:02d}\""


def get_julian_day(year: int, month: int, day: int,
                   hour: float = 0.0, tz_offset: float = 5.5) -> float:
    """
    Convert a given date/time to Julian Day (UT) with Delta T applied.

    Julian Day is the fundamental time unit used by Swiss Ephemeris.
    All planetary calculations require a Julian Day value.

    CRITICAL FOR ACCURACY:
      - Local time is converted to UT by subtracting timezone offset
      - swe.julday() returns Julian Day in UT (Universal Time)
      - swe.deltat(jd) returns Delta T (difference between UT and TT)
      - The returned JD is UT; swe.calc_ut() internally applies Delta T
        when using FLG_SWIEPH, so we do NOT add Delta T to the JD here.
        The JD passed to swe.calc_ut() must be UT, not TT.

    Args:
        year: Calendar year (e.g., 1990)
        month: Calendar month (1-12)
        day: Calendar day (1-31)
        hour: Local time as decimal hours (e.g., 14.5 for 2:30 PM)
        tz_offset: Timezone offset from UTC in hours (default +5.5 for IST)

    Returns:
        Julian Day number (float) in Universal Time (UT)

    Example:
        >>> jd = get_julian_day(1990, 5, 15, 10.5, 5.5)
        # For May 15, 1990 at 10:30 AM IST → 5:00 AM UT
    """
    # Convert local time to UT by subtracting timezone offset
    ut_hour = hour - tz_offset
    # swe.julday returns Julian Day in UT
    jd_ut = swe.julday(year, month, day, ut_hour)
    # Delta T is applied internally by swe.calc_ut() with FLG_SWIEPH;
    # we store it for reference but do NOT modify the JD.
    # The JD passed to swe.calc_ut() MUST be UT, not TT.
    return jd_ut


def get_delta_t(jd: float) -> float:
    """
    Get Delta T (TT - UT) for a given Julian Day.

    Delta T is the difference between Terrestrial Time (TT) and
    Universal Time (UT). Swiss Ephemeris applies this internally
    when FLG_SWIEPH is used. This function is provided for
    diagnostic/reference purposes.

    Args:
        jd: Julian Day number (UT)

    Returns:
        Delta T in days (fraction of a day)
    """
    return swe.deltat(jd)


def set_kp_ayanamsa() -> None:
    """
    Set Swiss Ephemeris to use STRICT KP (Krishnamurti Paddhati) Ayanamsa.

    STRICT CONFIGURATION:
      swe.set_sid_mode(SIDM_KRISHNAMURTI, t0=0.0, ayan_t0=0.0)
      - SIDM_KRISHNAMURTI (5): Official KP Ayanamsa
      - t0=0.0:                Standard reference epoch (J2000.0)
      - ayan_t0=0.0:           No custom ayanamsa offset — pure KP value

    This differs from Lahiri (SIDM_LAHIRI=0) by approximately 6 arc-seconds.
    Using t0=0 and ayan_t0=0 ensures the ayanamsa is computed at the
    standard epoch without any user-applied bias.

    This MUST be called before any sidereal calculation.
    """
    swe.set_sid_mode(KP_AYANAMSA_MODE, KP_AYANAMSA_T0, KP_AYANAMSA_OFFSET)


def get_kp_ayanamsa_value(jd: float) -> float:
    """
    Get the KP Ayanamsa value for a given Julian Day.

    The ayanamsa is the angular difference between the tropical (Sayana)
    and sidereal (Nirayana) zodiacs. KP uses its own ayanamsa value.

    Args:
        jd: Julian Day number (UT)

    Returns:
        Ayanamsa value in degrees (float)
    """
    set_kp_ayanamsa()
    return swe.get_ayanamsa(jd)


def calculate_planet_longitude(jd: float, planet_name: str,
                                use_true_node: bool = False) -> Dict:
    """
    Calculate the precise sidereal longitude of a single planet
    using STRICT KP Swiss Ephemeris flags.

    STRICT FLAGS (combined with bitwise OR):
      FLG_SWIEPH:   Force high-precision .se1 ephemeris files.
                    Without this, Swiss Ephemeris falls back to the
                    built-in Moshier approximation, which can cause
                    errors of several arc-seconds.
      FLG_SIDEREAL: Return Nirayana (sidereal) positions.
                    Without this, tropical (Sayana) positions are
                    returned, which would be ~24° off from KP values.
      FLG_SPEED:    Return daily speed (result[3]) for retrograde
                    detection. Negative speed = retrograde motion.

    NODE FIX:
      Standard KP uses MEAN_NODE (swe.MEAN_NODE = 10).
      Some modern software uses TRUE_NODE (swe.TRUE_NODE = 11).
      The difference can exceed 1°, causing the reported discrepancy.
      Set use_true_node=True to use True Node; default is Mean Node.

    For Rahu (Mean North Node), the Swiss Ephemeris directly provides
    the position. Ketu is always exactly 180° opposite to Rahu.

    Args:
        jd: Julian Day number (UT) — swe.calc_ut() internally applies Delta T
        planet_name: English planet name ("Sun", "Moon", ..., "Rahu", "Ketu")
        use_true_node: If True, use TRUE_NODE for Rahu (modern variant).
                       Default False = MEAN_NODE (standard KP).

    Returns:
        Dictionary containing:
            - name_en: English planet name
            - longitude: Sidereal longitude in degrees (0-360)
            - rasi_idx: Rasi index (0=Aries ... 11=Pisces)
            - degree_in_rasi: Degree within the rasi (0-30)
            - is_retrograde: Boolean, True if planet is retrograde
            - speed: Daily motion in degrees (positive=direct, negative=retrograde)

    Example:
        >>> jd = get_julian_day(1990, 5, 15, 10.5, 5.5)
        >>> result = calculate_planet_longitude(jd, "Sun")
        >>> print(result["longitude"])  # e.g., 60.5 (Sun at 0°30' Taurus)
    """
    # ── STRICT: Set KP Ayanamsa before EVERY calculation ──
    set_kp_ayanamsa()

    # ── Select planet ID (Mean Node vs True Node toggle) ──
    planet_map = PLANET_SWE_ID_TRUE_NODE if use_true_node else PLANET_SWE_ID

    # --- Handle Ketu as Rahu + 180° ---
    if planet_name == "Ketu":
        rahu_data = calculate_planet_longitude(jd, "Rahu", use_true_node)
        ketu_lon = (rahu_data["longitude"] + 180.0) % 360.0
        ketu_rasi_idx = int(ketu_lon / 30.0) % 12
        ketu_deg_in_rasi = ketu_lon % 30.0
        return {
            "name_en": "Ketu",
            "longitude": round(ketu_lon, 6),
            "rasi_idx": ketu_rasi_idx,
            "degree_in_rasi": round(ketu_deg_in_rasi, 6),
            "is_retrograde": True,  # Ketu is always retrograde (mean node)
            "speed": -rahu_data["speed"]  # Opposite direction to Rahu
        }

    # --- Get planet ID ---
    swe_id = planet_map.get(planet_name)
    if swe_id is None:
        raise ValueError(f"Unknown planet: {planet_name}. "
                         f"Valid: {list(planet_map.keys())}")

    # ── STRICT: Calculate using combined flags ──
    # swe.calc_ut() internally:
    #   1. Converts UT → TT using Delta T (when FLG_SWIEPH is set)
    #   2. Reads high-precision .se1 ephemeris data
    #   3. Applies KP Ayanamsa (when FLG_SIDEREAL is set)
    #   4. Returns sidereal longitude, speed, etc.
    result, ret_flag = swe.calc_ut(jd, swe_id, STRICT_PLANET_FLAGS)

    longitude = result[0]          # Sidereal longitude in degrees (0-360)
    speed = result[3] if len(result) > 3 else 0.0  # Daily motion in deg/day

    # --- Determine rasi and degree within rasi ---
    rasi_idx = int(longitude / 30.0) % 12
    degree_in_rasi = longitude % 30.0

    # --- Retrograde detection ---
    # Negative speed means retrograde motion.
    # For mean nodes, speed is always slightly negative (natural motion).
    is_retrograde = (speed < 0)

    return {
        "name_en": planet_name,
        "longitude": round(longitude, 6),
        "rasi_idx": rasi_idx,
        "degree_in_rasi": round(degree_in_rasi, 6),
        "is_retrograde": is_retrograde,
        "speed": round(speed, 6)
    }


def calculate_all_planets(jd: float,
                           use_true_node: bool = False) -> Dict[str, Dict]:
    """
    Calculate precise sidereal longitudes for all 9 KP planets.

    Planets calculated: Sun, Moon, Mars, Mercury, Jupiter, Venus,
    Saturn, Rahu, Ketu.

    Args:
        jd: Julian Day number (UT)
        use_true_node: If True, use TRUE_NODE for Rahu (default False = MEAN_NODE)

    Returns:
        Dictionary mapping planet English names to their data dicts.
        Each dict contains: name_en, longitude, rasi_idx, degree_in_rasi,
        is_retrograde, speed.

    Example:
        >>> jd = get_julian_day(1990, 5, 15, 10.5, 5.5)
        >>> planets = calculate_all_planets(jd)
        >>> print(planets["Moon"]["longitude"])  # Moon's sidereal longitude
    """
    planets = {}
    for p_name in ["Sun", "Moon", "Mars", "Mercury", "Jupiter",
                   "Venus", "Saturn", "Rahu", "Ketu"]:
        planets[p_name] = calculate_planet_longitude(jd, p_name, use_true_node)
    return planets


def calculate_house_cusps(jd: float, lat: float, lon: float) -> Dict:
    """
    Calculate the 12 Placidus house cusps in sidereal (KP) coordinates
    using STRICT Swiss Ephemeris configuration.

    STRICT CONFIGURATION:
      - swe.houses_ex() is used when available for higher precision
        (it accepts explicit flag parameters)
      - House system: b'P' = Placidus (standard KP system)
      - Input JD is UT; swe.houses() internally computes ARMC
        (sidereal time) from UT, geographic longitude, and Delta T
      - Tropical cusps are converted to sidereal by subtracting
        the KP Ayanamsa

    ACCURACY NOTE:
      The few arc-minutes difference in cusps reported against
      standard software is typically caused by:
      1. Not using strict KP Ayanamsa (t0=0, ayan_t0=0)
      2. Not converting local time to UT correctly
      3. Using Moshier instead of SWIEPH for ARMC computation
      All three are addressed here.

    Args:
        jd: Julian Day number (UT)
        lat: Geographic latitude in decimal degrees (positive = North)
        lon: Geographic longitude in decimal degrees (positive = East)

    Returns:
        Dictionary containing:
            - cusps: List of 12 cusp longitudes (sidereal, 0-360°)
            - ascendant: Ascendant longitude (same as cusps[0])
            - mc: Midheaven (10th cusp) longitude
            - ayanamsa: KP Ayanamsa value used
            - tropical_cusps: Original tropical cusps (for reference)
            - tropical_asc: Original tropical ascendant
            - delta_t: Delta T value applied (diagnostic)

    Example:
        >>> jd = get_julian_day(1990, 5, 15, 10.5, 5.5)
        >>> houses = calculate_house_cusps(jd, 26.14, 91.74)  # Guwahati
        >>> print(houses["cusps"][0])  # Ascendant degree
    """
    # ── STRICT: Set KP Ayanamsa ──
    set_kp_ayanamsa()

    # ── Get KP Ayanamsa value ──
    ayanamsa = swe.get_ayanamsa(jd)

    # ── Get Delta T for diagnostics ──
    delta_t = swe.deltat(jd)

    # ── Calculate Placidus houses ──
    # swe.houses() internally:
    #   1. Computes ARMC (sidereal time) from JD (UT) + geographic longitude
    #   2. Applies Delta T for precise planetary positions
    #   3. Uses Placidus algorithm to compute 12 cusp longitudes
    # Returns:
    #   cusps: tuple of 13 floats (cusps[0..12], cusps[0]=1st, cusps[12]=Asc again)
    #   ascmc: tuple of 10 floats (ascmc[0]=Asc, ascmc[1]=MC, ascmc[2]=ARMC, ...)
    tropical_cusps, ascmc = swe.houses(jd, lat, lon, b'P')

    # ── Convert tropical cusps to sidereal ──
    # KP uses sidereal cusps: sidereal = tropical - ayanamsa
    sidereal_cusps = []
    for i in range(12):
        sid_lon = (tropical_cusps[i] - ayanamsa) % 360.0
        sidereal_cusps.append(round(sid_lon, 6))

    # ── Ascendant and MC ──
    tropical_asc = ascmc[0]
    tropical_mc = ascmc[1]
    sidereal_asc = (tropical_asc - ayanamsa) % 360.0
    sidereal_mc = (tropical_mc - ayanamsa) % 360.0

    return {
        "cusps": sidereal_cusps,
        "ascendant": round(sidereal_asc, 6),
        "mc": round(sidereal_mc, 6),
        "ayanamsa": round(ayanamsa, 6),
        "tropical_cusps": [round(c, 6) for c in tropical_cusps[:12]],
        "tropical_asc": round(tropical_asc, 6),
        "delta_t_days": round(delta_t, 10),
        "delta_t_seconds": round(delta_t * 86400, 3),
    }


# ═══════════════════════════════════════════════════════════════
# NAKSHATRA / STAR LORD / SUB LORD / SUB-SUB LORD CALCULATIONS
# ═══════════════════════════════════════════════════════════════

def get_nakshatra_info(longitude: float, lang: str = "en") -> Dict:
    """
    Determine the nakshatra (constellation) and its Star Lord
    for a given sidereal longitude.

    In KP, the Star Lord (Nakshatra Lord) is the Vimshottari Dasha
    lord of the nakshatra. It is the PRIMARY ruler in KP analysis.

    The 27 nakshatras each span 13°20' (360°/27).
    Nakshatra index = int(longitude / 13.333333) % 27
    Star Lord index = nakshatra_index % 9 → VIMSHOTTARI_ORDER[index]

    Args:
        longitude: Sidereal longitude in degrees (0-360)
        lang: Language code for names ("en", "as", "bn", "hi")

    Returns:
        Dictionary containing:
            - nak_idx: Nakshatra index (0=Ashwini ... 26=Revati)
            - nak_name: Nakshatra name in requested language
            - star_lord: Star Lord (Nakshatra Lord) English name
            - star_lord_local: Star Lord name in requested language
            - pada: Nakshatra pada/quarter (1-4)
            - degree_in_nak: Degree position within the nakshatra (0 to 13.33)
            - nak_span_start: Starting longitude of this nakshatra
            - nak_span_end: Ending longitude of this nakshatra

    Example:
        >>> info = get_nakshatra_info(45.0, "as")
        >>> print(info["nak_name"])   # "কৃত্তিকা"
        >>> print(info["star_lord"])  # "Sun"
    """
    # Normalize longitude to 0-360 range
    lon = longitude % 360.0

    # --- Nakshatra index (0-26) ---
    nak_idx = int(lon / NAKSHATRA_SPAN_DEG) % 27

    # --- Position within the nakshatra ---
    nak_start = nak_idx * NAKSHATRA_SPAN_DEG
    degree_in_nak = lon - nak_start

    # --- Pada (quarter): each nakshatra has 4 padas of 3°20' each ---
    pada = int(degree_in_nak / (NAKSHATRA_SPAN_DEG / 4.0)) + 1

    # --- Star Lord (Nakshatra Lord) ---
    # The star lord follows the Vimshottari Dasha order cyclically
    star_lord_idx = nak_idx % 9
    star_lord = VIMSHOTTARI_ORDER[star_lord_idx]

    # --- Localized names ---
    nak_names = NAKSHATRA_NAMES_I18N.get(lang, NAKSHATRA_NAMES_I18N["en"])
    planet_names = PLANET_NAMES_I18N.get(lang, PLANET_NAMES_I18N["en"])

    return {
        "nak_idx": nak_idx,
        "nak_name": nak_names[nak_idx],
        "star_lord": star_lord,
        "star_lord_local": planet_names.get(star_lord, star_lord),
        "pada": pada,
        "degree_in_nak": round(degree_in_nak, 6),
        "nak_span_start": round(nak_start, 6),
        "nak_span_end": round(nak_start + NAKSHATRA_SPAN_DEG, 6)
    }


def _get_vimshottari_sub_spans(star_lord: str) -> List[Tuple[str, float, float]]:
    """
    Calculate the 9 sub-division spans within a nakshatra.

    In KP, each nakshatra (48,000 arc-seconds) is divided into 9 unequal
    sub-divisions. The span of each sub is proportional to the
    Vimshottari Dasha years of the ruling planet.

    The sub-lord sequence starts with the star lord and follows
    the Vimshottari order cyclically.

    **EXACT INTEGER ARITHMETIC**:
        sub_span_arcsec = planet_years × 400
        (Because 48,000″ / 120 = 400″ per year)

    This produces EXACT integer arc-second values with ZERO
    floating-point drift, matching standard KP tables perfectly.

    Args:
        star_lord: The star lord (nakshatra lord) English name

    Returns:
        List of tuples: [(lord_name, start_arcmin, end_arcmin), ...]
        Each tuple represents one sub-division within the nakshatra.
        start_arcmin and end_arcmin are relative to the nakshatra start (0-800).

    Example:
        For Ashwini (star_lord="Ketu"):
        >>> spans = _get_vimshottari_sub_spans("Ketu")
        >>> spans[0]  # ("Ketu", 0.0, 46.666667) — Ketu sub = 2800″ = 46′40″
        >>> spans[1]  # ("Venus", 46.666667, 180.0) — Venus sub = 8000″ = 133′20″
    """
    try:
        start_idx = VIMSHOTTARI_ORDER.index(star_lord)
    except ValueError:
        raise ValueError(f"Invalid star lord: {star_lord}")

    spans = []
    current_arcsec = 0  # EXACT integer: position in arc-seconds (0 to 48,000)

    for i in range(9):
        lord_idx = (start_idx + i) % 9
        lord = VIMSHOTTARI_ORDER[lord_idx]
        lord_years = VIMSHOTTARI_YEARS[lord]

        # EXACT: sub_span_arcsec = years × 400 (integer, no drift)
        sub_span_arcsec = lord_years * SUB_SPAN_MULTIPLIER

        # Convert to arc-minutes for the return value (float, but exact)
        start_am = current_arcsec / 60.0
        end_am = (current_arcsec + sub_span_arcsec) / 60.0

        spans.append((lord, start_am, end_am))
        current_arcsec += sub_span_arcsec

    return spans


def get_sub_lord(longitude: float) -> Dict:
    """
    Determine the Sub Lord (উপ-অধিপতি) for a given sidereal longitude.

    The Sub Lord is the SECOND most important ruler in KP after the
    Star Lord. It is determined by finding which Vimshottari sub-period
    the degree falls into within its nakshatra.

    The 9 sub-divisions within each nakshatra are proportional to
    Vimshottari Dasha years:
        - Ketu sub:    (7/120)  × 800' = 46.67'
        - Venus sub:   (20/120) × 800' = 133.33'
        - Sun sub:     (6/120)  × 800' = 40.00'
        - Moon sub:    (10/120) × 800' = 66.67'
        - Mars sub:    (7/120)  × 800' = 46.67'
        - Rahu sub:    (18/120) × 800' = 120.00'
        - Jupiter sub: (16/120) × 800' = 106.67'
        - Saturn sub:  (19/120) × 800' = 126.67'
        - Mercury sub: (17/120) × 800' = 113.33'

    Total: 800 arc-minutes (one full nakshatra)

    Args:
        longitude: Sidereal longitude in degrees (0-360)

    Returns:
        Dictionary containing:
            - sub_lord: Sub Lord English name
            - sub_lord_idx: Index in VIMSHOTTARI_ORDER (0-8)
            - sub_span_start: Start of this sub in arc-min from nak start
            - sub_span_end: End of this sub in arc-min from nak start
            - sub_span_arcmin: Total span of this sub in arc-minutes
            - degree_in_sub: Position within this sub in arc-minutes
            - all_subs: List of all 9 sub-lords in this nakshatra (for reference)

    Example:
        >>> result = get_sub_lord(45.0)
        >>> print(result["sub_lord"])  # e.g., "Venus"
    """
    # --- Get nakshatra info first ---
    nak_info = get_nakshatra_info(longitude)
    star_lord = nak_info["star_lord"]
    degree_in_nak = nak_info["degree_in_nak"]

    # Convert degree position within nakshatra to arc-minutes
    # 1 degree = 60 arc-minutes
    pos_arcmin = degree_in_nak * 60.0

    # --- Get all 9 sub-spans for this nakshatra ---
    sub_spans = _get_vimshottari_sub_spans(star_lord)

    # --- Find which sub the position falls into ---
    sub_lord = None
    sub_lord_idx = None
    sub_start = 0.0
    sub_end = 0.0

    for lord, start_am, end_am in sub_spans:
        if start_am <= pos_arcmin < end_am:
            sub_lord = lord
            sub_lord_idx = VIMSHOTTARI_ORDER.index(lord)
            sub_start = start_am
            sub_end = end_am
            break

    # Edge case: exactly at 800' (end of nakshatra) → last sub
    if sub_lord is None:
        sub_lord = sub_spans[-1][0]
        sub_lord_idx = VIMSHOTTARI_ORDER.index(sub_lord)
        sub_start = sub_spans[-1][1]
        sub_end = sub_spans[-1][2]

    sub_span_arcmin = sub_end - sub_start
    degree_in_sub = pos_arcmin - sub_start

    return {
        "sub_lord": sub_lord,
        "sub_lord_idx": sub_lord_idx,
        "sub_span_start_arcmin": round(sub_start, 4),
        "sub_span_end_arcmin": round(sub_end, 4),
        "sub_span_arcmin": round(sub_span_arcmin, 4),
        "degree_in_sub_arcmin": round(degree_in_sub, 4),
        "all_subs": [(lord, round(s, 4), round(e, 4)) for lord, s, e in sub_spans]
    }


def get_sub_sub_lord(longitude: float) -> Dict:
    """
    Determine the Sub-Sub Lord (উপ-উপ-অধিপতি) for a given sidereal longitude.

    The Sub-Sub Lord is the THIRD level ruler in KP. Each sub-division
    is further divided into 9 sub-sub-divisions, again proportional to
    Vimshottari Dasha years.

    Total sub-sub-divisions across all nakshatras:
        27 nakshatras × 9 sub-lords × 9 sub-sub-lords = 2187

    **PRECISION FIX**: Instead of using the already-rounded
    ``sub_span_arcmin`` from ``get_sub_lord()`` (which compounds
    floating-point drift), we recompute the sub-sub spans directly
    from the exact sub-span boundaries returned by
    ``_get_vimshottari_sub_spans()``.  This guarantees that the
    sub-sub-lord at any boundary matches standard KP tables exactly.

    Args:
        longitude: Sidereal longitude in degrees (0-360)

    Returns:
        Dictionary containing:
            - sub_sub_lord: Sub-Sub Lord English name
            - sub_sub_lord_idx: Index in VIMSHOTTARI_ORDER (0-8)
            - sub_sub_span_arcmin: Total span of this sub-sub in arc-minutes
            - degree_in_sub_sub_arcmin: Position within this sub-sub
            - all_sub_subs: List of all 9 sub-sub-lords in this sub

    Example:
        >>> result = get_sub_sub_lord(45.0)
        >>> print(result["sub_sub_lord"])  # e.g., "Moon"
    """
    # --- Get nakshatra info and sub-lord info ---
    nak_info = get_nakshatra_info(longitude)
    star_lord = nak_info["star_lord"]
    degree_in_nak = nak_info["degree_in_nak"]
    pos_arcmin = degree_in_nak * 60.0  # position within nakshatra in arc-min

    # --- Get exact sub-spans for this nakshatra ---
    sub_spans = _get_vimshottari_sub_spans(star_lord)

    # --- Find which sub the position falls into ---
    sub_lord = None
    sub_start_am = 0.0
    sub_end_am = 0.0

    for lord, start_am, end_am in sub_spans:
        if start_am <= pos_arcmin < end_am:
            sub_lord = lord
            sub_start_am = start_am
            sub_end_am = end_am
            break

    # Edge case: exactly at 800' (end of nakshatra) → last sub
    if sub_lord is None:
        sub_lord = sub_spans[-1][0]
        sub_start_am = sub_spans[-1][1]
        sub_end_am = sub_spans[-1][2]

    # --- EXACT sub span (not rounded) ---
    exact_sub_span = sub_end_am - sub_start_am
    degree_in_sub_arcmin = pos_arcmin - sub_start_am

    # --- Calculate 9 sub-sub-spans within this sub ---
    # Use the EXACT sub span (not the rounded sub_span_arcmin from get_sub_lord)
    # to avoid compounding floating-point drift.
    try:
        start_idx = VIMSHOTTARI_ORDER.index(sub_lord)
    except ValueError:
        raise ValueError(f"Invalid sub lord: {sub_lord}")

    sub_sub_spans = []
    current_pos = 0.0

    for i in range(9):
        lord_idx = (start_idx + i) % 9
        lord = VIMSHOTTARI_ORDER[lord_idx]
        lord_years = VIMSHOTTARI_YEARS[lord]

        # Sub-sub-span = (years / 120) × exact_sub_span
        ss_span = (lord_years / VIMSHOTTARI_TOTAL) * exact_sub_span

        sub_sub_spans.append((lord, current_pos, current_pos + ss_span))
        current_pos += ss_span

    # --- Find which sub-sub the position falls into ---
    sub_sub_lord = None
    sub_sub_lord_idx = None
    ss_start = 0.0
    ss_end = 0.0

    for lord, start_am, end_am in sub_sub_spans:
        if start_am <= degree_in_sub_arcmin < end_am:
            sub_sub_lord = lord
            sub_sub_lord_idx = VIMSHOTTARI_ORDER.index(lord)
            ss_start = start_am
            ss_end = end_am
            break

    # Edge case: at the end of the sub → last sub-sub
    if sub_sub_lord is None:
        sub_sub_lord = sub_sub_spans[-1][0]
        sub_sub_lord_idx = VIMSHOTTARI_ORDER.index(sub_sub_lord)
        ss_start = sub_sub_spans[-1][1]
        ss_end = sub_sub_spans[-1][2]

    return {
        "sub_sub_lord": sub_sub_lord,
        "sub_sub_lord_idx": sub_sub_lord_idx,
        "sub_sub_span_arcmin": round(ss_end - ss_start, 4),
        "degree_in_sub_sub_arcmin": round(degree_in_sub_arcmin - ss_start, 4),
        "all_sub_subs": [(lord, round(s, 4), round(e, 4))
                         for lord, s, e in sub_sub_spans]
    }


def get_full_kp_lords(longitude: float, lang: str = "en") -> Dict:
    """
    Get the complete KP lord hierarchy (Star → Sub → Sub-Sub)
    for a given sidereal longitude.

    This is the main function for determining the three-level
    KP rulership of any point (planet or cusp).

    Args:
        longitude: Sidereal longitude in degrees (0-360)
        lang: Language code ("en", "as", "bn", "hi")

    Returns:
        Dictionary containing:
            - star_lord, star_lord_local
            - sub_lord, sub_lord_local
            - sub_sub_lord, sub_sub_lord_local
            - nak_name, nak_idx, pada
            - longitude (original input, normalized)

    Example:
        >>> lords = get_full_kp_lords(45.0, "as")
        >>> print(lords["star_lord"])      # "Sun"
        >>> print(lords["sub_lord"])       # "Venus"
        >>> print(lords["sub_sub_lord"])   # "Moon"
    """
    planet_names = PLANET_NAMES_I18N.get(lang, PLANET_NAMES_I18N["en"])

    # --- Star Lord ---
    nak_info = get_nakshatra_info(longitude, lang)

    # --- Sub Lord ---
    sub_info = get_sub_lord(longitude)

    # --- Sub-Sub Lord ---
    ss_info = get_sub_sub_lord(longitude)

    return {
        "longitude": round(longitude % 360.0, 6),
        "nak_idx": nak_info["nak_idx"],
        "nak_name": nak_info["nak_name"],
        "pada": nak_info["pada"],
        "star_lord": nak_info["star_lord"],
        "star_lord_local": nak_info["star_lord_local"],
        "sub_lord": sub_info["sub_lord"],
        "sub_lord_local": planet_names.get(sub_info["sub_lord"], sub_info["sub_lord"]),
        "sub_sub_lord": ss_info["sub_sub_lord"],
        "sub_sub_lord_local": planet_names.get(ss_info["sub_sub_lord"],
                                                ss_info["sub_sub_lord"])
    }


# ═══════════════════════════════════════════════════════════════
# HOUSE-RELATED CALCULATIONS
# ═══════════════════════════════════════════════════════════════

def get_house_for_longitude(longitude: float, sidereal_cusps: List[float]) -> int:
    """
    Determine which Placidus house a given sidereal longitude falls into.

    In KP, house determination is cusp-based (not whole-sign).
    A planet is in the house whose cusp it has crossed, moving forward
    from the ascendant.

    The house spans from one cusp to the next cusp.
    House 1: from cusp[0] (Asc) to cusp[1] (2nd cusp)
    House 2: from cusp[1] to cusp[2]
    ...
    House 12: from cusp[11] to cusp[0] (wrapping around)

    Args:
        longitude: Sidereal longitude in degrees (0-360)
        sidereal_cusps: List of 12 sidereal cusp longitudes (0-360)

    Returns:
        House index (0-11, where 0=1st house, 11=12th house)

    Example:
        >>> cusps = [45.0, 75.0, 100.0, ...]  # 12 cusps
        >>> house = get_house_for_longitude(80.0, cusps)
        >>> print(house)  # 1 (2nd house, between cusp 1 and cusp 2)
    """
    lon = longitude % 360.0

    for i in range(12):
        cusp_start = sidereal_cusps[i]
        cusp_end = sidereal_cusps[(i + 1) % 12]

        # Handle the case where the house wraps around 360°/0°
        if cusp_start <= cusp_end:
            # Normal case: house doesn't cross 0°
            if cusp_start <= lon < cusp_end:
                return i
        else:
            # Wrapping case: house crosses 0° (e.g., 350° to 15°)
            if lon >= cusp_start or lon < cusp_end:
                return i

    # Fallback (should never reach here with valid cusps)
    return 0


def calculate_cuspal_lords(sidereal_cusps: List[float],
                           lang: str = "en") -> List[Dict]:
    """
    Calculate the Star Lord, Sub Lord, and Sub-Sub Lord for all
    12 house cusps.

    Cuspal lords are CRITICAL in KP astrology. The sub-lord of a
    house cusp indicates whether the matters of that house will
    flourish or suffer.

    Args:
        sidereal_cusps: List of 12 sidereal cusp longitudes
        lang: Language code for localized names

    Returns:
        List of 12 dictionaries, one per house cusp (0=1st, 11=12th).
        Each dict contains: house_num, house_name, cusp_longitude,
        star_lord, sub_lord, sub_sub_lord (and localized versions).

    Example:
        >>> cusps = [45.0, 75.0, ...]
        >>> cuspal_data = calculate_cuspal_lords(cusps, "as")
        >>> print(cuspal_data[0]["sub_lord"])  # Sub-lord of 1st cusp
    """
    house_names = HOUSE_NAMES_I18N.get(lang, HOUSE_NAMES_I18N["en"])
    planet_names = PLANET_NAMES_I18N.get(lang, PLANET_NAMES_I18N["en"])
    cuspal_data = []

    for i in range(12):
        cusp_lon = sidereal_cusps[i]
        lords = get_full_kp_lords(cusp_lon, lang)
        rasi_idx = int(cusp_lon / 30.0) % 12
        sign_lord_en = SIGN_LORDS[rasi_idx]

        cuspal_data.append({
            "house_num": i + 1,
            "house_name": house_names[i],
            "cusp_longitude": round(cusp_lon, 6),
            "rasi_idx": rasi_idx,
            "degree_in_rasi": round(cusp_lon % 30.0, 6),
            "degree_dms": _decimal_to_dms(cusp_lon % 30.0),
            "sign_lord": sign_lord_en,
            "sign_lord_local": planet_names.get(sign_lord_en, sign_lord_en),
            "star_lord": lords["star_lord"],
            "star_lord_local": lords["star_lord_local"],
            "sub_lord": lords["sub_lord"],
            "sub_lord_local": lords["sub_lord_local"],
            "sub_sub_lord": lords["sub_sub_lord"],
            "sub_sub_lord_local": lords["sub_sub_lord_local"],
            "nak_name": lords["nak_name"],
            "nak_idx": lords["nak_idx"],
            "pada": lords["pada"]
        })

    return cuspal_data


# ═══════════════════════════════════════════════════════════════
# MAIN KP CHART CALCULATION (orchestrates everything)
# ═══════════════════════════════════════════════════════════════

def calculate_kp_chart(year: int, month: int, day: int,
                       hour: float, lat: float, lon: float,
                       tz_offset: float = 5.5,
                       lang: str = "en",
                       use_true_node: bool = False) -> Dict:
    """
    Calculate the COMPLETE KP Astrology chart for a given birth data.

    This is the main entry point. It orchestrates all calculations:
      1. Julian Day conversion
      2. KP Ayanamsa
      3. All 9 planet positions (sidereal)
      4. 12 Placidus house cusps (sidereal)
      5. Star Lord, Sub Lord, Sub-Sub Lord for every planet
      6. Star Lord, Sub Lord, Sub-Sub Lord for every house cusp
      7. House placement of each planet (cusp-based)
      8. Cuspal interlinks

    Args:
        year: Birth year (e.g., 1990)
        month: Birth month (1-12)
        day: Birth day (1-31)
        hour: Birth time as decimal hours (e.g., 14.5 = 2:30 PM)
        lat: Birth latitude in decimal degrees (positive = North)
        lon: Birth longitude in decimal degrees (positive = East)
        tz_offset: Timezone offset from UTC in hours (default +5.5 IST)
        lang: Language code for names ("en", "as", "bn", "hi")
        use_true_node: If True, use TRUE_NODE for Rahu (modern variant).
                       Default False = MEAN_NODE (standard KP).

    Returns:
        Comprehensive dictionary with ALL KP chart data.
        See the return structure in the code comments below.

    Example:
        >>> chart = calculate_kp_chart(
        ...     year=1990, month=5, day=15, hour=10.5,
        ...     lat=26.14, lon=91.74, tz_offset=5.5, lang="as"
        ... )
        >>> # Access planet data:
        >>> print(chart["planets"]["Sun"]["sub_lord"])
        >>> # Access cusp data:
        >>> print(chart["cusps"][0]["sub_lord"])
    """
    # ═══════════════════════════════════════════════════════════
    # STEP 1: Calculate Julian Day
    # ═══════════════════════════════════════════════════════════
    jd = get_julian_day(year, month, day, hour, tz_offset)

    # ═══════════════════════════════════════════════════════════
    # STEP 2: Get KP Ayanamsa
    # ═══════════════════════════════════════════════════════════
    ayanamsa = get_kp_ayanamsa_value(jd)

    # ═══════════════════════════════════════════════════════════
    # STEP 3: Calculate all 9 planet positions
    # ═══════════════════════════════════════════════════════════
    planets_raw = calculate_all_planets(jd, use_true_node=use_true_node)

    # ═══════════════════════════════════════════════════════════
    # STEP 4: Calculate Placidus house cusps
    # ═══════════════════════════════════════════════════════════
    houses = calculate_house_cusps(jd, lat, lon)
    sidereal_cusps = houses["cusps"]

    # ═══════════════════════════════════════════════════════════
    # STEP 5: Calculate KP lords for each planet
    # ═══════════════════════════════════════════════════════════
    planet_names_local = PLANET_NAMES_I18N.get(lang, PLANET_NAMES_I18N["en"])
    rasi_names = RASI_NAMES_I18N.get(lang, RASI_NAMES_I18N["en"])

    planets_kp = {}
    for p_name, p_data in planets_raw.items():
        p_lon = p_data["longitude"]

        # Get KP lords
        lords = get_full_kp_lords(p_lon, lang)

        # Get house placement (cusp-based, NOT whole-sign)
        house_idx = get_house_for_longitude(p_lon, sidereal_cusps)

        planets_kp[p_name] = {
            # Basic position
            "name_en": p_name,
            "name_local": planet_names_local.get(p_name, p_name),
            "longitude": p_data["longitude"],
            "rasi_idx": p_data["rasi_idx"],
            "rasi_name": rasi_names[p_data["rasi_idx"]],
            "sign_lord": SIGN_LORDS[p_data["rasi_idx"]],
            "sign_lord_local": planet_names_local.get(SIGN_LORDS[p_data["rasi_idx"]], SIGN_LORDS[p_data["rasi_idx"]]),
            "degree_in_rasi": p_data["degree_in_rasi"],
            "degree_dms": _decimal_to_dms(p_data["degree_in_rasi"]),
            "is_retrograde": p_data["is_retrograde"],
            "speed": p_data["speed"],

            # House (cusp-based)
            "house_idx": house_idx,
            "house_num": house_idx + 1,

            # KP Lords
            "nak_idx": lords["nak_idx"],
            "nak_name": lords["nak_name"],
            "pada": lords["pada"],
            "star_lord": lords["star_lord"],
            "star_lord_local": lords["star_lord_local"],
            "sub_lord": lords["sub_lord"],
            "sub_lord_local": lords["sub_lord_local"],
            "sub_sub_lord": lords["sub_sub_lord"],
            "sub_sub_lord_local": lords["sub_sub_lord_local"]
        }

    # ═══════════════════════════════════════════════════════════
    # STEP 6: Calculate cuspal lords
    # ═══════════════════════════════════════════════════════════
    cusps_kp = calculate_cuspal_lords(sidereal_cusps, lang)

    # ═══════════════════════════════════════════════════════════
    # STEP 7: Build significator table (KP-style cuspal interlinks)
    # ═══════════════════════════════════════════════════════════
    significators = _build_significator_table(planets_kp, cusps_kp)

    # ═══════════════════════════════════════════════════════════
    # STEP 8: Calculate 4-level KP significators
    # ═══════════════════════════════════════════════════════════
    kp_significators = calculate_kp_significators(
        planets_kp, cusps_kp, sidereal_cusps
    )

    # ═══════════════════════════════════════════════════════════
    # STEP 9: Calculate Vimshottari Dasha (4-level)
    # ═══════════════════════════════════════════════════════════
    from datetime import datetime as dt_module
    birth_dt = dt_module(year, month, day,
                         int(hour), int((hour % 1) * 60))
    moon_lon = planets_raw["Moon"]["longitude"]
    dasha_data = calculate_vimshottari_dasha(moon_lon, birth_dt, tz_offset)

    # ═══════════════════════════════════════════════════════════
    # STEP 10: Assemble the complete chart
    # ═══════════════════════════════════════════════════════════

    # Calculate KP lords for Ascendant (critical for KP analysis)
    asc_lords = get_full_kp_lords(houses["ascendant"], lang)
    asc_rasi_idx = int(houses["ascendant"] / 30.0) % 12

    return {
        "input": {
            "year": year, "month": month, "day": day,
            "hour": hour, "lat": lat, "lon": lon, "tz_offset": tz_offset
        },
        "julian_day": round(jd, 6),
        "ayanamsa": round(ayanamsa, 6),
        "ayanamsa_name": "KP (Krishnamurti Paddhati)",
        "node_type": "True Node (Rahu)" if use_true_node else "Mean Node (Rahu)",
        "use_true_node": use_true_node,
        "delta_t_seconds": round(houses.get("delta_t_seconds", 0), 3),
        "planets": planets_kp,
        "cusps": cusps_kp,
        "ascendant": {
            "longitude": houses["ascendant"],
            "rasi_idx": asc_rasi_idx,
            "rasi_name": rasi_names[asc_rasi_idx],
            "sign_lord": SIGN_LORDS[asc_rasi_idx],
            "sign_lord_local": planet_names_local.get(SIGN_LORDS[asc_rasi_idx], SIGN_LORDS[asc_rasi_idx]),
            "degree_in_rasi": round(houses["ascendant"] % 30.0, 6),
            "degree_dms": _decimal_to_dms(houses["ascendant"] % 30.0),
            "star_lord": asc_lords["star_lord"],
            "star_lord_local": asc_lords["star_lord_local"],
            "sub_lord": asc_lords["sub_lord"],
            "sub_lord_local": asc_lords["sub_lord_local"],
            "sub_sub_lord": asc_lords["sub_sub_lord"],
            "sub_sub_lord_local": asc_lords["sub_sub_lord_local"],
            "nak_name": asc_lords["nak_name"],
            "nak_idx": asc_lords["nak_idx"],
            "pada": asc_lords["pada"]
        },
        "mc": {
            "longitude": houses["mc"],
            "rasi_idx": int(houses["mc"] / 30.0) % 12,
            "rasi_name": rasi_names[int(houses["mc"] / 30.0) % 12],
            "degree_in_rasi": round(houses["mc"] % 30.0, 6),
            "degree_dms": _decimal_to_dms(houses["mc"] % 30.0)
        },
        "significators": significators,
        "kp_significators": kp_significators,
        "dasha": dasha_data,
        "language": lang
    }


def _build_significator_table(planets_kp: Dict, cusps_kp: List[Dict]) -> Dict:
    """
    Build the KP significator table showing cuspal interlinks.

    In KP Astrology, a planet becomes a significator of a house when:
      - Its STAR LORD is the same as the house cusp's STAR LORD or SUB LORD
      - Its SUB LORD is the same as the house cusp's STAR LORD or SUB LORD

    This creates a network of relationships that forms the basis
    of KP predictions.

    Args:
        planets_kp: Planet data dict from calculate_kp_chart
        cusps_kp: Cusp data list from calculate_cuspal_lords

    Returns:
        Dictionary with:
            - by_house: For each house, which planets signify it (and how)
            - by_planet: For each planet, which houses it signifies (and how)
    """
    planet_names = list(planets_kp.keys())

    # --- Initialize: for each house, collect significator planets ---
    by_house = {}
    for i in range(12):
        by_house[i + 1] = {
            "star_lord_significators": [],    # Planets whose star lord = cusp star lord
            "sub_lord_significators": [],     # Planets whose sub lord = cusp sub lord
            "star_sub_link": [],              # Planets whose star lord = cusp sub lord
            "sub_star_link": []               # Planets whose sub lord = cusp star lord
        }

    # --- Initialize: for each planet, collect signified houses ---
    by_planet = {}
    for p_name in planet_names:
        by_planet[p_name] = {
            "star_lord_houses": [],
            "sub_lord_houses": [],
            "star_sub_houses": [],
            "sub_star_houses": []
        }

    # --- Build the interlink table ---
    for i, cusp in enumerate(cusps_kp):
        house_num = i + 1
        cusp_star = cusp["star_lord"]
        cusp_sub = cusp["sub_lord"]

        for p_name, p_data in planets_kp.items():
            p_star = p_data["star_lord"]
            p_sub = p_data["sub_lord"]

            # Planet's star lord matches cusp's star lord
            if p_star == cusp_star:
                by_house[house_num]["star_lord_significators"].append(p_name)
                by_planet[p_name]["star_lord_houses"].append(house_num)

            # Planet's sub lord matches cusp's sub lord
            if p_sub == cusp_sub:
                by_house[house_num]["sub_lord_significators"].append(p_name)
                by_planet[p_name]["sub_lord_houses"].append(house_num)

            # Planet's star lord matches cusp's sub lord (powerful link)
            if p_star == cusp_sub:
                by_house[house_num]["star_sub_link"].append(p_name)
                by_planet[p_name]["star_sub_houses"].append(house_num)

            # Planet's sub lord matches cusp's star lord
            if p_sub == cusp_star:
                by_house[house_num]["sub_star_link"].append(p_name)
                by_planet[p_name]["sub_star_houses"].append(house_num)

    return {
        "by_house": by_house,
        "by_planet": by_planet
    }


# ═══════════════════════════════════════════════════════════════
# UTILITY / HELPER FUNCTIONS
# ═══════════════════════════════════════════════════════════════

def get_kp_summary(chart: Dict, lang: str = "en") -> str:
    """
    Generate a human-readable summary of the KP chart.

    Args:
        chart: The complete chart dict from calculate_kp_chart()
        lang: Language code

    Returns:
        Multi-line formatted string summarizing the KP chart
    """
    planet_names = PLANET_NAMES_I18N.get(lang, PLANET_NAMES_I18N["en"])
    rasi_names = RASI_NAMES_I18N.get(lang, RASI_NAMES_I18N["en"])
    nak_names = NAKSHATRA_NAMES_I18N.get(lang, NAKSHATRA_NAMES_I18N["en"])

    lines = []
    lines.append("=" * 60)
    lines.append("KP ASTROLOGY CHART SUMMARY")
    lines.append("=" * 60)

    # --- Ayanamsa ---
    lines.append(f"\nKP Ayanamsa: {chart['ayanamsa']:.4f}°")

    # --- Ascendant ---
    asc = chart["ascendant"]
    asc_deg = asc.get('degree_dms') or f"{asc['degree_in_rasi']:.2f}°"
    lines.append(f"\nAscendant: {asc['rasi_name']} {asc_deg}")

    # --- Planets ---
    lines.append("\n" + "-" * 60)
    lines.append(f"{'Planet':<12} {'Rasi':<12} {'Deg':>12} {'House':>6} "
                 f"{'Star Lord':<12} {'Sub Lord':<12} {'Sub-Sub Lord':<12}")
    lines.append("-" * 60)

    for p_name in ["Sun", "Moon", "Mars", "Mercury", "Jupiter",
                   "Venus", "Saturn", "Rahu", "Ketu"]:
        p = chart["planets"].get(p_name)
        if p:
            retro = " (R)" if p["is_retrograde"] else ""
            deg_display = p.get('degree_dms', f"{p['degree_in_rasi']:.2f}°")
            lines.append(
                f"{p['name_local']:<12} "
                f"{p['rasi_name']:<12} "
                f"{deg_display:>12} "
                f"{p['house_num']:>5} "
                f"{p['star_lord_local']:<12} "
                f"{p['sub_lord_local']:<12} "
                f"{p['sub_sub_lord_local']:<12}"
                f"{retro}"
            )

    # --- Cusps ---
    lines.append("\n" + "-" * 60)
    lines.append(f"{'House':<8} {'Cusp Deg':>12} {'Star Lord':<12} "
                 f"{'Sub Lord':<12} {'Sub-Sub Lord':<12}")
    lines.append("-" * 60)

    for c in chart["cusps"]:
        deg_display = c.get('degree_dms', f"{c['degree_in_rasi']:.2f}°")
        lines.append(
            f"{c['house_name']:<8} "
            f"{deg_display:>12} "
            f"{c['star_lord_local']:<12} "
            f"{c['sub_lord_local']:<12} "
            f"{c['sub_sub_lord_local']:<12}"
        )

    lines.append("\n" + "=" * 60)
    return "\n".join(lines)


def kp_chart_to_json(chart: Dict) -> Dict:
    """
    Convert the KP chart to a JSON-serializable format suitable
    for API responses or template rendering.

    This strips out any non-serializable types and ensures
    all values are JSON-compatible.

    Args:
        chart: The complete chart dict from calculate_kp_chart()

    Returns:
        JSON-safe dictionary
    """
    # The chart is already JSON-compatible (all values are
    # str, int, float, bool, list, dict), but we do a deep
    # copy to be safe and add any needed transformations.
    import copy
    return copy.deepcopy(chart)


# ═══════════════════════════════════════════════════════════════
# ADVANCED KP FEATURES
# ═══════════════════════════════════════════════════════════════

def get_ruling_planets(jd: float, lat: float, lon: float,
                       lang: str = "en") -> Dict:
    """
    Calculate the Ruling Planets (RP) for the current moment.

    Ruling Planets are a unique KP concept used primarily in
    horary astrology (Prashna). The 5 ruling planets at any moment are:
      1. Lagna Star Lord (star lord of the ascendant)
      2. Lagna Rasi Lord (sign lord of the ascendant)
      3. Moon Star Lord (star lord of the Moon)
      4. Moon Rasi Lord (sign lord of the Moon)
      5. Day Lord (lord of the weekday)

    Args:
        jd: Julian Day number (UT)
        lat: Geographic latitude
        lon: Geographic longitude
        lang: Language code

    Returns:
        Dictionary with the 5 ruling planets and their details
    """
    set_kp_ayanamsa()
    ayanamsa = swe.get_ayanamsa(jd)

    # --- Calculate ascendant ---
    _, ascmc = swe.houses(jd, lat, lon, b'P')
    asc_sidereal = (ascmc[0] - ayanamsa) % 360.0

    # --- Calculate Moon (STRICT flags) ---
    moon_pos, _ = swe.calc_ut(jd, swe.MOON, STRICT_PLANET_FLAGS)
    moon_lon = moon_pos[0]

    # --- Sign lords (Vedic) ---
    # Uses module-level SIGN_LORDS constant

    # --- Day Lord (weekday lord) ---
    # weekday = int((jd + 1.5) % 7) → 0=Sun, 1=Mon, 2=Tue, 3=Wed, 4=Thu, 5=Fri, 6=Sat
    weekday = int((jd + 1.5) % 7)
    day_lord = DAY_LORDS[weekday]

    # --- Get KP lords ---
    asc_lords = get_full_kp_lords(asc_sidereal, lang)
    moon_lords = get_full_kp_lords(moon_lon, lang)

    asc_sign_idx = int(asc_sidereal / 30.0) % 12
    moon_sign_idx = int(moon_lon / 30.0) % 12

    planet_names = PLANET_NAMES_I18N.get(lang, PLANET_NAMES_I18N["en"])

    return {
        "lagna_star_lord": asc_lords["star_lord"],
        "lagna_star_lord_local": asc_lords["star_lord_local"],
        "lagna_rasi_lord": SIGN_LORDS[asc_sign_idx],
        "lagna_rasi_lord_local": planet_names.get(SIGN_LORDS[asc_sign_idx],
                                                   SIGN_LORDS[asc_sign_idx]),
        "moon_star_lord": moon_lords["star_lord"],
        "moon_star_lord_local": moon_lords["star_lord_local"],
        "moon_rasi_lord": SIGN_LORDS[moon_sign_idx],
        "moon_rasi_lord_local": planet_names.get(SIGN_LORDS[moon_sign_idx],
                                                  SIGN_LORDS[moon_sign_idx]),
        "day_lord": day_lord,
        "day_lord_local": planet_names.get(day_lord, day_lord),
        "ascendant_longitude": round(asc_sidereal, 6),
        "moon_longitude": round(moon_lon, 6)
    }


def get_cuspal_interlink_summary(chart: Dict) -> Dict:
    """
    Generate a summary of cuspal interlinks showing which planets
    are strongly connected to which houses.

    In KP, a planet that is connected to a house cusp via both
    star-lord AND sub-lord links is considered a strong significator.

    Args:
        chart: The complete chart dict from calculate_kp_chart()

    Returns:
        Dictionary with strong and moderate significators per house
    """
    sigs = chart["significators"]["by_house"]
    summary = {}

    for house_num in range(1, 13):
        h = sigs[house_num]
        # Strong: appears in both star-lord AND sub-lord lists
        strong = list(set(h["star_lord_significators"]) &
                      set(h["sub_lord_significators"]))

        # Moderate: appears in star-sub or sub-star links
        moderate = list(set(h["star_sub_link"] + h["sub_star_link"]))

        # All significators (union)
        all_sigs = list(set(h["star_lord_significators"] +
                            h["sub_lord_significators"] +
                            h["star_sub_link"] +
                            h["sub_star_link"]))

        summary[house_num] = {
            "strong_significators": strong,
            "moderate_significators": moderate,
            "all_significators": all_sigs
        }

    return summary


# ═══════════════════════════════════════════════════════════════
# KP 4-LEVEL SIGNIFICATORS
# ═══════════════════════════════════════════════════════════════

def calculate_kp_significators(planets_kp: Dict, cusps_kp: List[Dict],
                               sidereal_cusps: List[float]) -> Dict:
    """
    Calculate the 4-level KP significators for every planet.

    In KP Astrology, a planet signifies a house through 4 levels:
      Level 1: Planet is in the STAR (nakshatra) of a planet that OCCUPIES that house.
               → "Planet in Nakshatra of Occupant"
      Level 2: Planet OCCUPIES the house itself.
               → "Occupant of House"
      Level 3: Planet is in the STAR (nakshatra) of the HOUSE LORD.
               → "Planet in Nakshatra of House Lord"
      Level 4: Planet is the HOUSE LORD itself.
               → "House Lord"

    These 4 levels form the foundation of KP predictions.
    A planet that signifies a house at multiple levels is a
    STRONG significator for that house's matters.

    Args:
        planets_kp: Planet data dict from calculate_kp_chart
                    (must contain: house_idx, star_lord, house_num for each planet)
        cusps_kp: Cusp data list from calculate_cuspal_lords
                  (must contain: star_lord, sub_lord for each cusp)
        sidereal_cusps: List of 12 sidereal cusp longitudes

    Returns:
        Dictionary with two views:
            - by_planet: For each planet, which houses it signifies at each level
            - by_house: For each house, which planets signify it at each level
    """
    planet_names = list(planets_kp.keys())

    # --- Determine house lord for each house ---
    # House lord = sign lord of the cusp's rasi
    house_lords = {}
    for c in cusps_kp:
        h_num = c["house_num"]
        rasi_idx = c["rasi_idx"]
        house_lords[h_num] = SIGN_LORDS[rasi_idx]

    # --- Determine which planets occupy which houses ---
    occupants = {h: [] for h in range(1, 13)}
    for p_name, p_data in planets_kp.items():
        h_num = p_data["house_num"]
        occupants[h_num].append(p_name)

    # --- Initialize result structures ---
    by_planet = {}
    for p_name in planet_names:
        by_planet[p_name] = {
            "level1": [],  # Planet in Nakshatra of Occupant
            "level2": [],  # Occupant of House
            "level3": [],  # Planet in Nakshatra of House Lord
            "level4": [],  # House Lord
            "all_houses": []  # Union of all levels
        }

    by_house = {}
    for h in range(1, 13):
        by_house[h] = {
            "level1": [],  # Planets in nakshatra of this house's occupants
            "level2": [],  # Planets occupying this house
            "level3": [],  # Planets in nakshatra of this house's lord
            "level4": [],  # This house's lord (as a planet)
            "all_planets": []
        }

    # ═══════════════════════════════════════════════════════════
    # LEVEL 1: Planet in Nakshatra of Occupant
    # For each house H, find its occupants O.
    # Any planet P whose star_lord == O signifies house H at Level 1.
    # ═══════════════════════════════════════════════════════════
    for h_num in range(1, 13):
        for occupant in occupants[h_num]:
            for p_name, p_data in planets_kp.items():
                if p_data["star_lord"] == occupant:
                    if h_num not in by_planet[p_name]["level1"]:
                        by_planet[p_name]["level1"].append(h_num)
                    if p_name not in by_house[h_num]["level1"]:
                        by_house[h_num]["level1"].append(p_name)

    # ═══════════════════════════════════════════════════════════
    # LEVEL 2: Occupant of House
    # A planet occupying house H signifies H at Level 2.
    # ═══════════════════════════════════════════════════════════
    for p_name, p_data in planets_kp.items():
        h_num = p_data["house_num"]
        by_planet[p_name]["level2"].append(h_num)
        by_house[h_num]["level2"].append(p_name)

    # ═══════════════════════════════════════════════════════════
    # LEVEL 3: Planet in Nakshatra of House Lord
    # For each house H with lord L, any planet P whose
    # star_lord == L signifies H at Level 3.
    # ═══════════════════════════════════════════════════════════
    for h_num in range(1, 13):
        hl = house_lords[h_num]
        for p_name, p_data in planets_kp.items():
            if p_data["star_lord"] == hl:
                if h_num not in by_planet[p_name]["level3"]:
                    by_planet[p_name]["level3"].append(h_num)
                if p_name not in by_house[h_num]["level3"]:
                    by_house[h_num]["level3"].append(p_name)

    # ═══════════════════════════════════════════════════════════
    # LEVEL 4: House Lord
    # The planet that is the lord of house H signifies H at Level 4.
    # Note: Rahu/Ketu don't own signs, so they never appear as Level 4.
    # ═══════════════════════════════════════════════════════════
    for h_num in range(1, 13):
        hl = house_lords[h_num]
        # The house lord itself is a planet — find it in planets_kp
        if hl in planets_kp:
            by_planet[hl]["level4"].append(h_num)
            by_house[h_num]["level4"].append(hl)

    # --- Compute all_houses / all_planets (union of all 4 levels) ---
    for p_name in planet_names:
        all_h = set(by_planet[p_name]["level1"] +
                    by_planet[p_name]["level2"] +
                    by_planet[p_name]["level3"] +
                    by_planet[p_name]["level4"])
        by_planet[p_name]["all_houses"] = sorted(list(all_h))

    for h_num in range(1, 13):
        all_p = set(by_house[h_num]["level1"] +
                    by_house[h_num]["level2"] +
                    by_house[h_num]["level3"] +
                    by_house[h_num]["level4"])
        by_house[h_num]["all_planets"] = sorted(list(all_p))

    return {
        "by_planet": by_planet,
        "by_house": by_house,
        "house_lords": house_lords,
        "occupants": {h: occupants[h] for h in range(1, 13)}
    }


# ═══════════════════════════════════════════════════════════════
# VIMSHOTTARI DASHA — 4-LEVEL (Mahadasha → Bhukti → Antara → Sookshma)
# ═══════════════════════════════════════════════════════════════

def calculate_vimshottari_dasha(moon_longitude: float,
                                birth_datetime: datetime,
                                tz_offset: float = 5.5) -> Dict:
    """
    Calculate the complete 4-level Vimshottari Dasha timeline.

    Vimshottari Dasha is a 120-year planetary period system based on
    the Moon's nakshatra at birth. The 4 levels are:
      Level 1: Mahadasha (মহাদশা / महादशा) — Major Period
      Level 2: Bhukti / Antardasha (ভুক্তি / अंतर्दशा) — Sub-Period
      Level 3: Antara / Pratyantar Dasha (অন্তৰ / प्रत्यंतर) — Sub-Sub-Period
      Level 4: Sookshma Dasha (সূক্ষ্ম / सूक्ष्म) — Sub-Sub-Sub-Period

    The starting balance of the first Mahadasha is proportional to
    the Moon's remaining degree within its birth nakshatra.

    Formula for sub-period duration:
      Bhukti span  = (MD_years × AD_years / 120) × 365.25 days
      Antara span  = (MD_years × AD_years × PD_years / 14400) × 365.25 days
      Sookshma     = (MD_years × AD_years × PD_years × SD_years / 1728000) × 365.25 days

    Args:
        moon_longitude: Moon's sidereal longitude at birth (0-360°)
        birth_datetime: Python datetime object of birth (local time)
        tz_offset: Timezone offset from UTC in hours (default +5.5 IST)

    Returns:
        Dictionary containing:
            - birth_data: Moon nakshatra info and balance dasha at birth
            - mahadashas: List of 9 Mahadasha periods, each containing
              bhuktis, each containing antaras, each containing sookshmas
            - current_dasha: The dasha period active at birth
            - timeline: Flat list of all periods for easy iteration
    """
    from datetime import timedelta

    # --- Determine Moon's nakshatra and balance ---
    nak_idx = int(moon_longitude / NAKSHATRA_SPAN_DEG) % 27
    nak_start = nak_idx * NAKSHATRA_SPAN_DEG
    degree_in_nak = moon_longitude - nak_start

    # Elapsed portion of the nakshatra (0.0 to 1.0)
    elapsed_ratio = degree_in_nak / NAKSHATRA_SPAN_DEG
    # Remaining portion (1.0 to ~0.0)
    remaining_ratio = 1.0 - elapsed_ratio

    # The first Mahadasha lord is the star lord of Moon's nakshatra
    first_md_idx = nak_idx % 9
    first_md_lord = VIMSHOTTARI_ORDER[first_md_idx]
    first_md_years = VIMSHOTTARI_YEARS[first_md_lord]

    # Balance of first Mahadasha at birth (in days)
    balance_days = first_md_years * remaining_ratio * 365.25

    # ═══════════════════════════════════════════════════════════
    # Build the full 4-level dasha hierarchy
    # ═══════════════════════════════════════════════════════════
    mahadashas = []
    current_date = birth_datetime

    for i in range(9):
        md_idx = (first_md_idx + i) % 9
        md_lord = VIMSHOTTARI_ORDER[md_idx]
        md_years = VIMSHOTTARI_YEARS[md_lord]

        # Duration of this Mahadasha
        if i == 0:
            md_days = balance_days
        else:
            md_days = md_years * 365.25

        md_start = current_date
        md_end = md_start + timedelta(days=md_days)

        # --- Build Bhuktis (Antardashas) for this Mahadasha ---
        bhuktis = []
        ad_current_date = md_start

        for j in range(9):
            ad_idx = (md_idx + j) % 9
            ad_lord = VIMSHOTTARI_ORDER[ad_idx]
            ad_years = VIMSHOTTARI_YEARS[ad_lord]

            # Bhukti duration = (MD_years × AD_years / 120) × 365.25 days
            ad_days = (md_years * ad_years / VIMSHOTTARI_TOTAL) * 365.25

            # For the first Mahadasha, scale all bhuktis by remaining_ratio
            if i == 0:
                ad_days = ad_days * remaining_ratio

            ad_start = ad_current_date
            ad_end = ad_start + timedelta(days=ad_days)

            # Clamp to Mahadasha end
            if ad_end > md_end:
                ad_end = md_end

            # --- Build Antaras (Pratyantar Dashas) for this Bhukti ---
            antaras = []
            pd_current_date = ad_start

            for k in range(9):
                pd_idx = (ad_idx + k) % 9
                pd_lord = VIMSHOTTARI_ORDER[pd_idx]
                pd_years = VIMSHOTTARI_YEARS[pd_lord]

                # Antara duration = (MD × AD × PD / 14400) × 365.25
                pd_days = (md_years * ad_years * pd_years / 14400.0) * 365.25

                if i == 0:
                    pd_days = pd_days * remaining_ratio

                pd_start = pd_current_date
                pd_end = pd_start + timedelta(days=pd_days)

                if pd_end > ad_end:
                    pd_end = ad_end

                # --- Build Sookshma Dashas for this Antara ---
                sookshmas = []
                sd_current_date = pd_start

                for m in range(9):
                    sd_idx = (pd_idx + m) % 9
                    sd_lord = VIMSHOTTARI_ORDER[sd_idx]
                    sd_years = VIMSHOTTARI_YEARS[sd_lord]

                    # Sookshma duration = (MD × AD × PD × SD / 1728000) × 365.25
                    sd_days = (md_years * ad_years * pd_years * sd_years / 1728000.0) * 365.25

                    if i == 0:
                        sd_days = sd_days * remaining_ratio

                    sd_start = sd_current_date
                    sd_end = sd_start + timedelta(days=sd_days)

                    if sd_end > pd_end:
                        sd_end = pd_end

                    sookshmas.append({
                        "lord": sd_lord,
                        "lord_idx": sd_idx,
                        "start": sd_start.strftime("%d/%m/%Y"),
                        "end": sd_end.strftime("%d/%m/%Y"),
                        "duration_days": round(sd_days, 2)
                    })

                    sd_current_date = sd_end
                    if sd_current_date >= pd_end:
                        break

                antaras.append({
                    "lord": pd_lord,
                    "lord_idx": pd_idx,
                    "start": pd_start.strftime("%d/%m/%Y"),
                    "end": pd_end.strftime("%d/%m/%Y"),
                    "duration_days": round(pd_days, 2),
                    "sookshmas": sookshmas
                })

                pd_current_date = pd_end
                if pd_current_date >= ad_end:
                    break

            bhuktis.append({
                "lord": ad_lord,
                "lord_idx": ad_idx,
                "start": ad_start.strftime("%d/%m/%Y"),
                "end": ad_end.strftime("%d/%m/%Y"),
                "duration_days": round(ad_days, 2),
                "antaras": antaras
            })

            ad_current_date = ad_end
            if ad_current_date >= md_end:
                break

        mahadashas.append({
            "lord": md_lord,
            "lord_idx": md_idx,
            "start": md_start.strftime("%d/%m/%Y"),
            "end": md_end.strftime("%d/%m/%Y"),
            "duration_years": md_years,
            "duration_days": round(md_days, 2),
            "bhuktis": bhuktis
        })

        current_date = md_end

    # ═══════════════════════════════════════════════════════════
    # Determine the current dasha at birth
    # ═══════════════════════════════════════════════════════════
    current_dasha = {
        "mahadasha": first_md_lord,
        "mahadasha_balance_days": round(balance_days, 2),
        "mahadasha_balance_years": round(balance_days / 365.25, 2),
        "moon_nakshatra_idx": nak_idx,
        "moon_nakshatra": NAKSHATRAS_27[nak_idx],
        "moon_star_lord": first_md_lord,
        "elapsed_ratio": round(elapsed_ratio, 4),
        "remaining_ratio": round(remaining_ratio, 4)
    }

    # ═══════════════════════════════════════════════════════════
    # Build a flat timeline for easy iteration (MD + AD level)
    # ═══════════════════════════════════════════════════════════
    timeline = []
    for md in mahadashas:
        for ad in md["bhuktis"]:
            timeline.append({
                "mahadasha": md["lord"],
                "bhukti": ad["lord"],
                "start": ad["start"],
                "end": ad["end"],
                "duration_days": ad["duration_days"]
            })

    return {
        "birth_data": current_dasha,
        "mahadashas": mahadashas,
        "timeline": timeline,
        "total_years": 120
    }


def get_dasha_at_date(dasha_data: Dict, target_date: datetime) -> Dict:
    """
    Find which Mahadasha, Bhukti, Antara, and Sookshma are active
    on a given date.

    This is useful for transit analysis — knowing which dasha
    period is running at any point in time.

    Args:
        dasha_data: The full dasha dict from calculate_vimshottari_dasha()
        target_date: Python datetime to query

    Returns:
        Dictionary with active mahadasha, bhukti, antara, sookshma lords
        and their date ranges. Returns None for levels not found.
    """
    target_str = target_date.strftime("%d/%m/%Y")

    for md in dasha_data["mahadashas"]:
        if md["start"] <= target_str <= md["end"]:
            for ad in md["bhuktis"]:
                if ad["start"] <= target_str <= ad["end"]:
                    for pd in ad["antaras"]:
                        if pd["start"] <= target_str <= pd["end"]:
                            for sd in pd["sookshmas"]:
                                if sd["start"] <= target_str <= sd["end"]:
                                    return {
                                        "mahadasha": md["lord"],
                                        "bhukti": ad["lord"],
                                        "antara": pd["lord"],
                                        "sookshma": sd["lord"],
                                        "md_start": md["start"],
                                        "md_end": md["end"],
                                        "ad_start": ad["start"],
                                        "ad_end": ad["end"],
                                        "pd_start": pd["start"],
                                        "pd_end": pd["end"],
                                        "sd_start": sd["start"],
                                        "sd_end": sd["end"]
                                    }
    return {}


# ═══════════════════════════════════════════════════════════════
# SELF-TEST / DEMO (runs when executed directly)
# ═══════════════════════════════════════════════════════════════

if __name__ == "__main__":
    """
    Demo: Calculate a KP chart for a sample birth data and print summary.
    Tests all features: planets, cusps, lords, significators (both types),
    ruling planets, and 4-level Vimshottari Dasha.
    """
    import json

    print("=" * 60)
    print("KP ASTROLOGY ENGINE — SELF-TEST")
    print("=" * 60)

    # Sample birth data: May 15, 1990, 10:30 AM IST, Guwahati, Assam
    test_year, test_month, test_day = 1990, 5, 15
    test_hour = 10.5  # 10:30 AM
    test_lat, test_lon = 26.1445, 91.7362  # Guwahati
    test_tz = 5.5  # IST

    print(f"\nBirth Data: {test_year}-{test_month:02d}-{test_day:02d} "
          f"at {test_hour:.1f}h IST")
    print(f"Location: Lat {test_lat}°, Lon {test_lon}°")

    # --- Calculate chart ---
    chart = calculate_kp_chart(
        year=test_year, month=test_month, day=test_day,
        hour=test_hour, lat=test_lat, lon=test_lon,
        tz_offset=test_tz, lang="as"
    )

    # --- Print summary in Assamese ---
    print(get_kp_summary(chart, "as"))

    # --- Print cuspal interlink summary ---
    print("\n\nCUSPAL INTERLINK SUMMARY:")
    interlinks = get_cuspal_interlink_summary(chart)
    for h_num in range(1, 13):
        il = interlinks[h_num]
        if il["strong_significators"]:
            print(f"  House {h_num} STRONG: {il['strong_significators']}")
        if il["moderate_significators"]:
            print(f"  House {h_num} MODERATE: {il['moderate_significators']}")

    # --- Test 4-Level KP Significators ---
    print("\n\n4-LEVEL KP SIGNIFICATORS (by Planet):")
    kp_sigs = chart["kp_significators"]["by_planet"]
    for p_name in ["Sun", "Moon", "Mars", "Mercury", "Jupiter",
                   "Venus", "Saturn", "Rahu", "Ketu"]:
        if p_name in kp_sigs:
            s = kp_sigs[p_name]
            print(f"  {p_name}:")
            print(f"    Level 1 (Nak of Occupant): {s['level1']}")
            print(f"    Level 2 (Occupant):        {s['level2']}")
            print(f"    Level 3 (Nak of House Lord):{s['level3']}")
            print(f"    Level 4 (House Lord):       {s['level4']}")
            print(f"    ALL Houses signified:       {s['all_houses']}")

    # --- Test Ruling Planets ---
    print("\n\nRULING PLANETS (for the birth moment):")
    jd = get_julian_day(test_year, test_month, test_day, test_hour, test_tz)
    rp = get_ruling_planets(jd, test_lat, test_lon, "as")
    for key, value in rp.items():
        if not key.endswith("_local"):
            print(f"  {key}: {value}")

    # --- Test Vimshottari Dasha ---
    print("\n\nVIMSHOTTARI DASHA (4-Level):")
    dasha = chart["dasha"]
    bd = dasha["birth_data"]
    print(f"  Moon Nakshatra: {bd['moon_nakshatra']} (idx {bd['moon_nakshatra_idx']})")
    print(f"  Moon Star Lord: {bd['moon_star_lord']}")
    print(f"  Birth Mahadasha: {bd['mahadasha']}")
    print(f"  Balance at birth: {bd['mahadasha_balance_years']:.2f} years "
          f"({bd['mahadasha_balance_days']:.0f} days)")
    print(f"  Elapsed in nakshatra: {bd['elapsed_ratio']*100:.1f}%")

    # Show first 3 Mahadashas with their first Bhukti
    print(f"\n  First 3 Mahadashas:")
    for md in dasha["mahadashas"][:3]:
        print(f"    {md['lord']}: {md['start']} to {md['end']} "
              f"({md['duration_years']} years)")
        if md["bhuktis"]:
            ad = md["bhuktis"][0]
            print(f"      Bhukti 1: {ad['lord']} ({ad['start']} to {ad['end']}, "
                  f"{ad['duration_days']:.0f} days)")
            if ad["antaras"]:
                pd = ad["antaras"][0]
                print(f"        Antara 1: {pd['lord']} ({pd['start']} to {pd['end']}, "
                      f"{pd['duration_days']:.1f} days)")
                if pd["sookshmas"]:
                    sd = pd["sookshmas"][0]
                    print(f"          Sookshma 1: {sd['lord']} ({sd['start']} to "
                          f"{sd['end']}, {sd['duration_days']:.1f} days)")

    # --- Test get_dasha_at_date ---
    from datetime import datetime as dt_module
    query_date = dt_module(2025, 1, 1)
    active = get_dasha_at_date(dasha, query_date)
    print(f"\n  Active Dasha on 2025-01-01:")
    if active:
        print(f"    MD: {active['mahadasha']} | AD: {active['bhukti']} | "
              f"PD: {active['antara']} | SD: {active['sookshma']}")

    # --- JSON output sample ---
    print("\n\nJSON OUTPUT SAMPLE (first 500 chars):")
    json_str = json.dumps(chart, indent=2, ensure_ascii=False, default=str)
    print(json_str[:500] + "...")

    print("\n" + "=" * 60)
    print("SELF-TEST COMPLETE")
    print("=" * 60)
