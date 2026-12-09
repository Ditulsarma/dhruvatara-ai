"""
KP Transit-Dasha Synchronization Engine (DBAS + Transit Timing)
================================================================
Predictive timing engine that synchronizes Vimshottari
Dasha-Bhukti-Antara-Sookshma (DBAS) periods with real-time
planetary Transits to pinpoint 1-3 day event windows.

Architecture:
  1. DBAS Filtering — isolate windows where Bhukti/Antara lords
     are valid significators of target houses
  2. Transit Scanning — calculate daily transits within those windows
  3. KP Trigger Rules — apply strict synchronization conditions
  4. Window Grouping — merge consecutive trigger days into event windows

Author: Dhrubatara AI — KP Transit Timing Module
Version: 1.0.0
"""

import swisseph as swe
from datetime import datetime, timedelta
from typing import Dict, List, Tuple, Optional, Set

from kp_engine import (
    # Constants
    KP_AYANAMSA_MODE, KP_AYANAMSA_T0, KP_AYANAMSA_OFFSET,
    STRICT_PLANET_FLAGS, PLANET_SWE_ID,
    VIMSHOTTARI_ORDER, VIMSHOTTARI_YEARS, VIMSHOTTARI_TOTAL,
    SIGN_LORDS, NAKSHATRAS_27, NAKSHATRA_SPAN_DEG,
    RASI_NAMES_EN, RASI_NAMES_I18N,
    PLANET_NAMES_I18N, NAKSHATRA_NAMES_I18N, HOUSE_NAMES_I18N,
    # Functions
    set_kp_ayanamsa, get_kp_ayanamsa_value, get_julian_day,
    calculate_planet_longitude, calculate_all_planets,
    calculate_house_cusps, get_house_for_longitude,
    get_nakshatra_info, get_sub_lord, get_sub_sub_lord,
    get_full_kp_lords, calculate_cuspal_lords,
    calculate_kp_chart, calculate_kp_significators,
    calculate_vimshottari_dasha,
    _decimal_to_dms,
)


# ═══════════════════════════════════════════════════════════════
# EVENT HOUSE MAPS (Standard KP/Vedic associations)
# ═══════════════════════════════════════════════════════════════

EVENT_HOUSES = {
    "marriage":       [2, 7, 11],
    "career":         [2, 6, 10, 11],
    "childbirth":     [2, 5, 11],
    "health":         [1, 6, 8, 12],
    "finance":        [2, 5, 9, 11],
    "education":      [2, 4, 5, 9],
    "property":       [4, 8, 11],
    "foreign_travel": [3, 7, 9, 12],
    "vehicle":        [4, 11],
    "litigation":     [6, 8, 12],
    "spirituality":   [5, 8, 9, 12],
}

# Planets used for transit triggers (slow + luminaries)
TRANSIT_TRIGGER_PLANETS = ["Sun", "Moon", "Jupiter", "Saturn"]

# Planets that aspect the 7th house from themselves (Vedic aspect)
# In Vedic astrology, all planets aspect the 7th house from their position.
# Additionally: Mars aspects 4th & 8th, Jupiter aspects 5th & 9th, Saturn aspects 3rd & 10th
VEDIC_ASPECTS = {
    "Sun":      [7],
    "Moon":     [7],
    "Mars":     [4, 7, 8],
    "Mercury":  [7],
    "Jupiter":  [5, 7, 9],
    "Venus":    [7],
    "Saturn":   [3, 7, 10],
    "Rahu":     [7],
    "Ketu":     [7],
}


# ═══════════════════════════════════════════════════════════════
# I18N TEMPLATES
# ═══════════════════════════════════════════════════════════════

I18N_LABELS = {
    "en": {
        "event_window_title": "Event Window",
        "dasha_period": "Dasha Period",
        "transit_triggers": "Transit Triggers",
        "sun_trigger": "Sun transiting {sign} ({nak}) — activates {lord}",
        "moon_trigger": "Moon transiting {nak} — activates Antara Lord {lord}",
        "jupiter_trigger": "Jupiter in House {house} ({sign}) — activates event houses",
        "saturn_trigger": "Saturn in House {house} ({sign}) — activates event houses",
        "jupiter_aspect": "Jupiter aspects {planet} in House {house}",
        "saturn_aspect": "Saturn aspects {planet} in House {house}",
        "no_windows_found": "No favorable transit-dasha windows found in the specified period.",
        "summary_header": "DBAS + Transit Synchronization Report",
        "target_event": "Target Event",
        "target_houses": "Target Houses",
        "year_range": "Year Range",
        "total_windows": "Total Event Windows Found",
        "window_number": "Window",
        "from_date": "From",
        "to_date": "To",
        "duration_days": "Duration",
        "md_lord": "MD Lord",
        "ad_lord": "AD Lord",
        "pd_lord": "PD Lord",
        "sd_lord": "SD Lord",
        "strength": "Strength",
        "strong": "Strong",
        "moderate": "Moderate",
        "mild": "Mild",
    },
    "as": {
        "event_window_title": "ঘটনা উইন্ডো",
        "dasha_period": "দশা সময়",
        "transit_triggers": "গোচৰ ট্ৰিগাৰ",
        "sun_trigger": "সূৰ্য {sign} ({nak})ত গোচৰ — {lord}ক সক্ৰিয় কৰে",
        "moon_trigger": "চন্দ্ৰ {nak}ত গোচৰ — অন্তৰ স্বামী {lord}ক সক্ৰিয় কৰে",
        "jupiter_trigger": "বৃহস্পতি {house} নং ভাবত ({sign}) — ঘটনা ভাব সক্ৰিয়",
        "saturn_trigger": "শনি {house} নং ভাবত ({sign}) — ঘটনা ভাব সক্ৰিয়",
        "jupiter_aspect": "বৃহস্পতিৰ {house} নং ভাবৰ {planet}ক দৃষ্টি",
        "saturn_aspect": "শনিৰ {house} নং ভাবৰ {planet}ক দৃষ্টি",
        "no_windows_found": "নিৰ্দিষ্ট সময়ত কোনো অনুকূল গোচৰ-দশা উইন্ডো পোৱা নাই।",
        "summary_header": "DBAS + গোচৰ সমন্বয় প্ৰতিবেদন",
        "target_event": "লক্ষ্য ঘটনা",
        "target_houses": "লক্ষ্য ভাব",
        "year_range": "বছৰৰ পৰিসৰ",
        "total_windows": "মুঠ ঘটনা উইন্ডো",
        "window_number": "উইন্ডো",
        "from_date": "পৰা",
        "to_date": "লৈ",
        "duration_days": "দিন",
        "md_lord": "মহাদশা স্বামী",
        "ad_lord": "ভুক্তি স্বামী",
        "pd_lord": "অন্তৰ স্বামী",
        "sd_lord": "সূক্ষ্ম স্বামী",
        "strength": "শক্তি",
        "strong": "প্ৰবল",
        "moderate": "মধ্যম",
        "mild": "সামান্য",
    },
    "bn": {
        "event_window_title": "ঘটনা উইন্ডো",
        "dasha_period": "দশা সময়",
        "transit_triggers": "গোচর ট্রিগার",
        "sun_trigger": "সূর্য {sign} ({nak})তে গোচর — {lord}কে সক্রিয় করে",
        "moon_trigger": "চন্দ্র {nak}তে গোচর — অন্তর স্বামী {lord}কে সক্রিয় করে",
        "jupiter_trigger": "বৃহস্পতি {house} নং ভাবে ({sign}) — ঘটনা ভাব সক্রিয়",
        "saturn_trigger": "শনি {house} নং ভাবে ({sign}) — ঘটনা ভাব সক্রিয়",
        "jupiter_aspect": "বৃহস্পতির {house} নং ভাবের {planet}কে দৃষ্টি",
        "saturn_aspect": "শনির {house} নং ভাবের {planet}কে দৃষ্টি",
        "no_windows_found": "নির্দিষ্ট সময়ে কোনো অনুকূল গোচর-দশা উইন্ডো পাওয়া যায়নি।",
        "summary_header": "DBAS + গোচর সমন্বয় প্রতিবেদন",
        "target_event": "লক্ষ্য ঘটনা",
        "target_houses": "লক্ষ্য ভাব",
        "year_range": "বছরের পরিসর",
        "total_windows": "মোট ঘটনা উইন্ডো",
        "window_number": "উইন্ডো",
        "from_date": "থেকে",
        "to_date": "পর্যন্ত",
        "duration_days": "দিন",
        "md_lord": "মহাদশা স্বামী",
        "ad_lord": "ভুক্তি স্বামী",
        "pd_lord": "অন্তর স্বামী",
        "sd_lord": "সূক্ষ্ম স্বামী",
        "strength": "শক্তি",
        "strong": "প্রবল",
        "moderate": "মধ্যম",
        "mild": "সামান্য",
    },
    "hi": {
        "event_window_title": "घटना विंडो",
        "dasha_period": "दशा समय",
        "transit_triggers": "गोचर ट्रिगर",
        "sun_trigger": "सूर्य {sign} ({nak})में गोचर — {lord}को सक्रिय करता है",
        "moon_trigger": "चंद्र {nak}में गोचर — अंतर स्वामी {lord}को सक्रिय करता है",
        "jupiter_trigger": "बृहस्पति भाव {house}में ({sign}) — घटना भाव सक्रिय",
        "saturn_trigger": "शनि भाव {house}में ({sign}) — घटना भाव सक्रिय",
        "jupiter_aspect": "बृहस्पति की भाव {house}के {planet}पर दृष्टि",
        "saturn_aspect": "शनि की भाव {house}के {planet}पर दृष्टि",
        "no_windows_found": "निर्दिष्ट अवधि में कोई अनुकूल गोचर-दशा विंडो नहीं मिली।",
        "summary_header": "DBAS + गोचर समन्वय रिपोर्ट",
        "target_event": "लक्ष्य घटना",
        "target_houses": "लक्ष्य भाव",
        "year_range": "वर्ष सीमा",
        "total_windows": "कुल घटना विंडो",
        "window_number": "विंडो",
        "from_date": "से",
        "to_date": "तक",
        "duration_days": "दिन",
        "md_lord": "महादशा स्वामी",
        "ad_lord": "भुक्ति स्वामी",
        "pd_lord": "अंतर स्वामी",
        "sd_lord": "सूक्ष्म स्वामी",
        "strength": "शक्ति",
        "strong": "प्रबल",
        "moderate": "मध्यम",
        "mild": "सामान्य",
    },
}

EVENT_LABELS_I18N = {
    "en": {
        "marriage": "Marriage", "career": "Career", "childbirth": "Childbirth",
        "health": "Health", "finance": "Finance", "education": "Education",
        "property": "Property", "foreign_travel": "Foreign Travel",
        "vehicle": "Vehicle", "litigation": "Litigation", "spirituality": "Spirituality",
    },
    "as": {
        "marriage": "বিবাহ", "career": "কৰ্মজীৱন", "childbirth": "সন্তান জন্ম",
        "health": "স্বাস্থ্য", "finance": "অৰ্থ", "education": "শিক্ষা",
        "property": "সম্পত্তি", "foreign_travel": "বিদেশ ভ্ৰমণ",
        "vehicle": "বাহন", "litigation": "মোকৰ্দমা", "spirituality": "আধ্যাত্মিকতা",
    },
    "bn": {
        "marriage": "বিবাহ", "career": "কর্মজীবন", "childbirth": "সন্তান জন্ম",
        "health": "স্বাস্থ্য", "finance": "অর্থ", "education": "শিক্ষা",
        "property": "সম্পত্তি", "foreign_travel": "বিদেশ ভ্রমণ",
        "vehicle": "বাহন", "litigation": "মোকদ্দমা", "spirituality": "আধ্যাত্মিকতা",
    },
    "hi": {
        "marriage": "विवाह", "career": "करियर", "childbirth": "संतान",
        "health": "स्वास्थ्य", "finance": "धन", "education": "शिक्षा",
        "property": "संपत्ति", "foreign_travel": "विदेश यात्रा",
        "vehicle": "वाहन", "litigation": "मुकदमा", "spirituality": "अध्यात्म",
    },
}


# ═══════════════════════════════════════════════════════════════
# HELPER: Transit calculation for a single day
# ═══════════════════════════════════════════════════════════════

def _get_daily_transits(jd: float, lat: float, lon: float) -> Dict:
    """
    Calculate all 9 planet positions + house cusps for a given Julian Day.

    Returns a dict with planet longitudes, nakshatra info, sign info,
    and house placements — everything needed for trigger evaluation.

    Args:
        jd: Julian Day (UT)
        lat: Geographic latitude
        lon: Geographic longitude

    Returns:
        Dict with keys: planets, cusps, ascendant, ayanamsa
    """
    set_kp_ayanamsa()
    ayanamsa = swe.get_ayanamsa(jd)

    # All planets
    planets = {}
    for p_name, p_id in PLANET_SWE_ID.items():
        pos, _ = swe.calc_ut(jd, p_id, STRICT_PLANET_FLAGS)
        lon_deg = pos[0] % 360.0
        nak_info = get_nakshatra_info(lon_deg)
        rasi_idx = int(lon_deg / 30.0) % 12
        planets[p_name] = {
            "longitude": round(lon_deg, 6),
            "rasi_idx": rasi_idx,
            "rasi_name": RASI_NAMES_EN[rasi_idx],
            "sign_lord": SIGN_LORDS[rasi_idx],
            "nak_idx": nak_info["nak_idx"],
            "nak_name": nak_info["nak_name"],
            "star_lord": nak_info["star_lord"],
            "degree_in_rasi": round(lon_deg % 30.0, 6),
        }
    # Ketu = Rahu + 180
    ketu_lon = (planets["Rahu"]["longitude"] + 180.0) % 360.0
    ketu_nak = get_nakshatra_info(ketu_lon)
    ketu_rasi = int(ketu_lon / 30.0) % 12
    planets["Ketu"] = {
        "longitude": round(ketu_lon, 6),
        "rasi_idx": ketu_rasi,
        "rasi_name": RASI_NAMES_EN[ketu_rasi],
        "sign_lord": SIGN_LORDS[ketu_rasi],
        "nak_idx": ketu_nak["nak_idx"],
        "nak_name": ketu_nak["nak_name"],
        "star_lord": ketu_nak["star_lord"],
        "degree_in_rasi": round(ketu_lon % 30.0, 6),
    }

    # House cusps
    tropical_cusps, ascmc = swe.houses(jd, lat, lon, b'P')
    sidereal_cusps = []
    for i in range(12):
        sidereal_cusps.append(round((tropical_cusps[i] - ayanamsa) % 360.0, 6))
    ascendant = round((ascmc[0] - ayanamsa) % 360.0, 6)

    # House placement for each planet
    for p_name in planets:
        planets[p_name]["house_num"] = get_house_for_longitude(
            planets[p_name]["longitude"], sidereal_cusps
        ) + 1

    return {
        "planets": planets,
        "cusps": sidereal_cusps,
        "ascendant": ascendant,
        "ayanamsa": round(ayanamsa, 6),
    }


# ═══════════════════════════════════════════════════════════════
# STEP 1: DBAS FILTERING
# ═══════════════════════════════════════════════════════════════

def _is_valid_significator(planet: str, target_houses: List[int],
                           significators: Dict) -> bool:
    """
    Check if a planet is a significator of ANY of the target houses.

    A planet is a valid significator if it appears in
    ``by_house[house_num]["all_planets"]`` for any target house.

    Args:
        planet: Planet English name
        target_houses: List of target house numbers (1-12)
        significators: Output of calculate_kp_significators()

    Returns:
        True if the planet signifies at least one target house
    """
    by_house = significators["by_house"]
    for h in target_houses:
        if planet in by_house[h]["all_planets"]:
            return True
    return False


def _filter_dbas_windows(
    dasha_data: Dict,
    target_houses: List[int],
    significators: Dict,
    year_start: int,
    year_end: int,
) -> List[Dict]:
    """
    Scan the Vimshottari dasha timeline and isolate Antara-level
    windows where BOTH the Bhukti Lord AND Antara Lord are valid
    significators of the target houses.

    Returns a list of filtered windows, each containing:
        - md_lord, ad_lord, pd_lord, sd_lord
        - start_date, end_date (datetime objects)
        - The full dasha hierarchy context
    """
    windows = []
    range_start = datetime(year_start, 1, 1)
    range_end = datetime(year_end + 1, 1, 1)  # exclusive upper bound

    for md in dasha_data.get("mahadashas", []):
        md_lord = md["lord"]
        md_start = datetime.strptime(md["start"], "%d/%m/%Y")
        md_end = datetime.strptime(md["end"], "%d/%m/%Y")

        # Skip if MD is entirely outside range
        if md_end <= range_start or md_start >= range_end:
            continue

        for ad in md.get("bhuktis", []):
            ad_lord = ad["lord"]
            ad_start = datetime.strptime(ad["start"], "%d/%m/%Y")
            ad_end = datetime.strptime(ad["end"], "%d/%m/%Y")

            if ad_end <= range_start or ad_start >= range_end:
                continue

            # ── Bhukti Lord must be a significator ──
            if not _is_valid_significator(ad_lord, target_houses, significators):
                continue

            for pd in ad.get("antaras", []):
                pd_lord = pd["lord"]
                pd_start = datetime.strptime(pd["start"], "%d/%m/%Y")
                pd_end = datetime.strptime(pd["end"], "%d/%m/%Y")

                if pd_end <= range_start or pd_start >= range_end:
                    continue

                # ── Antara Lord must be a significator ──
                if not _is_valid_significator(pd_lord, target_houses, significators):
                    continue

                # ── Both Bhukti and Antara lords qualify ──
                # Clamp to the requested year range
                win_start = max(pd_start, range_start)
                win_end = min(pd_end, range_end)

                # Find the active Sookshma at window start
                active_sd = None
                for sd in pd.get("sookshmas", []):
                    sd_start = datetime.strptime(sd["start"], "%d/%m/%Y")
                    sd_end = datetime.strptime(sd["end"], "%d/%m/%Y")
                    if sd_start <= win_start < sd_end:
                        active_sd = sd["lord"]
                        break

                windows.append({
                    "md_lord": md_lord,
                    "ad_lord": ad_lord,
                    "pd_lord": pd_lord,
                    "sd_lord": active_sd or pd_lord,
                    "start": win_start,
                    "end": win_end,
                    "duration_days": (win_end - win_start).days,
                })

    return windows


# ═══════════════════════════════════════════════════════════════
# STEP 2 & 3: TRANSIT SCANNING + KP TRIGGER RULES
# ═══════════════════════════════════════════════════════════════

def _evaluate_transit_triggers(
    transit: Dict,
    dasha_window: Dict,
    target_houses: List[int],
    significators: Dict,
    lang: str = "en",
) -> Tuple[bool, List[str]]:
    """
    Evaluate whether a single day's transits satisfy the KP trigger
    rules for the given dasha window and target houses.

    KP TRIGGER RULES:
      1. Transiting Sun's nakshatra star lord OR sign lord
         must equal the Dasha Lord (MD) or Bhukti Lord (AD).
      2. Transiting Moon's nakshatra star lord must equal
         the Antara Lord (PD).
      3. Jupiter must transit a target house OR aspect a planet
         that is a significator of a target house.
      4. Saturn must transit a target house OR aspect a planet
         that is a significator of a target house.

    Returns:
        (is_triggered: bool, trigger_descriptions: List[str])
    """
    triggers = []
    planets = transit["planets"]
    md_lord = dasha_window["md_lord"]
    ad_lord = dasha_window["ad_lord"]
    pd_lord = dasha_window["pd_lord"]
    labels = I18N_LABELS.get(lang, I18N_LABELS["en"])
    rasi_names = RASI_NAMES_I18N.get(lang, RASI_NAMES_I18N["en"])
    nak_names = NAKSHATRA_NAMES_I18N.get(lang, NAKSHATRA_NAMES_I18N["en"])
    planet_names = PLANET_NAMES_I18N.get(lang, PLANET_NAMES_I18N["en"])

    # ── Rule 1: Sun trigger ──
    sun = planets["Sun"]
    sun_star_lord = sun["star_lord"]
    sun_sign_lord = sun["sign_lord"]
    sun_triggered = (sun_star_lord == md_lord or sun_star_lord == ad_lord or
                     sun_sign_lord == md_lord or sun_sign_lord == ad_lord)
    if sun_triggered:
        activated_lord = sun_star_lord if (sun_star_lord in (md_lord, ad_lord)) else sun_sign_lord
        triggers.append(labels["sun_trigger"].format(
            sign=rasi_names[sun["rasi_idx"]],
            nak=nak_names[sun["nak_idx"]],
            lord=planet_names.get(activated_lord, activated_lord),
        ))

    # ── Rule 2: Moon trigger ──
    moon = planets["Moon"]
    moon_triggered = (moon["star_lord"] == pd_lord)
    if moon_triggered:
        triggers.append(labels["moon_trigger"].format(
            nak=nak_names[moon["nak_idx"]],
            lord=planet_names.get(pd_lord, pd_lord),
        ))

    # ── Rule 3: Jupiter trigger ──
    jupiter = planets["Jupiter"]
    jup_house = jupiter["house_num"]
    jup_triggered = jup_house in target_houses
    if not jup_triggered:
        # Check if Jupiter aspects any significator planet of target houses
        for p_name, p_data in planets.items():
            if p_name in ("Rahu", "Ketu"):
                continue
            p_house = p_data["house_num"]
            # Jupiter aspects 5th, 7th, 9th from itself
            for aspect_offset in VEDIC_ASPECTS.get("Jupiter", [7]):
                aspected_house = ((jup_house - 1) + aspect_offset) % 12 + 1
                if aspected_house == p_house:
                    if _is_valid_significator(p_name, target_houses, significators):
                        jup_triggered = True
                        triggers.append(labels["jupiter_aspect"].format(
                            planet=planet_names.get(p_name, p_name),
                            house=p_house,
                        ))
                        break
    if jup_triggered and not any("Jupiter" in t or "jupiter" in t.lower() or "বৃহস্পতি" in t or "बृहस्पति" in t for t in triggers):
        triggers.append(labels["jupiter_trigger"].format(
            house=jup_house,
            sign=rasi_names[jupiter["rasi_idx"]],
        ))

    # ── Rule 4: Saturn trigger ──
    saturn = planets["Saturn"]
    sat_house = saturn["house_num"]
    sat_triggered = sat_house in target_houses
    if not sat_triggered:
        for p_name, p_data in planets.items():
            if p_name in ("Rahu", "Ketu"):
                continue
            p_house = p_data["house_num"]
            for aspect_offset in VEDIC_ASPECTS.get("Saturn", [7]):
                aspected_house = ((sat_house - 1) + aspect_offset) % 12 + 1
                if aspected_house == p_house:
                    if _is_valid_significator(p_name, target_houses, significators):
                        sat_triggered = True
                        triggers.append(labels["saturn_aspect"].format(
                            planet=planet_names.get(p_name, p_name),
                            house=p_house,
                        ))
                        break
    if sat_triggered and not any("Saturn" in t or "saturn" in t.lower() or "শনি" in t or "शनि" in t for t in triggers):
        triggers.append(labels["saturn_trigger"].format(
            house=sat_house,
            sign=rasi_names[saturn["rasi_idx"]],
        ))

    # ── All 4 rules must fire ──
    sun_ok = sun_triggered
    moon_ok = moon_triggered
    jup_ok = jup_triggered
    sat_ok = sat_triggered

    all_triggered = sun_ok and moon_ok and jup_ok and sat_ok

    return all_triggered, triggers


# ═══════════════════════════════════════════════════════════════
# MAIN ENGINE: Scan DBAS windows + daily transits → event windows
# ═══════════════════════════════════════════════════════════════

def _group_consecutive_days(trigger_days: List[Dict]) -> List[Dict]:
    """
    Merge consecutive trigger days into 1-3 day event windows.

    Consecutive days (gap ≤ 1 day) are merged. Windows longer than
    3 days are split into multiple 3-day windows.
    """
    if not trigger_days:
        return []

    # Sort by date
    trigger_days.sort(key=lambda d: d["date"])

    # Group consecutive days
    groups = []
    current_group = [trigger_days[0]]

    for i in range(1, len(trigger_days)):
        prev_date = trigger_days[i - 1]["date"]
        curr_date = trigger_days[i]["date"]
        gap = (curr_date - prev_date).days

        if gap <= 1:
            current_group.append(trigger_days[i])
        else:
            groups.append(current_group)
            current_group = [trigger_days[i]]

    groups.append(current_group)

    # Split groups > 3 days into 3-day windows
    windows = []
    for group in groups:
        if len(group) <= 3:
            windows.append(group)
        else:
            # Split into overlapping 3-day windows
            for j in range(0, len(group) - 2, 2):  # step by 2 for some overlap
                sub = group[j:j + 3]
                windows.append(sub)
            # Ensure last days are covered
            if len(group) % 2 != 0 and len(group) > 3:
                last_sub = group[-3:]
                if last_sub not in windows:
                    windows.append(last_sub)

    return windows


def calculate_event_windows(
    chart: Dict,
    event_name: str,
    year_start: int,
    year_end: int,
    lat: float,
    lon: float,
    lang: str = "en",
) -> Dict:
    """
    Main entry point: Calculate DBAS + Transit synchronized event windows.

    Full pipeline:
      1. Extract significators and dasha data from the chart
      2. Filter DBAS windows where Bhukti + Antara lords are significators
      3. For each filtered window, scan daily transits
      4. Apply KP trigger rules (Sun, Moon, Jupiter, Saturn)
      5. Group consecutive trigger days into 1-3 day event windows
      6. Return chronological list with i18n descriptions

    Args:
        chart: Complete KP chart from kp_engine.calculate_kp_chart()
        event_name: Event key (e.g., "marriage", "career", "childbirth")
        year_start: Start year for scanning (inclusive)
        year_end: End year for scanning (inclusive)
        lat: Geographic latitude
        lon: Geographic longitude
        lang: Language code ("en", "as", "bn", "hi")

    Returns:
        Dictionary containing:
            - event_name, target_houses, year_range
            - event_windows: List of event window dicts, each with:
                - window_num, start_date, end_date, duration_days
                - dasha_context (md/ad/pd/sd lords)
                - trigger_descriptions (i18n strings)
                - strength (strong/moderate/mild)
            - total_windows
            - summary_text (i18n)
    """
    target_houses = EVENT_HOUSES.get(event_name, [2, 7, 11])
    labels = I18N_LABELS.get(lang, I18N_LABELS["en"])
    event_labels = EVENT_LABELS_I18N.get(lang, EVENT_LABELS_I18N["en"])

    # ── Extract significators ──
    significators = chart.get("kp_significators")
    if not significators:
        significators = calculate_kp_significators(
            chart["planets"], chart["cusps"],
            [c["cusp_longitude"] for c in chart["cusps"]]
        )

    # ── Extract dasha data ──
    dasha_data = chart.get("dasha")
    if not dasha_data:
        moon_lon = chart["planets"]["Moon"]["longitude"]
        birth_input = chart["input"]
        birth_dt = datetime(
            birth_input["year"], birth_input["month"], birth_input["day"],
            int(birth_input["hour"]), int((birth_input["hour"] % 1) * 60)
        )
        dasha_data = calculate_vimshottari_dasha(
            moon_lon, birth_dt, birth_input.get("tz_offset", 5.5)
        )

    # ── STEP 1: Filter DBAS windows ──
    dasha_windows = _filter_dbas_windows(
        dasha_data, target_houses, significators, year_start, year_end
    )

    if not dasha_windows:
        return {
            "event_name": event_name,
            "event_name_local": event_labels.get(event_name, event_name),
            "target_houses": target_houses,
            "year_start": year_start,
            "year_end": year_end,
            "event_windows": [],
            "total_windows": 0,
            "summary_text": labels["no_windows_found"],
            "language": lang,
        }

    # ── STEP 2 & 3: Scan daily transits within each DBAS window ──
    all_trigger_days = []

    for dw in dasha_windows:
        current_date = dw["start"]
        while current_date < dw["end"]:
            # Calculate Julian Day for this date at noon UT
            jd = swe.julday(current_date.year, current_date.month,
                            current_date.day, 12.0 - 5.5)  # noon IST → UT

            # Get daily transits
            transit = _get_daily_transits(jd, lat, lon)

            # Evaluate triggers
            is_triggered, trigger_msgs = _evaluate_transit_triggers(
                transit, dw, target_houses, significators, lang
            )

            if is_triggered:
                all_trigger_days.append({
                    "date": current_date,
                    "dasha_window": dw,
                    "triggers": trigger_msgs,
                    "transit_snapshot": {
                        "Sun": transit["planets"]["Sun"],
                        "Moon": transit["planets"]["Moon"],
                        "Jupiter": transit["planets"]["Jupiter"],
                        "Saturn": transit["planets"]["Saturn"],
                    },
                })

            current_date += timedelta(days=1)

    # ── STEP 4: Group into 1-3 day windows ──
    day_groups = _group_consecutive_days(all_trigger_days)

    # ── STEP 5: Build final event windows ──
    event_windows = []
    for i, group in enumerate(day_groups):
        first = group[0]
        last = group[-1]
        duration = len(group)

        # Determine strength based on number of triggers and duration
        avg_triggers = sum(len(d["triggers"]) for d in group) / len(group)
        if avg_triggers >= 4 and duration >= 2:
            strength = labels["strong"]
        elif avg_triggers >= 3:
            strength = labels["moderate"]
        else:
            strength = labels["mild"]

        # Collect unique trigger descriptions
        all_triggers = []
        seen = set()
        for d in group:
            for t in d["triggers"]:
                if t not in seen:
                    all_triggers.append(t)
                    seen.add(t)

        dw = first["dasha_window"]
        event_windows.append({
            "window_num": i + 1,
            "start_date": first["date"].strftime("%d/%m/%Y"),
            "end_date": last["date"].strftime("%d/%m/%Y"),
            "duration_days": duration,
            "dasha_context": {
                "md_lord": dw["md_lord"],
                "ad_lord": dw["ad_lord"],
                "pd_lord": dw["pd_lord"],
                "sd_lord": dw["sd_lord"],
            },
            "trigger_descriptions": all_triggers,
            "strength": strength,
            "transit_snapshot": first["transit_snapshot"],
        })

    # ── Build summary ──
    planet_names = PLANET_NAMES_I18N.get(lang, PLANET_NAMES_I18N["en"])
    house_names = HOUSE_NAMES_I18N.get(lang, HOUSE_NAMES_I18N["en"])

    summary_lines = [
        f"=== {labels['summary_header']} ===",
        f"{labels['target_event']}: {event_labels.get(event_name, event_name)}",
        f"{labels['target_houses']}: {', '.join(house_names[h-1] for h in target_houses)}",
        f"{labels['year_range']}: {year_start}–{year_end}",
        f"{labels['total_windows']}: {len(event_windows)}",
    ]

    if event_windows:
        summary_lines.append("")
        for ew in event_windows:
            ctx = ew["dasha_context"]
            summary_lines.append(
                f"  {labels['window_number']} #{ew['window_num']}: "
                f"{ew['start_date']} {labels['to_date']} {ew['end_date']} "
                f"({ew['duration_days']} {labels['duration_days']}) "
                f"[{ew['strength']}]"
            )
            summary_lines.append(
                f"    {labels['md_lord']}: {planet_names.get(ctx['md_lord'], ctx['md_lord'])} | "
                f"{labels['ad_lord']}: {planet_names.get(ctx['ad_lord'], ctx['ad_lord'])} | "
                f"{labels['pd_lord']}: {planet_names.get(ctx['pd_lord'], ctx['pd_lord'])}"
            )
            for t in ew["trigger_descriptions"]:
                summary_lines.append(f"    • {t}")

    return {
        "event_name": event_name,
        "event_name_local": event_labels.get(event_name, event_name),
        "target_houses": target_houses,
        "year_start": year_start,
        "year_end": year_end,
        "event_windows": event_windows,
        "total_windows": len(event_windows),
        "summary_text": "\n".join(summary_lines),
        "language": lang,
    }


# ═══════════════════════════════════════════════════════════════
# CONVENIENCE: Multi-event batch analysis
# ═══════════════════════════════════════════════════════════════

def analyze_all_events(
    chart: Dict,
    year_start: int,
    year_end: int,
    lat: float,
    lon: float,
    lang: str = "en",
    events: Optional[List[str]] = None,
) -> Dict[str, Dict]:
    """
    Run event window analysis for multiple events at once.

    Args:
        chart: Complete KP chart
        year_start, year_end: Year range
        lat, lon: Geographic coordinates
        lang: Language code
        events: List of event keys (default: all 11 events)

    Returns:
        Dict mapping event_name → result dict
    """
    if events is None:
        events = list(EVENT_HOUSES.keys())

    results = {}
    for event_name in events:
        results[event_name] = calculate_event_windows(
            chart, event_name, year_start, year_end, lat, lon, lang
        )

    return results


# ═══════════════════════════════════════════════════════════════
# SELF-TEST
# ═══════════════════════════════════════════════════════════════

if __name__ == "__main__":
    print("=" * 60)
    print("KP TRANSIT-DASHA SYNCHRONIZATION ENGINE — SELF-TEST")
    print("=" * 60)

    # Build a test chart
    from kp_engine import calculate_kp_chart

    chart = calculate_kp_chart(
        year=1990, month=5, day=15, hour=10.5,
        lat=26.14, lon=91.74, tz_offset=5.5, lang="en"
    )

    print(f"\nChart: 15/05/1990, 10:30 IST, Guwahati")
    print(f"Ascendant: {chart['ascendant']['rasi_name']} {chart['ascendant']['degree_dms']}")
    print(f"Moon: {chart['planets']['Moon']['rasi_name']} {chart['planets']['Moon']['degree_dms']}")

    # Test marriage event for 2026-2027
    print("\n--- Testing: Marriage (2026-2027) ---")
    result = calculate_event_windows(
        chart, "marriage", 2026, 2027, 26.14, 91.74, "en"
    )
    print(f"Target houses: {result['target_houses']}")
    print(f"Total windows found: {result['total_windows']}")
    if result["event_windows"]:
        for ew in result["event_windows"][:3]:
            print(f"\n  Window #{ew['window_num']}: {ew['start_date']} → {ew['end_date']} "
                  f"({ew['duration_days']} days) [{ew['strength']}]")
            print(f"  Dasha: MD={ew['dasha_context']['md_lord']} "
                  f"AD={ew['dasha_context']['ad_lord']} "
                  f"PD={ew['dasha_context']['pd_lord']}")
            for t in ew["trigger_descriptions"]:
                print(f"    • {t}")
    else:
        print(result["summary_text"])

    # Test career event
    print("\n--- Testing: Career (2026-2027) ---")
    result2 = calculate_event_windows(
        chart, "career", 2026, 2027, 26.14, 91.74, "en"
    )
    print(f"Total windows found: {result2['total_windows']}")

    # Test i18n
    print("\n--- Testing: i18n (Assamese) ---")
    result3 = calculate_event_windows(
        chart, "marriage", 2026, 2027, 26.14, 91.74, "as"
    )
    print(f"Event name: {result3['event_name_local']}")
    if result3["event_windows"]:
        ew = result3["event_windows"][0]
        print(f"Window: {ew['start_date']} → {ew['end_date']}")
        for t in ew["trigger_descriptions"]:
            print(f"  • {t}")

    print("\n" + "=" * 60)
    print("SELF-TEST COMPLETE")
    print("=" * 60)
