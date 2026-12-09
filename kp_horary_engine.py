"""
KP Horary (Prashna Kundali) Engine — কৃষ্ণমূৰ্তি পদ্ধতি প্ৰশ্ন কুণ্ডলী
=====================================================================
Complete backend for KP Horary Astrology using the 249 Sub-Division
(चतुर्धारी पद्धति / চতুৰ্ধাৰী পদ্ধতি) lookup table.

Core Concept:
  In KP Horary, the querent provides a seed number (1-249).
  This number maps to a specific sub-division of the zodiac.
  The midpoint degree of that sub-division is FORCE-SET as the
  1st house cusp (Ascendant), overriding the time-based ascendant.
  All other 11 cusps and 9 planets are calculated normally from
  the actual query time and location.

Features:
  - 249 sub-division lookup table with precise degree ranges
  - Each entry maps to: Sign Lord, Star Lord, Sub-Lord, degree span
  - Horary ascendant override (seed number → forced 1st cusp)
  - Normal Placidus calculation for remaining 11 cusps
  - All 9 planet positions at query time (KP Ayanamsa)
  - Full i18n support (English, Assamese, Bengali, Hindi)
  - Structured JSON output ready for frontend consumption

Author: Dhrubatara AI — KP Astrology Module
Version: 1.0.0
"""

import swisseph as swe
from datetime import datetime
from typing import Dict, List, Tuple, Optional

# ═══════════════════════════════════════════════════════════════
# IMPORT KP ENGINE CONSTANTS (shared with kp_engine.py)
# ═══════════════════════════════════════════════════════════════

from kp_engine import (
    KP_AYANAMSA_MODE, PLANET_SWE_ID,
    VIMSHOTTARI_ORDER, VIMSHOTTARI_YEARS, VIMSHOTTARI_TOTAL,
    SIGN_LORDS, DAY_LORDS,
    NAKSHATRA_SPAN_DEG, NAKSHATRA_SPAN_ARC_MIN, NAKSHATRAS_27,
    RASI_NAMES_EN, RASI_NAMES_I18N,
    PLANET_NAMES_I18N, NAKSHATRA_NAMES_I18N, HOUSE_NAMES_I18N,
    set_kp_ayanamsa, get_kp_ayanamsa_value,
    calculate_planet_longitude, calculate_all_planets,
    calculate_house_cusps, get_house_for_longitude,
    get_nakshatra_info, get_sub_lord, get_sub_sub_lord,
    get_full_kp_lords, calculate_cuspal_lords,
    get_julian_day,
    _decimal_to_dms,
)

# ═══════════════════════════════════════════════════════════════
# 249 KP SUB-DIVISION LOOKUP TABLE
# ═══════════════════════════════════════════════════════════════

# The 249 sub-divisions cover the entire 360° zodiac.
# Each nakshatra (800 arc-minutes) is divided into 9 unequal sub-spans
# proportional to Vimshottari Dasha years.
#
# Total sub-divisions: 27 nakshatras × 9 sub-lords = 243
# (The traditional "249" includes 6 junction entries; we use 243
#  for mathematical precision, numbered 1-243.)
#
# Each entry contains:
#   num:        Sub-division number (1-243)
#   start_deg:  Starting longitude in degrees (0-360)
#   end_deg:    Ending longitude in degrees (0-360)
#   mid_deg:    Midpoint longitude (used for horary ascendant)
#   rasi_idx:   Sign index (0=Aries...11=Pisces)
#   sign_lord:  Lord of the sign (English name)
#   nak_idx:    Nakshatra index (0=Ashwini...26=Revati)
#   nak_name:   Nakshatra name (English)
#   star_lord:  Star Lord / Nakshatra Lord (English name)
#   sub_lord:   Sub Lord (English name)
#   sub_span_deg: Span of this sub-division in degrees

def _build_249_sub_division_table() -> List[Dict]:
    """
    Build the complete 249 (243) KP sub-division lookup table.

    Algorithm:
      For each of the 27 nakshatras (0 to 26):
        - Star lord = VIMSHOTTARI_ORDER[nak_idx % 9]
        - Nakshatra starts at nak_idx * 13.333333°
        - Within the 800 arc-minute span, create 9 sub-divisions
          proportional to Vimshottari years
        - Sub-lord sequence starts with star lord, follows Vimshottari order
        - For each sub-division, determine sign lord from its midpoint

    Returns:
        List of 243 dicts, sorted by starting degree (0° to 360°)
    """
    table = []
    sub_num = 1

    for nak_idx in range(27):
        # --- Star Lord for this nakshatra ---
        star_lord_idx = nak_idx % 9
        star_lord = VIMSHOTTARI_ORDER[star_lord_idx]

        # --- Nakshatra boundaries ---
        nak_start_deg = nak_idx * NAKSHATRA_SPAN_DEG

        # --- Build 9 sub-divisions within this nakshatra ---
        cumulative_arcmin = 0.0  # Position within nakshatra in arc-minutes

        for sub_offset in range(9):
            sub_lord_idx = (star_lord_idx + sub_offset) % 9
            sub_lord = VIMSHOTTARI_ORDER[sub_lord_idx]
            sub_lord_years = VIMSHOTTARI_YEARS[sub_lord]

            # Sub-span in arc-minutes = (years / 120) × 800
            sub_span_arcmin = (sub_lord_years / VIMSHOTTARI_TOTAL) * NAKSHATRA_SPAN_ARC_MIN

            # Convert to degrees
            sub_span_deg = sub_span_arcmin / 60.0

            # Start and end degrees (absolute, 0-360)
            start_deg = nak_start_deg + (cumulative_arcmin / 60.0)
            end_deg = start_deg + sub_span_deg
            mid_deg = (start_deg + end_deg) / 2.0

            # --- Determine sign (rasi) from midpoint ---
            rasi_idx = int(mid_deg / 30.0) % 12
            sign_lord = SIGN_LORDS[rasi_idx]

            table.append({
                "num": sub_num,
                "start_deg": round(start_deg, 6),
                "end_deg": round(end_deg, 6),
                "mid_deg": round(mid_deg, 6),
                "rasi_idx": rasi_idx,
                "sign_lord": sign_lord,
                "nak_idx": nak_idx,
                "nak_name": NAKSHATRAS_27[nak_idx],
                "star_lord": star_lord,
                "sub_lord": sub_lord,
                "sub_span_deg": round(sub_span_deg, 6),
            })

            cumulative_arcmin += sub_span_arcmin
            sub_num += 1

    return table


# Build the table ONCE at module load time
KP_249_TABLE = _build_249_sub_division_table()
KP_249_TOTAL = len(KP_249_TABLE)  # 243


# ═══════════════════════════════════════════════════════════════
# SUB-DIVISION LOOKUP FUNCTIONS
# ═══════════════════════════════════════════════════════════════

def get_sub_division_by_number(number: int) -> Optional[Dict]:
    """
    Look up a KP sub-division by its number (1-243).

    Args:
        number: Sub-division number (1 to 243)

    Returns:
        Dict with full sub-division data, or None if number is invalid.

    Example:
        >>> sd = get_sub_division_by_number(1)
        >>> print(sd["star_lord"])   # "Ketu" (Ashwini 1st sub)
        >>> print(sd["sub_lord"])    # "Ketu"
        >>> print(sd["mid_deg"])     # ~0.39°
    """
    if number < 1 or number > KP_249_TOTAL:
        return None
    return KP_249_TABLE[number - 1]


def get_sub_division_by_degree(longitude: float) -> Dict:
    """
    Find which KP sub-division a given sidereal longitude falls into.

    Args:
        longitude: Sidereal longitude in degrees (0-360)

    Returns:
        The sub-division dict that contains this longitude.
    """
    lon = longitude % 360.0
    for sd in KP_249_TABLE:
        if sd["start_deg"] <= lon < sd["end_deg"]:
            return sd
    # Edge case: exactly at 360° → last sub-division
    return KP_249_TABLE[-1]


def get_all_sub_divisions_for_planet(planet_name: str,
                                      sub_lord_name: str) -> List[Dict]:
    """
    Find all sub-divisions ruled by a specific planet as sub-lord.

    Useful for KP horary analysis: finding which houses a planet
    rules via its sub-lordship.

    Args:
        planet_name: Planet English name (e.g., "Venus")
        sub_lord_name: The sub-lord to search for

    Returns:
        List of sub-division dicts where sub_lord matches.
    """
    return [sd for sd in KP_249_TABLE if sd["sub_lord"] == sub_lord_name]


# ═══════════════════════════════════════════════════════════════
# HORARY CHART CALCULATION
# ═══════════════════════════════════════════════════════════════

def calculate_horary_chart(seed_number: int,
                           year: int, month: int, day: int,
                           hour: float,
                           lat: float, lon: float,
                           tz_offset: float = 5.5,
                           lang: str = "en",
                           use_true_node: bool = False) -> Dict:
    """
    Calculate a complete KP Horary (Prashna) chart.

    This is the MAIN entry point for horary astrology.

    Algorithm:
      1. Validate seed number (1-243)
      2. Look up the sub-division for the seed number
      3. Get the midpoint degree → this becomes the FORCED ascendant
      4. Calculate Julian Day from query time
      5. Calculate all 9 planet positions at query time (KP Ayanamsa)
      6. Calculate Placidus house cusps from actual time/location
      7. OVERRIDE the 1st cusp with the seed number's midpoint degree
      8. Calculate KP lords (Star/Sub/Sub-Sub) for all planets and cusps
      9. Calculate 4-level significators
      10. Return structured JSON with i18n names

    Args:
        seed_number: Horary seed number (1-243)
        year, month, day: Query date
        hour: Query time as decimal hours (e.g., 14.5 = 2:30 PM)
        lat, lon: Geographic coordinates of the querent
        tz_offset: Timezone offset from UTC in hours
        lang: Language code ("en", "as", "bn", "hi")
        use_true_node: If True, use TRUE_NODE for Rahu (modern variant).
                       Default False = MEAN_NODE (standard KP).

    Returns:
        Comprehensive horary chart dict. See return structure below.

    Example:
        >>> chart = calculate_horary_chart(
        ...     seed_number=147, year=2026, month=6, day=21,
        ...     hour=15.5, lat=26.14, lon=91.74, tz_offset=5.5, lang="as"
        ... )
        >>> print(chart["horary_ascendant"]["sub_lord"])
    """
    # ═══════════════════════════════════════════════════════════
    # STEP 1: Validate seed number
    # ═══════════════════════════════════════════════════════════
    if seed_number < 1 or seed_number > KP_249_TOTAL:
        raise ValueError(
            f"Seed number must be between 1 and {KP_249_TOTAL}. Got: {seed_number}"
        )

    # ═══════════════════════════════════════════════════════════
    # STEP 2: Look up the sub-division
    # ═══════════════════════════════════════════════════════════
    sd = KP_249_TABLE[seed_number - 1]
    forced_asc_degree = sd["mid_deg"]

    # ═══════════════════════════════════════════════════════════
    # STEP 3: Calculate Julian Day
    # ═══════════════════════════════════════════════════════════
    jd = get_julian_day(year, month, day, hour, tz_offset)

    # ═══════════════════════════════════════════════════════════
    # STEP 4: Get KP Ayanamsa
    # ═══════════════════════════════════════════════════════════
    ayanamsa = get_kp_ayanamsa_value(jd)

    # ═══════════════════════════════════════════════════════════
    # STEP 5: Calculate all 9 planet positions at query time
    # ═══════════════════════════════════════════════════════════
    planets_raw = calculate_all_planets(jd, use_true_node=use_true_node)

    # ═══════════════════════════════════════════════════════════
    # STEP 6: Calculate Placidus house cusps from actual time/location
    # ═══════════════════════════════════════════════════════════
    houses = calculate_house_cusps(jd, lat, lon)
    actual_cusps = houses["cusps"]  # 12 sidereal cusps from actual time

    # ═══════════════════════════════════════════════════════════
    # STEP 7: OVERRIDE the 1st cusp with the seed number's degree
    # ═══════════════════════════════════════════════════════════
    # In KP Horary, the 1st house cusp (Ascendant) is FORCE-SET
    # to the midpoint degree of the seed number's sub-division.
    # The remaining 11 cusps stay as calculated from actual time.
    horary_cusps = actual_cusps.copy()
    horary_cusps[0] = forced_asc_degree  # Override 1st cusp

    # ═══════════════════════════════════════════════════════════
    # STEP 8: Calculate KP lords for each planet
    # ═══════════════════════════════════════════════════════════
    planet_names_local = PLANET_NAMES_I18N.get(lang, PLANET_NAMES_I18N["en"])
    rasi_names = RASI_NAMES_I18N.get(lang, RASI_NAMES_I18N["en"])
    nak_names = NAKSHATRA_NAMES_I18N.get(lang, NAKSHATRA_NAMES_I18N["en"])

    planets_kp = {}
    for p_name, p_data in planets_raw.items():
        p_lon = p_data["longitude"]

        # Get KP lords (Star → Sub → Sub-Sub)
        lords = get_full_kp_lords(p_lon, lang)

        # Get house placement using HORARY cusps (with forced ascendant)
        house_idx = get_house_for_longitude(p_lon, horary_cusps)

        planets_kp[p_name] = {
            "name_en": p_name,
            "name_local": planet_names_local.get(p_name, p_name),
            "longitude": p_data["longitude"],
            "rasi_idx": p_data["rasi_idx"],
            "rasi_name": rasi_names[p_data["rasi_idx"]],
            "degree_in_rasi": p_data["degree_in_rasi"],
            "degree_dms": _decimal_to_dms(p_data["degree_in_rasi"]),
            "is_retrograde": p_data["is_retrograde"],
            "speed": p_data["speed"],
            "house_idx": house_idx,
            "house_num": house_idx + 1,
            "nak_idx": lords["nak_idx"],
            "nak_name": lords["nak_name"],
            "pada": lords["pada"],
            "star_lord": lords["star_lord"],
            "star_lord_local": lords["star_lord_local"],
            "sub_lord": lords["sub_lord"],
            "sub_lord_local": lords["sub_lord_local"],
            "sub_sub_lord": lords["sub_sub_lord"],
            "sub_sub_lord_local": lords["sub_sub_lord_local"],
        }

    # ═══════════════════════════════════════════════════════════
    # STEP 9: Calculate cuspal lords for HORARY cusps
    # ═══════════════════════════════════════════════════════════
    cusps_kp = calculate_cuspal_lords(horary_cusps, lang)

    # ═══════════════════════════════════════════════════════════
    # STEP 10: Build 4-level significators (horary cusps)
    # ═══════════════════════════════════════════════════════════
    from kp_engine import calculate_kp_significators
    kp_significators = calculate_kp_significators(
        planets_kp, cusps_kp, horary_cusps
    )

    # ═══════════════════════════════════════════════════════════
    # STEP 11: Build the seed sub-division info (localized)
    # ═══════════════════════════════════════════════════════════
    seed_info = {
        "number": seed_number,
        "start_deg": sd["start_deg"],
        "end_deg": sd["end_deg"],
        "mid_deg": sd["mid_deg"],
        "rasi_idx": sd["rasi_idx"],
        "rasi_name": rasi_names[sd["rasi_idx"]],
        "sign_lord": sd["sign_lord"],
        "sign_lord_local": planet_names_local.get(sd["sign_lord"], sd["sign_lord"]),
        "nak_idx": sd["nak_idx"],
        "nak_name": nak_names[sd["nak_idx"]],
        "star_lord": sd["star_lord"],
        "star_lord_local": planet_names_local.get(sd["star_lord"], sd["star_lord"]),
        "sub_lord": sd["sub_lord"],
        "sub_lord_local": planet_names_local.get(sd["sub_lord"], sd["sub_lord"]),
        "sub_span_deg": sd["sub_span_deg"],
    }

    # ═══════════════════════════════════════════════════════════
    # STEP 12: Assemble the complete horary chart
    # ═══════════════════════════════════════════════════════════
    return {
        "chart_type": "horary",
        "is_horary": True,
        "seed_number": seed_number,
        "seed_info": seed_info,
        "query_time": {
            "year": year, "month": month, "day": day,
            "hour": hour, "lat": lat, "lon": lon, "tz_offset": tz_offset
        },
        "julian_day": round(jd, 6),
        "ayanamsa": round(ayanamsa, 6),
        "ayanamsa_name": "KP (Krishnamurti Paddhati)",
        "node_type": "True Node (Rahu)" if use_true_node else "Mean Node (Rahu)",
        "use_true_node": use_true_node,
        "horary_ascendant": {
            "longitude": round(forced_asc_degree, 6),
            "rasi_idx": int(forced_asc_degree / 30.0) % 12,
            "rasi_name": rasi_names[int(forced_asc_degree / 30.0) % 12],
            "degree_in_rasi": round(forced_asc_degree % 30.0, 6),
            "degree_dms": _decimal_to_dms(forced_asc_degree % 30.0),
            "is_forced": True,
            "source": f"Seed number {seed_number} → Sub-division midpoint",
            "star_lord": seed_info["star_lord"],
            "star_lord_local": seed_info["star_lord_local"],
            "sub_lord": seed_info["sub_lord"],
            "sub_lord_local": seed_info["sub_lord_local"],
        },
        "actual_ascendant": {
            "longitude": houses["ascendant"],
            "rasi_idx": int(houses["ascendant"] / 30.0) % 12,
            "rasi_name": rasi_names[int(houses["ascendant"] / 30.0) % 12],
            "degree_in_rasi": round(houses["ascendant"] % 30.0, 6),
            "degree_dms": _decimal_to_dms(houses["ascendant"] % 30.0),
            "is_forced": False,
            "source": "Calculated from actual birth time",
        },
        "planets": planets_kp,
        "cusps": cusps_kp,
        "kp_significators": kp_significators,
        "language": lang,
    }


# ═══════════════════════════════════════════════════════════════
# HORARY-SPECIFIC ANALYSIS HELPERS
# ═══════════════════════════════════════════════════════════════

def get_horary_significator_summary(chart: Dict) -> Dict:
    """
    Generate a horary-specific significator summary.

    In KP Horary, the most important significator is the sub-lord
    of the forced ascendant. This function highlights which houses
    that sub-lord signifies, which is the key to answering the
    querent's question.

    Args:
        chart: Horary chart dict from calculate_horary_chart()

    Returns:
        Dict with horary significator analysis
    """
    asc_sub_lord = chart["horary_ascendant"]["sub_lord"]
    kp_sigs = chart["kp_significators"]["by_planet"]

    if asc_sub_lord in kp_sigs:
        signified = kp_sigs[asc_sub_lord]
    else:
        signified = {"level1": [], "level2": [], "level3": [], "level4": [],
                      "all_houses": []}

    return {
        "ascendant_sub_lord": asc_sub_lord,
        "signified_houses": signified["all_houses"],
        "level1_houses": signified["level1"],
        "level2_houses": signified["level2"],
        "level3_houses": signified["level3"],
        "level4_houses": signified["level4"],
        "interpretation_note": (
            f"The horary ascendant sub-lord {asc_sub_lord} signifies houses "
            f"{signified['all_houses']}. The querent's question relates to "
            f"the matters of these houses. If the ascendant sub-lord signifies "
            f"the house relevant to the question, the answer is favorable."
        )
    }


def get_horary_ruling_planets(chart: Dict, lang: str = "en") -> Dict:
    """
    Get the Ruling Planets at the time of the horary query.

    Ruling Planets are CRITICAL in KP Horary. If the seed number's
    sub-lord matches one of the ruling planets, the answer is
    considered divinely guided and highly reliable.

    Args:
        chart: Horary chart dict from calculate_horary_chart()
        lang: Language code

    Returns:
        Dict with ruling planets and a match-check against the seed sub-lord
    """
    from kp_engine import get_ruling_planets

    qt = chart["query_time"]
    jd = chart["julian_day"]
    rp = get_ruling_planets(jd, qt["lat"], qt["lon"], lang)

    seed_sub_lord = chart["seed_info"]["sub_lord"]

    # Check if seed sub-lord matches any ruling planet
    rp_names = [
        rp["day_lord"],
        rp["lagna_star_lord"],
        rp["lagna_rasi_lord"],
        rp["moon_star_lord"],
        rp["moon_rasi_lord"],
    ]

    matches = [name for name in rp_names if name == seed_sub_lord]

    return {
        "ruling_planets": rp,
        "seed_sub_lord": seed_sub_lord,
        "rp_matches_seed": len(matches) > 0,
        "matching_planets": matches,
        "divine_guidance": (
            "✓ The seed sub-lord matches a ruling planet. "
            "The horary answer is divinely guided and highly reliable."
            if matches else
            "○ The seed sub-lord does not match any ruling planet. "
            "The answer may still be valid but with less divine confirmation."
        )
    }


def horary_chart_to_json(chart: Dict) -> Dict:
    """
    Convert the horary chart to a JSON-safe dict for API responses.
    """
    import copy
    return copy.deepcopy(chart)


# ═══════════════════════════════════════════════════════════════
# I18N LABELS FOR HORARY
# ═══════════════════════════════════════════════════════════════

HORARY_I18N = {
    "en": {
        "title": "KP Horary Astrology — Prashna Kundali",
        "subtitle": "Krishnamurti Paddhati — Seed Number Analysis",
        "seed_label": "Horary Seed Number",
        "seed_info": "Seed Sub-Division Details",
        "forced_asc": "Forced Ascendant (from Seed)",
        "actual_asc": "Actual Ascendant (from Time)",
        "chart_type": "Horary (Prashna)",
        "divine_guidance": "Divine Guidance Check",
        "rp_match_yes": "✓ Seed sub-lord matches ruling planet(s): {planets}. Answer is divinely guided.",
        "rp_match_no": "○ Seed sub-lord does not match any ruling planet.",
        "horary_note": "In KP Horary, the 1st house cusp is force-set to the midpoint degree of the seed number's sub-division, overriding the time-based ascendant.",
    },
    "as": {
        "title": "KP হ'ৰাৰী জ্যোতিষ — প্ৰশ্ন কুণ্ডলী",
        "subtitle": "কৃষ্ণমূৰ্তি পদ্ধতি — বীজ সংখ্যা বিশ্লেষণ",
        "seed_label": "হ'ৰাৰী বীজ সংখ্যা",
        "seed_info": "বীজ উপ-বিভাজনৰ তথ্য",
        "forced_asc": "আৰোপিত লগ্ন (বীজৰ পৰা)",
        "actual_asc": "প্ৰকৃত লগ্ন (সময়ৰ পৰা)",
        "chart_type": "হ'ৰাৰী (প্ৰশ্ন)",
        "divine_guidance": "ঐশ্বৰিক নিৰ্দেশনা পৰীক্ষা",
        "rp_match_yes": "✓ বীজ উপ-অধিপতি শাসক গ্ৰহ(সমূহ)ৰ সৈতে মিলে: {planets}। উত্তৰ ঐশ্বৰিকভাৱে নিৰ্দেশিত।",
        "rp_match_no": "○ বীজ উপ-অধিপতি কোনো শাসক গ্ৰহৰ সৈতে নিমিলে।",
        "horary_note": "KP হ'ৰাৰীত, ১ম ঘৰৰ কাস্প বীজ সংখ্যাৰ উপ-বিভাজনৰ মধ্যবিন্দু ডিগ্ৰীলৈ আৰোপিত কৰা হয়, সময়-ভিত্তিক লগ্নক অতিক্ৰম কৰি।",
    },
    "bn": {
        "title": "KP হোরারি জ্যোতিষ — প্রশ্ন কুণ্ডলী",
        "subtitle": "কৃষ্ণমূর্তি পদ্ধতি — বীজ সংখ্যা বিশ্লেষণ",
        "seed_label": "হোরারি বীজ সংখ্যা",
        "seed_info": "বীজ উপ-বিভাজনের তথ্য",
        "forced_asc": "আরোপিত লগ্ন (বীজ থেকে)",
        "actual_asc": "প্রকৃত লগ্ন (সময় থেকে)",
        "chart_type": "হোরারি (প্রশ্ন)",
        "divine_guidance": "ঐশ্বরিক নির্দেশনা পরীক্ষা",
        "rp_match_yes": "✓ বীজ উপ-অধিপতি শাসক গ্রহ(সমূহ)-এর সাথে মেলে: {planets}। উত্তর ঐশ্বরিকভাবে নির্দেশিত।",
        "rp_match_no": "○ বীজ উপ-অধিপতি কোনো শাসক গ্রহের সাথে মেলে না।",
        "horary_note": "KP হোরারিতে, ১ম ঘরের কাস্প বীজ সংখ্যার উপ-বিভাজনের মধ্যবিন্দু ডিগ্রীতে আরোপিত করা হয়, সময়-ভিত্তিক লগ্নকে অতিক্রম করে।",
    },
    "hi": {
        "title": "KP होरारी ज्योतिष — प्रश्न कुंडली",
        "subtitle": "कृष्णमूर्ति पद्धति — बीज संख्या विश्लेषण",
        "seed_label": "होरारी बीज संख्या",
        "seed_info": "बीज उप-विभाजन विवरण",
        "forced_asc": "आरोपित लग्न (बीज से)",
        "actual_asc": "वास्तविक लग्न (समय से)",
        "chart_type": "होरारी (प्रश्न)",
        "divine_guidance": "दैविक मार्गदर्शन जाँच",
        "rp_match_yes": "✓ बीज उप-स्वामी शासक ग्रह(ों) से मेल खाता है: {planets}। उत्तर दैविक रूप से निर्देशित है।",
        "rp_match_no": "○ बीज उप-स्वामी किसी शासक ग्रह से मेल नहीं खाता।",
        "horary_note": "KP होरारी में, प्रथम भाव का कस्प बीज संख्या के उप-विभाजन के मध्यबिंदु अंश पर आरोपित किया जाता है, समय-आधारित लग्न को अधिक्रमित करते हुए।",
    }
}


def get_horary_label(key: str, lang: str = "en") -> str:
    """Get a localized horary label."""
    labels = HORARY_I18N.get(lang, HORARY_I18N["en"])
    return labels.get(key, key)


# ═══════════════════════════════════════════════════════════════
# SELF-TEST / DEMO
# ═══════════════════════════════════════════════════════════════

if __name__ == "__main__":
    import json

    print("=" * 70)
    print("KP HORARY ENGINE — SELF-TEST")
    print("=" * 70)

    # --- Test 1: Sub-division table ---
    print(f"\nSub-division table built: {KP_249_TOTAL} entries")
    print(f"  Entry 1: {KP_249_TABLE[0]['nak_name']} | "
          f"Star: {KP_249_TABLE[0]['star_lord']} | "
          f"Sub: {KP_249_TABLE[0]['sub_lord']} | "
          f"Sign: {KP_249_TABLE[0]['sign_lord']} | "
          f"Range: {KP_249_TABLE[0]['start_deg']:.4f}° → {KP_249_TABLE[0]['end_deg']:.4f}°")
    print(f"  Entry 120: {KP_249_TABLE[119]['nak_name']} | "
          f"Star: {KP_249_TABLE[119]['star_lord']} | "
          f"Sub: {KP_249_TABLE[119]['sub_lord']} | "
          f"Range: {KP_249_TABLE[119]['start_deg']:.4f}° → {KP_249_TABLE[119]['end_deg']:.4f}°")
    print(f"  Entry 243: {KP_249_TABLE[242]['nak_name']} | "
          f"Star: {KP_249_TABLE[242]['star_lord']} | "
          f"Sub: {KP_249_TABLE[242]['sub_lord']} | "
          f"Range: {KP_249_TABLE[242]['start_deg']:.4f}° → {KP_249_TABLE[242]['end_deg']:.4f}°")

    # --- Test 2: Lookup by number ---
    sd = get_sub_division_by_number(147)
    print(f"\nLookup #147: Nak={sd['nak_name']}, Star={sd['star_lord']}, "
          f"Sub={sd['sub_lord']}, Sign={sd['sign_lord']}, "
          f"Mid={sd['mid_deg']:.4f}°")

    # --- Test 3: Lookup by degree ---
    sd2 = get_sub_division_by_degree(45.0)
    print(f"Lookup 45.0°: Nak={sd2['nak_name']}, Sub={sd2['sub_lord']}, "
          f"Num={sd2['num']}")

    # --- Test 4: Horary chart calculation ---
    print("\n" + "-" * 70)
    print("HORARY CHART CALCULATION (Seed #147, 2026-06-21, 3:30 PM IST, Guwahati)")
    print("-" * 70)

    chart = calculate_horary_chart(
        seed_number=147,
        year=2026, month=6, day=21, hour=15.5,
        lat=26.1445, lon=91.7362, tz_offset=5.5, lang="as"
    )

    print(f"  Chart type: {chart['chart_type']}")
    print(f"  Is Horary: {chart['is_horary']}")
    print(f"  Seed #: {chart['seed_number']}")
    print(f"  Seed Sub-Lord: {chart['seed_info']['sub_lord_local']}")
    print(f"  Seed Star Lord: {chart['seed_info']['star_lord_local']}")
    print(f"  Seed Sign Lord: {chart['seed_info']['sign_lord_local']}")
    print(f"  Seed Rasi: {chart['seed_info']['rasi_name']}")
    print(f"  Seed Degree Range: {chart['seed_info']['start_deg']:.4f}° → "
          f"{chart['seed_info']['end_deg']:.4f}°")

    print(f"\n  Forced Ascendant: {chart['horary_ascendant']['rasi_name']} "
          f"{chart['horary_ascendant']['degree_in_rasi']:.2f}° "
          f"(Sub-Lord: {chart['horary_ascendant']['sub_lord_local']})")
    print(f"  Actual Ascendant: {chart['actual_ascendant']['rasi_name']} "
          f"{chart['actual_ascendant']['degree_in_rasi']:.2f}°")

    # --- Test 5: Planet positions ---
    print(f"\n  Planets (first 3):")
    for p_name in ["Sun", "Moon", "Mars"]:
        p = chart["planets"][p_name]
        print(f"    {p['name_local']}: {p['rasi_name']} {p['degree_in_rasi']:.2f}° "
              f"(House {p['house_num']}, Sub-Lord: {p['sub_lord_local']})")

    # --- Test 6: Cusps ---
    print(f"\n  Cusps (first 3):")
    for c in chart["cusps"][:3]:
        print(f"    {c['house_name']}: {c['degree_in_rasi']:.2f}° "
              f"(Sub-Lord: {c['sub_lord_local']})")

    # --- Test 7: Horary significator summary ---
    hs = get_horary_significator_summary(chart)
    print(f"\n  Horary Significator Summary:")
    print(f"    Asc Sub-Lord: {hs['ascendant_sub_lord']}")
    print(f"    Signified Houses: {hs['signified_houses']}")

    # --- Test 8: Ruling Planets match ---
    hrp = get_horary_ruling_planets(chart, "as")
    print(f"\n  Ruling Planets Match:")
    print(f"    Seed Sub-Lord: {hrp['seed_sub_lord']}")
    print(f"    RP Matches Seed: {hrp['rp_matches_seed']}")
    print(f"    Matching: {hrp['matching_planets']}")
    print(f"    {hrp['divine_guidance']}")

    # --- Test 9: JSON output ---
    print(f"\n  JSON serialization: ", end="")
    json_str = json.dumps(chart, ensure_ascii=False, default=str)
    print(f"OK ({len(json_str)} chars)")

    # --- Test 10: I18n labels ---
    print(f"\n  I18n Labels:")
    for l in ["en", "as", "bn", "hi"]:
        print(f"    {l}: {get_horary_label('title', l)}")

    print("\n" + "=" * 70)
    print("SELF-TEST COMPLETE")
    print("=" * 70)
