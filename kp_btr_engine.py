"""
KP Birth Time Rectification (BTR) Engine — কৃষ্ণমূৰ্তি পদ্ধতি BTR
================================================================
Rectifies approximate birth time using KP Ruling Planets (RP) methodology.

Core Principle:
  At the moment of rectification, the 5 Ruling Planets (RP) represent
  divine guidance. The CORRECT birth time is the one where the birth
  chart's Ascendant Sub-Lord and/or Moon Sub-Lord align with the
  current RP set — either by being one of the RP planets themselves,
  or by being in the nakshatra (star) of an RP planet.

Algorithm:
  1. Calculate RP at rectification time (Day Lord, Moon Sign Lord,
     Moon Star Lord, Asc Sign Lord, Asc Star Lord)
  2. Scan ±30 minutes around proposed birth time in 10-second steps
  3. For each step, recalculate birth chart and check alignment:
     - Birth Asc Sub-Lord ∈ RP set? (+2 points)
     - Birth Moon Sub-Lord ∈ RP set? (+2 points)
     - Birth Asc Star Lord ∈ RP set? (+1 point)
     - Birth Moon Star Lord ∈ RP set? (+1 point)
     - Birth Asc in nakshatra of RP planet? (+1 point)
     - Birth Moon in nakshatra of RP planet? (+1 point)
  4. Return top 3 times ranked by match score, with confidence %

Author: Dhrubatara AI — KP Astrology Module
Version: 1.0.0
"""

import swisseph as swe
from datetime import datetime, timedelta
from typing import Dict, List, Tuple, Optional

# ═══════════════════════════════════════════════════════════════
# IMPORT KP ENGINE CONSTANTS & FUNCTIONS
# ═══════════════════════════════════════════════════════════════

from kp_engine import (
    KP_AYANAMSA_MODE, PLANET_SWE_ID,
    VIMSHOTTARI_ORDER, VIMSHOTTARI_YEARS, VIMSHOTTARI_TOTAL,
    SIGN_LORDS, DAY_LORDS,
    NAKSHATRA_SPAN_DEG, NAKSHATRAS_27,
    RASI_NAMES_EN, RASI_NAMES_I18N,
    PLANET_NAMES_I18N, NAKSHATRA_NAMES_I18N, HOUSE_NAMES_I18N,
    set_kp_ayanamsa, get_kp_ayanamsa_value,
    calculate_planet_longitude, calculate_all_planets,
    calculate_house_cusps, get_house_for_longitude,
    get_nakshatra_info, get_sub_lord, get_sub_sub_lord,
    get_full_kp_lords, calculate_cuspal_lords,
    get_julian_day, get_ruling_planets,
    calculate_kp_chart,
)

# ═══════════════════════════════════════════════════════════════
# BTR CONSTANTS
# ═══════════════════════════════════════════════════════════════

# Scan parameters
SCAN_RANGE_MINUTES = 30       # ±30 minutes around proposed time
SCAN_STEP_SECONDS = 10        # 10-second intervals
# Total iterations: (30 × 60 / 10) × 2 + 1 = 361

# RP set size (5 ruling planets)
RP_COUNT = 5

# Match scoring weights
SCORE_ASC_SUB_LORD_IS_RP = 3       # Asc Sub-Lord IS an RP planet (strongest)
SCORE_MOON_SUB_LORD_IS_RP = 3      # Moon Sub-Lord IS an RP planet (strongest)
SCORE_ASC_STAR_LORD_IS_RP = 2      # Asc Star Lord IS an RP planet
SCORE_MOON_STAR_LORD_IS_RP = 2     # Moon Star Lord IS an RP planet
SCORE_ASC_IN_NAK_OF_RP = 1         # Asc is in nakshatra of an RP planet
SCORE_MOON_IN_NAK_OF_RP = 1        # Moon is in nakshatra of an RP planet
SCORE_ASC_SUB_IN_NAK_OF_RP = 1     # Asc Sub-Lord's star lord is an RP
SCORE_MOON_SUB_IN_NAK_OF_RP = 1    # Moon Sub-Lord's star lord is an RP

MAX_SCORE = (
    SCORE_ASC_SUB_LORD_IS_RP + SCORE_MOON_SUB_LORD_IS_RP +
    SCORE_ASC_STAR_LORD_IS_RP + SCORE_MOON_STAR_LORD_IS_RP +
    SCORE_ASC_IN_NAK_OF_RP + SCORE_MOON_IN_NAK_OF_RP +
    SCORE_ASC_SUB_IN_NAK_OF_RP + SCORE_MOON_SUB_IN_NAK_OF_RP
)  # = 14


# ═══════════════════════════════════════════════════════════════
# CORE BTR FUNCTIONS
# ═══════════════════════════════════════════════════════════════

def _get_rp_set(rp: Dict) -> List[str]:
    """
    Extract the 5 Ruling Planet English names as a set-like list.

    Args:
        rp: Ruling planets dict from get_ruling_planets()

    Returns:
        List of 5 planet names: [day_lord, moon_sign_lord, moon_star_lord,
                                 asc_sign_lord, asc_star_lord]
    """
    return [
        rp["day_lord"],
        rp["moon_rasi_lord"],
        rp["moon_star_lord"],
        rp["lagna_rasi_lord"],
        rp["lagna_star_lord"],
    ]


def _calculate_birth_rp_alignment(birth_chart: Dict,
                                   rp_set: List[str]) -> Dict:
    """
    Calculate how well a birth chart aligns with the rectification RP set.

    Checks 8 alignment criteria and returns a score + detailed breakdown.

    Args:
        birth_chart: KP chart dict from calculate_kp_chart()
        rp_set: List of 5 RP planet names

    Returns:
        Dict with total_score, max_score, confidence_pct, and match_details
    """
    asc = birth_chart["ascendant"]
    moon = birth_chart["planets"]["Moon"]

    # Get ascendant lords
    asc_lords = get_full_kp_lords(asc["longitude"])
    asc_sub_lord = asc_lords["sub_lord"]
    asc_star_lord = asc_lords["star_lord"]
    asc_nak_info = get_nakshatra_info(asc["longitude"])
    asc_nak_star_lord = asc_nak_info["star_lord"]

    # Get moon lords
    moon_lords = get_full_kp_lords(moon["longitude"])
    moon_sub_lord = moon_lords["sub_lord"]
    moon_star_lord = moon_lords["star_lord"]
    moon_nak_info = get_nakshatra_info(moon["longitude"])
    moon_nak_star_lord = moon_nak_info["star_lord"]

    # Get the star lord of the asc sub-lord and moon sub-lord
    # (i.e., which nakshatra the sub-lord planet itself is in)
    asc_sub_lord_lon = birth_chart["planets"].get(asc_sub_lord, {}).get("longitude")
    moon_sub_lord_lon = birth_chart["planets"].get(moon_sub_lord, {}).get("longitude")

    asc_sub_nak_star = None
    moon_sub_nak_star = None
    if asc_sub_lord_lon is not None:
        asc_sub_nak_star = get_nakshatra_info(asc_sub_lord_lon)["star_lord"]
    if moon_sub_lord_lon is not None:
        moon_sub_nak_star = get_nakshatra_info(moon_sub_lord_lon)["star_lord"]

    matches = []
    score = 0

    # --- Check 1: Asc Sub-Lord IS an RP planet ---
    if asc_sub_lord in rp_set:
        score += SCORE_ASC_SUB_LORD_IS_RP
        matches.append({
            "criterion": "Asc Sub-Lord is RP",
            "detail": f"Ascendant Sub-Lord {asc_sub_lord} is in the RP set",
            "points": SCORE_ASC_SUB_LORD_IS_RP
        })

    # --- Check 2: Moon Sub-Lord IS an RP planet ---
    if moon_sub_lord in rp_set:
        score += SCORE_MOON_SUB_LORD_IS_RP
        matches.append({
            "criterion": "Moon Sub-Lord is RP",
            "detail": f"Moon Sub-Lord {moon_sub_lord} is in the RP set",
            "points": SCORE_MOON_SUB_LORD_IS_RP
        })

    # --- Check 3: Asc Star Lord IS an RP planet ---
    if asc_star_lord in rp_set:
        score += SCORE_ASC_STAR_LORD_IS_RP
        matches.append({
            "criterion": "Asc Star Lord is RP",
            "detail": f"Ascendant Star Lord {asc_star_lord} is in the RP set",
            "points": SCORE_ASC_STAR_LORD_IS_RP
        })

    # --- Check 4: Moon Star Lord IS an RP planet ---
    if moon_star_lord in rp_set:
        score += SCORE_MOON_STAR_LORD_IS_RP
        matches.append({
            "criterion": "Moon Star Lord is RP",
            "detail": f"Moon Star Lord {moon_star_lord} is in the RP set",
            "points": SCORE_MOON_STAR_LORD_IS_RP
        })

    # --- Check 5: Ascendant is in nakshatra of an RP planet ---
    if asc_nak_star_lord in rp_set:
        score += SCORE_ASC_IN_NAK_OF_RP
        matches.append({
            "criterion": "Asc in Nak of RP",
            "detail": f"Ascendant is in nakshatra of {asc_nak_star_lord} (RP)",
            "points": SCORE_ASC_IN_NAK_OF_RP
        })

    # --- Check 6: Moon is in nakshatra of an RP planet ---
    if moon_nak_star_lord in rp_set:
        score += SCORE_MOON_IN_NAK_OF_RP
        matches.append({
            "criterion": "Moon in Nak of RP",
            "detail": f"Moon is in nakshatra of {moon_nak_star_lord} (RP)",
            "points": SCORE_MOON_IN_NAK_OF_RP
        })

    # --- Check 7: Asc Sub-Lord's star lord is an RP ---
    if asc_sub_nak_star and asc_sub_nak_star in rp_set:
        score += SCORE_ASC_SUB_IN_NAK_OF_RP
        matches.append({
            "criterion": "Asc Sub-Lord in Nak of RP",
            "detail": f"Asc Sub-Lord {asc_sub_lord} is in nakshatra of {asc_sub_nak_star} (RP)",
            "points": SCORE_ASC_SUB_IN_NAK_OF_RP
        })

    # --- Check 8: Moon Sub-Lord's star lord is an RP ---
    if moon_sub_nak_star and moon_sub_nak_star in rp_set:
        score += SCORE_MOON_SUB_IN_NAK_OF_RP
        matches.append({
            "criterion": "Moon Sub-Lord in Nak of RP",
            "detail": f"Moon Sub-Lord {moon_sub_lord} is in nakshatra of {moon_sub_nak_star} (RP)",
            "points": SCORE_MOON_SUB_IN_NAK_OF_RP
        })

    confidence_pct = round((score / MAX_SCORE) * 100, 1)

    return {
        "total_score": score,
        "max_score": MAX_SCORE,
        "confidence_pct": confidence_pct,
        "matches": matches,
        "asc_sub_lord": asc_sub_lord,
        "moon_sub_lord": moon_sub_lord,
        "asc_star_lord": asc_star_lord,
        "moon_star_lord": moon_star_lord,
    }


def rectify_birth_time(proposed_year: int, proposed_month: int,
                       proposed_day: int, proposed_hour: float,
                       proposed_lat: float, proposed_lon: float,
                       proposed_tz: float,
                       rect_year: int, rect_month: int, rect_day: int,
                       rect_hour: float,
                       rect_lat: float, rect_lon: float,
                       rect_tz: float = 5.5,
                       scan_range_minutes: int = SCAN_RANGE_MINUTES,
                       scan_step_seconds: int = SCAN_STEP_SECONDS,
                       lang: str = "en") -> Dict:
    """
    Rectify an approximate birth time using KP Ruling Planets methodology.

    This is the MAIN entry point for Birth Time Rectification.

    Algorithm:
      1. Calculate the 5 Ruling Planets at the rectification time/location
      2. Scan ±scan_range_minutes around the proposed birth time in
         scan_step_seconds intervals
      3. For each candidate time, recalculate the birth chart and
         compute an alignment score against the RP set
      4. Return the top 3 candidate times ranked by score

    Args:
        proposed_year/month/day: Proposed birth date
        proposed_hour: Proposed birth time as decimal hours (e.g., 10.5 = 10:30)
        proposed_lat/lon: Birth location coordinates
        proposed_tz: Birth location timezone offset from UTC

        rect_year/month/day: Rectification date (when astrologer analyzes)
        rect_hour: Rectification time as decimal hours
        rect_lat/lon: Rectification location coordinates
        rect_tz: Rectification location timezone offset

        scan_range_minutes: ± minutes to scan (default 30)
        scan_step_seconds: Step interval in seconds (default 10)
        lang: Language code for localized names

    Returns:
        Comprehensive BTR result dict. See return structure below.

    Example:
        >>> result = rectify_birth_time(
        ...     proposed_year=1990, proposed_month=5, proposed_day=15,
        ...     proposed_hour=10.5, proposed_lat=26.14, proposed_lon=91.74,
        ...     proposed_tz=5.5,
        ...     rect_year=2026, rect_month=6, rect_day=21,
        ...     rect_hour=15.5, rect_lat=26.14, rect_lon=91.74, rect_tz=5.5,
        ...     lang="as"
        ... )
        >>> print(result["top_candidates"][0]["time_str"])
    """
    # ═══════════════════════════════════════════════════════════
    # STEP 1: Calculate Ruling Planets at rectification time
    # ═══════════════════════════════════════════════════════════
    rect_jd = get_julian_day(rect_year, rect_month, rect_day,
                              rect_hour, rect_tz)
    rp = get_ruling_planets(rect_jd, rect_lat, rect_lon, lang)
    rp_set = _get_rp_set(rp)

    # ═══════════════════════════════════════════════════════════
    # STEP 2: Build candidate time list
    # ═══════════════════════════════════════════════════════════
    # Convert proposed hour to datetime
    proposed_h = int(proposed_hour)
    proposed_m = int((proposed_hour - proposed_h) * 60)
    proposed_s = int(((proposed_hour - proposed_h) * 60 - proposed_m) * 60)

    base_dt = datetime(proposed_year, proposed_month, proposed_day,
                        proposed_h, proposed_m, proposed_s)

    total_seconds_range = scan_range_minutes * 60
    num_steps_each_side = total_seconds_range // scan_step_seconds

    candidates = []

    # Scan from -range to +range
    for step in range(-num_steps_each_side, num_steps_each_side + 1):
        offset_seconds = step * scan_step_seconds
        candidate_dt = base_dt + timedelta(seconds=offset_seconds)

        # Convert back to decimal hour
        candidate_hour = (candidate_dt.hour + candidate_dt.minute / 60.0 +
                          candidate_dt.second / 3600.0)

        # Calculate birth chart for this candidate time
        try:
            chart = calculate_kp_chart(
                year=candidate_dt.year,
                month=candidate_dt.month,
                day=candidate_dt.day,
                hour=candidate_hour,
                lat=proposed_lat, lon=proposed_lon,
                tz_offset=proposed_tz, lang=lang
            )
        except Exception:
            continue  # Skip invalid times

        # Calculate alignment score
        alignment = _calculate_birth_rp_alignment(chart, rp_set)

        candidates.append({
            "datetime": candidate_dt,
            "time_str": candidate_dt.strftime("%H:%M:%S"),
            "hour_decimal": round(candidate_hour, 6),
            "offset_seconds": offset_seconds,
            "offset_str": f"{'+' if offset_seconds >= 0 else ''}{offset_seconds}s",
            "score": alignment["total_score"],
            "confidence_pct": alignment["confidence_pct"],
            "matches": alignment["matches"],
            "asc_sub_lord": alignment["asc_sub_lord"],
            "moon_sub_lord": alignment["moon_sub_lord"],
            "ascendant": chart["ascendant"],
            "moon": chart["planets"]["Moon"],
        })

    # ═══════════════════════════════════════════════════════════
    # STEP 3: Sort by score (descending), then by proximity to
    #         proposed time (ascending) for tie-breaking
    # ═══════════════════════════════════════════════════════════
    candidates.sort(key=lambda c: (-c["score"], abs(c["offset_seconds"])))

    # ═══════════════════════════════════════════════════════════
    # STEP 4: Extract top 3 candidates
    # ═══════════════════════════════════════════════════════════
    top_candidates = candidates[:3]

    # ═══════════════════════════════════════════════════════════
    # STEP 5: Build result
    # ═══════════════════════════════════════════════════════════
    planet_names = PLANET_NAMES_I18N.get(lang, PLANET_NAMES_I18N["en"])
    rasi_names = RASI_NAMES_I18N.get(lang, RASI_NAMES_I18N["en"])

    return {
        "proposed_time": {
            "date": f"{proposed_year}-{proposed_month:02d}-{proposed_day:02d}",
            "time": base_dt.strftime("%H:%M:%S"),
            "hour_decimal": proposed_hour,
            "lat": proposed_lat, "lon": proposed_lon, "tz": proposed_tz,
        },
        "rectification_time": {
            "date": f"{rect_year}-{rect_month:02d}-{rect_day:02d}",
            "time": f"{int(rect_hour):02d}:{int((rect_hour % 1) * 60):02d}",
            "hour_decimal": rect_hour,
            "lat": rect_lat, "lon": rect_lon, "tz": rect_tz,
        },
        "ruling_planets": {
            "rp_set": rp_set,
            "day_lord": rp["day_lord"],
            "day_lord_local": rp["day_lord_local"],
            "moon_sign_lord": rp["moon_rasi_lord"],
            "moon_sign_lord_local": rp["moon_rasi_lord_local"],
            "moon_star_lord": rp["moon_star_lord"],
            "moon_star_lord_local": rp["moon_star_lord_local"],
            "asc_sign_lord": rp["lagna_rasi_lord"],
            "asc_sign_lord_local": rp["lagna_rasi_lord_local"],
            "asc_star_lord": rp["lagna_star_lord"],
            "asc_star_lord_local": rp["lagna_star_lord_local"],
        },
        "scan_params": {
            "range_minutes": scan_range_minutes,
            "step_seconds": scan_step_seconds,
            "total_iterations": len(candidates),
        },
        "top_candidates": top_candidates,
        "all_candidates_count": len(candidates),
        "max_possible_score": MAX_SCORE,
        "language": lang,
    }


# ═══════════════════════════════════════════════════════════════
# HELPER: GET DETAILED CANDIDATE INFO
# ═══════════════════════════════════════════════════════════════

def get_candidate_detail(result: Dict, index: int = 0) -> Dict:
    """
    Get detailed information for a specific candidate from the BTR result.

    Args:
        result: BTR result dict from rectify_birth_time()
        index: Candidate index (0, 1, or 2 for top 3)

    Returns:
        Detailed candidate dict with full chart data
    """
    if index >= len(result["top_candidates"]):
        return {}

    candidate = result["top_candidates"][index]
    proposed = result["proposed_time"]

    # Recalculate the full chart for this candidate
    dt = candidate["datetime"]
    hour = candidate["hour_decimal"]

    chart = calculate_kp_chart(
        year=dt.year, month=dt.month, day=dt.day,
        hour=hour,
        lat=proposed["lat"], lon=proposed["lon"],
        tz_offset=proposed["tz"],
        lang=result["language"]
    )

    return {
        "candidate": candidate,
        "chart": chart,
    }


# ═══════════════════════════════════════════════════════════════
# I18N LABELS
# ═══════════════════════════════════════════════════════════════

BTR_I18N = {
    "en": {
        "title": "KP Birth Time Rectification (BTR)",
        "subtitle": "Ruling Planets Method — Krishnamurti Paddhati",
        "proposed_time": "Proposed Birth Time",
        "rectification_time": "Rectification Time",
        "ruling_planets": "Ruling Planets at Rectification",
        "top_candidates": "Top 3 Rectified Birth Times",
        "col_rank": "Rank",
        "col_time": "Rectified Time",
        "col_offset": "Offset",
        "col_score": "Score",
        "col_confidence": "Confidence",
        "col_asc_sub": "Asc Sub-Lord",
        "col_moon_sub": "Moon Sub-Lord",
        "col_matches": "RP Matches",
        "scan_info": "Scanned ±{range}min in {step}s steps ({total} iterations)",
        "no_match": "No significant RP alignment found in scan range.",
        "best_match": "Best match found at {time} (offset: {offset})",
    },
    "as": {
        "title": "KP জন্ম সময় সংশোধন (BTR)",
        "subtitle": "শাসক গ্ৰহ পদ্ধতি — কৃষ্ণমূৰ্তি পদ্ধতি",
        "proposed_time": "প্ৰস্তাৱিত জন্ম সময়",
        "rectification_time": "সংশোধন সময়",
        "ruling_planets": "সংশোধন সময়ৰ শাসক গ্ৰহ",
        "top_candidates": "শীৰ্ষ ৩ সংশোধিত জন্ম সময়",
        "col_rank": "স্থান",
        "col_time": "সংশোধিত সময়",
        "col_offset": "পাৰ্থক্য",
        "col_score": "স্ক'ৰ",
        "col_confidence": "বিশ্বাসযোগ্যতা",
        "col_asc_sub": "লগ্ন উপ-অধিপতি",
        "col_moon_sub": "চন্দ্ৰ উপ-অধিপতি",
        "col_matches": "RP মিল",
        "scan_info": "±{range}মিনিট পৰ্যন্ত {step}ছেকেণ্ডৰ ব্যৱধানত স্কেন ({total} বাৰ)",
        "no_match": "স্কেন পৰিসৰত কোনো গুৰুত্বপূৰ্ণ RP সংযোগ পোৱা নগ'ল।",
        "best_match": "শ্ৰেষ্ঠ মিল: {time} (পাৰ্থক্য: {offset})",
    },
    "bn": {
        "title": "KP জন্ম সময় সংশোধন (BTR)",
        "subtitle": "শাসক গ্রহ পদ্ধতি — কৃষ্ণমূর্তি পদ্ধতি",
        "proposed_time": "প্রস্তাবিত জন্ম সময়",
        "rectification_time": "সংশোধন সময়",
        "ruling_planets": "সংশোধন সময়ের শাসক গ্রহ",
        "top_candidates": "শীর্ষ ৩ সংশোধিত জন্ম সময়",
        "col_rank": "স্থান",
        "col_time": "সংশোধিত সময়",
        "col_offset": "পার্থক্য",
        "col_score": "স্কোর",
        "col_confidence": "বিশ্বাসযোগ্যতা",
        "col_asc_sub": "লগ্ন উপ-অধিপতি",
        "col_moon_sub": "চন্দ্র উপ-অধিপতি",
        "col_matches": "RP মিল",
        "scan_info": "±{range}মিনিট পর্যন্ত {step}সেকেন্ডের ব্যবধানে স্ক্যান ({total} বার)",
        "no_match": "স্ক্যান পরিসরে কোনো গুরুত্বপূর্ণ RP সংযোগ পাওয়া যায়নি।",
        "best_match": "শ্রেষ্ঠ মিল: {time} (পার্থক্য: {offset})",
    },
    "hi": {
        "title": "KP जन्म समय संशोधन (BTR)",
        "subtitle": "शासक ग्रह पद्धति — कृष्णमूर्ति पद्धति",
        "proposed_time": "प्रस्तावित जन्म समय",
        "rectification_time": "संशोधन समय",
        "ruling_planets": "संशोधन समय के शासक ग्रह",
        "top_candidates": "शीर्ष ३ संशोधित जन्म समय",
        "col_rank": "स्थान",
        "col_time": "संशोधित समय",
        "col_offset": "अंतर",
        "col_score": "स्कोर",
        "col_confidence": "विश्वसनीयता",
        "col_asc_sub": "लग्न उप-स्वामी",
        "col_moon_sub": "चंद्र उप-स्वामी",
        "col_matches": "RP मिलान",
        "scan_info": "±{range}मिनट तक {step}सेकंड के अंतराल पर स्कैन ({total} बार)",
        "no_match": "स्कैन सीमा में कोई महत्वपूर्ण RP संयोग नहीं मिला।",
        "best_match": "सर्वोत्तम मिलान: {time} (अंतर: {offset})",
    }
}


def get_btr_label(key: str, lang: str = "en") -> str:
    """Get a localized BTR label."""
    labels = BTR_I18N.get(lang, BTR_I18N["en"])
    return labels.get(key, key)


# ═══════════════════════════════════════════════════════════════
# SELF-TEST / DEMO
# ═══════════════════════════════════════════════════════════════

if __name__ == "__main__":
    import json

    print("=" * 70)
    print("KP BIRTH TIME RECTIFICATION ENGINE — SELF-TEST")
    print("=" * 70)

    # Test scenario:
    # Proposed birth: May 15, 1990, ~10:30 AM IST, Guwahati
    # Rectification: June 21, 2026, 3:30 PM IST, Guwahati
    # (We intentionally offset the proposed time by +5 min from the
    #  "true" time to test if BTR can find the correct time)

    result = rectify_birth_time(
        proposed_year=1990, proposed_month=5, proposed_day=15,
        proposed_hour=10.5833,  # 10:35 AM (5 min off from "true" 10:30)
        proposed_lat=26.1445, proposed_lon=91.7362, proposed_tz=5.5,
        rect_year=2026, rect_month=6, rect_day=21,
        rect_hour=15.5,  # 3:30 PM
        rect_lat=26.1445, rect_lon=91.7362, rect_tz=5.5,
        scan_range_minutes=30, scan_step_seconds=10,
        lang="as"
    )

    # --- Print RP set ---
    rp = result["ruling_planets"]
    print(f"\nRuling Planets at Rectification Time:")
    print(f"  Day Lord: {rp['day_lord_local']} ({rp['day_lord']})")
    print(f"  Moon Sign Lord: {rp['moon_sign_lord_local']} ({rp['moon_sign_lord']})")
    print(f"  Moon Star Lord: {rp['moon_star_lord_local']} ({rp['moon_star_lord']})")
    print(f"  Asc Sign Lord: {rp['asc_sign_lord_local']} ({rp['asc_sign_lord']})")
    print(f"  Asc Star Lord: {rp['asc_star_lord_local']} ({rp['asc_star_lord']})")
    print(f"  RP Set: {rp['rp_set']}")

    # --- Print scan info ---
    s = result["scan_params"]
    print(f"\nScan: ±{s['range_minutes']}min in {s['step_seconds']}s steps "
          f"({s['total_iterations']} iterations)")

    # --- Print top 3 candidates ---
    print(f"\nTop 3 Rectified Birth Times:")
    print(f"{'Rank':<5} {'Time':<12} {'Offset':<10} {'Score':<7} {'Conf%':<8} "
          f"{'Asc Sub':<12} {'Moon Sub':<12} {'Matches'}")
    print("-" * 85)

    for i, c in enumerate(result["top_candidates"]):
        match_summary = ", ".join(m["criterion"] for m in c["matches"])
        print(f"{i+1:<5} {c['time_str']:<12} {c['offset_str']:<10} "
              f"{c['score']:<7} {c['confidence_pct']:<7.1f}% "
              f"{c['asc_sub_lord']:<12} {c['moon_sub_lord']:<12} "
              f"{match_summary[:50]}")

    # --- Print best match detail ---
    best = result["top_candidates"][0]
    print(f"\nBest Match Detail:")
    print(f"  Time: {best['time_str']} (offset: {best['offset_str']})")
    print(f"  Score: {best['score']}/{MAX_SCORE} ({best['confidence_pct']}%)")
    print(f"  Asc Sub-Lord: {best['asc_sub_lord']}")
    print(f"  Moon Sub-Lord: {best['moon_sub_lord']}")
    print(f"  Matches:")
    for m in best["matches"]:
        print(f"    +{m['points']} — {m['criterion']}: {m['detail']}")

    # --- JSON output ---
    print(f"\nJSON serialization: ", end="")
    json_str = json.dumps(result, ensure_ascii=False, default=str)
    print(f"OK ({len(json_str)} chars)")

    # --- I18n labels ---
    print(f"\nI18n Labels:")
    for l in ["en", "as", "bn", "hi"]:
        print(f"  {l}: {get_btr_label('title', l)}")

    print("\n" + "=" * 70)
    print("SELF-TEST COMPLETE")
    print("=" * 70)
