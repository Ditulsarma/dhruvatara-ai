"""
ধ্ৰুৱতৰা AI - দোষ বিশ্লেষণ ইঞ্জিন
Dosha Analysis Engine: Mangal Dosha, Kaal Sarp Dosha, Pitra Dosha, Grahan Dosha,
Nadi Dosha, Shani Dosha (Gochar Sade Sati / Dhaiya), Guru-Chandal Dosha, Kemadruma Dosha.
"""

from datetime import datetime
import math

try:
    import swisseph as swe
except Exception:
    swe = None

from dasha_engine import _EXALTATION_SIGNS, _DEBILITATION_SIGNS, _OWN_SIGNS

# ─── Planet ownerships & lists (0-indexed Rashi 0=Aries..11=Pisces) ────────────

SIGN_LORDS = {
    0: "মংগল", 1: "শুক্ৰ", 2: "বুধ", 3: "চন্দ্ৰ",
    4: "ৰবি", 5: "বুধ", 6: "শুক্ৰ", 7: "মংগল",
    8: "বৃহস্পতি", 9: "শনি", 10: "শনি", 11: "বৃহস্পতি",
}

FIVE_TARA_GRAHAS = ["মংগল", "বুধ", "বৃহস্পতি", "শুক্ৰ", "শনি"]
NATURAL_BENEFICS = ["বৃহস্পতি", "শুক্ৰ", "বুধ"]
KENDRA_HOUSES = {0, 3, 6, 9}
MANGAL_DOSHA_HOUSES = {0, 3, 6, 7, 11}  # 1, 4, 7, 8, 12 (0-indexed)

KAAL_SARP_NAMES = {
    0: "অনন্ত কাল সৰ্প",
    1: "কুলিক কাল সৰ্প",
    2: "বাসুকি কাল সৰ্প",
    3: "শঙ্খপাল কাল সৰ্প",
    4: "পদ্ম কাল সৰ্প",
    5: "মহাপদ্ম কাল সৰ্প",
    6: "তক্ষক কাল সৰ্প",
    7: "কাৰ্কোটক কাল সৰ্প",
    8: "শঙ্খচূড় কাল সৰ্প",
    9: "ঘাতক কাল সৰ্প",
    10: "বিষধৰ কাল সৰ্প",
    11: "শেষনাগ কাল সৰ্প",
}


def _derive_signs_and_asc(planet_house_map: dict, planet_longitudes: dict = None,
                          planet_signs: dict = None, asc_rasi_idx: int = None):
    """Derive 0-indexed Rashi signs for planets and Lagna from longitudes when omitted."""
    signs = dict(planet_signs) if planet_signs else {}
    if planet_longitudes:
        for p, lon in planet_longitudes.items():
            if lon is not None and p not in signs:
                signs[p] = int(lon / 30.0) % 12

    asc_idx = asc_rasi_idx
    if asc_idx is None:
        if "লগ্ন" in signs:
            asc_idx = signs["লগ্ন"]
        elif planet_longitudes and planet_longitudes.get("লগ্ন") is not None:
            asc_idx = int(planet_longitudes["লগ্ন"] / 30.0) % 12
        else:
            # Infer asc_idx from any planet that has both a sign and whole-sign house
            for p, sign in signs.items():
                h = planet_house_map.get(p)
                if sign is not None and h is not None:
                    asc_idx = (sign - h) % 12
                    break

    if asc_idx is not None:
        for p, h in planet_house_map.items():
            if p not in signs and h is not None:
                signs[p] = (asc_idx + h) % 12

    return signs, asc_idx


def _angular_orb(lon1, lon2):
    """Shortest angular distance (0..180 degrees) between two sidereal longitudes."""
    if lon1 is None or lon2 is None:
        return None
    d = abs((lon1 % 360.0) - (lon2 % 360.0))
    return min(d, 360.0 - d)


def _jupiter_aspects_house(guru_house: int, target_house: int) -> bool:
    """Return True if Jupiter occupies or casts 5th, 7th, or 9th drishti on target_house."""
    if guru_house is None or target_house is None:
        return False
    diff = (target_house - guru_house) % 12
    return diff in (0, 4, 6, 8)


def _current_transit_saturn_rasi() -> int:
    """Calculate current transit Saturn sidereal Rashi index (0-11, Lahiri)."""
    if swe is None:
        return None
    now = datetime.utcnow()
    jd_now = swe.julday(now.year, now.month, now.day, now.hour + now.minute / 60.0 + now.second / 3600.0)
    swe.set_sid_mode(swe.SIDM_LAHIRI, 0, 0)
    pos, _ = swe.calc_ut(jd_now, swe.SATURN, swe.FLG_SIDEREAL | swe.FLG_SWIEPH)
    return int((pos[0] % 360.0) / 30.0) % 12


# ─── Assamese Dosha Names & Descriptions ────────────────────────

DOSHA_INFO = {
    "mangal_dosha": {
        "name": "মঙ্গল দোষ",
        "icon": "🔥",
        "severity_levels": ["অনুপস্থিত", "সামান্য", "মধ্যম", "তীব্ৰ", "অতি তীব্ৰ"],
        "description": "মঙ্গল গ্ৰহ লগ্ন, চতুৰ্থ, সপ্তম, অষ্টম বা দ্বাদশ ভাৱত (বিশেষকৈ চন্দ্ৰ/শুক্ৰৰ পৰাও) অৱস্থান কৰিলে মঙ্গল দোষ হয়। স্বৰাশি, উচ্চ, বা শুভ গুৰুৰ দৃষ্টি/যোগকাৰক লগ্নত দোষ ভংগ হয়।",
        "remedies": [
            "প্ৰতিদিন হনুমান চালিচা পাঠ কৰক",
            "মঙ্গলবাৰে ব্ৰত ৰাখক আৰু হনুমানক সেন্দুৰ অৰ্পণ কৰক",
            "মচুৰ দালি আৰু ৰঙা বস্ত্ৰ দান কৰক",
            "মঙ্গল গ্ৰহৰ মন্ত্ৰ জপ কৰক: 'ওঁ ক্ৰাং ক্ৰীং ক্ৰৌং সঃ ভৌমায় নমঃ'",
        ],
    },
    "kaal_sarp_dosha": {
        "name": "কাল সৰ্প দোষ",
        "icon": "🐍",
        "severity_levels": ["অনুপস্থিত", "সামান্য", "মধ্যম", "তীব্ৰ", "অতি তীব্ৰ"],
        "description": "যেতিয়া ৰাহু আৰু কেতুৰ অক্ষৰ এফালে ৭ওটা মূল গ্ৰহ (ৰবিৰ পৰা শনিলৈ) সম্পূৰ্ণভাৱে আবদ্ধ থাকে, তেতিয়া কাল সৰ্প দোষ হয়। ই জীৱনত বাধা, সংঘৰ্ষ, আৰু মানসিক অস্থিৰতা দিব পাৰে।",
        "remedies": [
            "নাগ পঞ্চমীৰ দিনা বিশেষ পূজা কৰক",
            "শিৱলিংগত দুগ্ধ অভিষেক আৰু মহামৃত্যুঞ্জয় জপ কৰক",
            "ৰাহু-কেতু মন্ত্ৰ জপ কৰক: 'ওঁ ৰাং ৰাহবে নমঃ'",
            "কাল সৰ্প দোষ নিবাৰণ পূজা কৰাওক",
            "সোমবাৰে উপবাস ৰাখক",
        ],
    },
    "pitra_dosha": {
        "name": "পিতৃ দোষ",
        "icon": "🕉️",
        "severity_levels": ["অনুপস্থিত", "সামান্য", "মধ্যম", "তীব্ৰ", "অতি তীব্ৰ"],
        "description": "সূৰ্য্য ৰাহু/কেতু বা শনিৰ সৈতে যুক্ত হ'লে, ৰাহু নৱম ভাৱত থাকিলে, বা নৱমপতি ৰাহু-কেতুৰ দ্বাৰা পীড়িত হ'লে পিতৃ দোষ হয়।",
        "remedies": [
            "পিতৃপক্ষত শ্ৰাদ্ধ আৰু তৰ্পণ কৰক",
            "প্ৰতিদিন সূৰ্য্যক জল অৰ্ঘ্য দিয়ক",
            "আঁহত গছৰ গুৰিত জল অৰ্পণ কৰক",
            "গয়াত পিণ্ডদান বা গীতা পাঠ কৰক",
            "পিতৃসকলৰ স্মৰণত দান-ধৰ্ম কৰক",
        ],
    },
    "grahan_dosha": {
        "name": "গ্ৰহণ দোষ",
        "icon": "🌑",
        "severity_levels": ["অনুপস্থিত", "সূৰ্য্য গ্ৰহণ", "চন্দ্ৰ গ্ৰহণ", "উভয় (সূৰ্য্য + চন্দ্ৰ)"],
        "description": "সূৰ্য্য বা চন্দ্ৰ ৰাহু বা কেতুৰ সৈতে একে ভাৱত/অংশত যুক্ত হ'লে গ্ৰহণ দোষ হয়। ই স্বাস্থ্যজনিত সমস্যা, মানসিক অস্থিৰতা, আৰু কৰ্মজীৱনত অনিশ্চয়তাৰ সৃষ্টি কৰিব পাৰে।",
        "remedies": [
            "গ্ৰহণৰ সময়ত মন্ত্ৰ জপ কৰক",
            "দান-পুণ্য কৰক",
            "সূৰ্য্য গ্ৰহণ দোষৰ বাবে আদিত্য হৃদয় স্তোত্ৰ পাঠ কৰক",
            "চন্দ্ৰ গ্ৰহণ দোষৰ বাবে চন্দ্ৰ গ্ৰহ মন্ত্ৰ জপ কৰক",
            "শিৱ উপাসনা কৰক",
        ],
    },
    "nadi_dosha": {
        "name": "নাড়ী দোষ",
        "icon": "🧬",
        "severity_levels": ["অনুপস্থিত", "উপস্থিত"],
        "description": "বিবাহৰ বাবে গুৰুত্বপূৰ্ণ। স্বামী-স্ত্ৰীৰ নক্ষত্ৰ একে নাড়ীত পৰিলে নাড়ী দোষ হয়।",
        "remedies": [
            "নাড়ী দোষ নিবাৰণ পূজা কৰাওক",
            "মহামৃত্যুঞ্জয় মন্ত্ৰ জপ কৰক",
            "শিৱ-পাৰ্বতীৰ উপাসনা কৰক",
        ],
    },
    "shani_dosha": {
        "name": "শনি দোষ (সাড়ে সাতী / ঢৈয়া)",
        "icon": "🪐",
        "severity_levels": ["অনুপস্থিত", "সামান্য", "মধ্যম", "তীব্ৰ", "অতি তীব্ৰ"],
        "description": "বৰ্তমান গোচৰত শনি গ্ৰহ জন্ম চন্দ্ৰ ৰাশিৰ পৰা দ্বাদশ, প্ৰথম বা দ্বিতীয়ত থাকিলে সাড়ে সাতী, আৰু চতুৰ্থ বা অষ্টমত থাকিলে শনি ঢৈয়া হয়।",
        "remedies": [
            "শনিবাৰে হনুমান মন্দিৰ দৰ্শন কৰক",
            "তিল তেলৰ দীপ জ্বলাওক",
            "শনি মন্ত্ৰ জপ কৰক: 'ওঁ শং শনৈশ্চৰায় নমঃ'",
            "ক'লা বস্ত্ৰ আৰু তিল দান কৰক",
            "শনি চালিচা বা দশৰথ কৃত শনি স্তোত্ৰ পাঠ কৰক",
        ],
    },
    "guru_chandal_dosha": {
        "name": "গুৰু-চাণ্ডাল দোষ",
        "icon": "⚡",
        "severity_levels": ["অনুপস্থিত", "সামান্য", "মধ্যম", "তীব্ৰ", "অতি তীব্ৰ"],
        "description": "বৃহস্পতি গ্ৰহ ৰাহু অথবা কেতুৰ সৈতে যুক্ত হ'লে গুৰু-চাণ্ডাল দোষ/যোগ হয়। ইয়াৰ ফলত বিশেষকৈ জন্মৰ পৰা ৭ বছৰ বয়সলৈকে ঘৰখনৰ গুৰু (অভিভাৱক/গুৰুজন)ৰ ক্ষেত্ৰত সমস্যা আহিব পাৰে। তদুপৰি বৃহস্পতি + কেতু যুক্ত হ'লে ব্যক্তিজন আধ্যাত্মিক জগতখনৰ ফালে অধিক আকৰ্ষিত হয় আৰু অতি বুধিয়ক হয়।",
        "remedies": [
            "বৃহস্পতিবাৰে ব্ৰত ৰাখক",
            "হালধীয়া ৰঙৰ বস্ত্ৰ পৰিধান কৰক",
            "গুৰু গ্ৰহৰ মন্ত্ৰ জপ কৰক: 'ওঁ গ্ৰাং গ্ৰীং গ্ৰৌং সঃ গুৰবে নমঃ'",
            "কল গছৰ পূজা কৰক",
            "আঁহত গছত জল অৰ্পণ কৰক",
        ],
    },
    "kemadruma_dosha": {
        "name": "কেমদ্ৰুম দোষ",
        "icon": "🌊",
        "severity_levels": ["অনুপস্থিত", "উপস্থিত"],
        "description": "চন্দ্ৰৰ দ্বিতীয় আৰু দ্বাদশ ভাৱত কোনো তাৰাগ্ৰহ (মংগল, বুধ, বৃহস্পতি, শুক্ৰ, শনি) নাথাকিলে কেমদ্ৰুম দোষ হয়; কিন্তু চন্দ্ৰৰ পৰা কেন্দ্ৰত গ্ৰহ বা লগ্নকেন্দ্ৰত শুভ গ্ৰহ থাকিলে দোষ ভংগ হয়।",
        "remedies": [
            "চন্দ্ৰ গ্ৰহৰ মন্ত্ৰ জপ কৰক: 'ওঁ শ্ৰাং শ্ৰীং শ্ৰৌং সঃ চন্দ্ৰায় নমঃ'",
            "সোমবাৰে উপবাস ৰাখক",
            "শিৱলিংগত দুগ্ধ অভিষেক কৰক",
            "শ্বেত বস্ত্ৰ আৰু চাউল দান কৰক",
        ],
    },
}


def analyze_mangal_dosha(planet_house_map: dict, planet_longitudes: dict = None,
                         planet_signs: dict = None, asc_rasi_idx: int = None) -> dict:
    """
    Analyze Mangal Dosha from Lagna (1, 4, 7, 8, 12) with Moon/Venus intensity
    and classical cancellation (Bhanga / Apavaad) rules.
    """
    mangal_house = planet_house_map.get("মংগল")
    if mangal_house is None:
        return {"present": False, "severity": 0, "houses": [], "info": DOSHA_INFO["mangal_dosha"]}

    signs, asc_idx = _derive_signs_and_asc(planet_house_map, planet_longitudes, planet_signs, asc_rasi_idx)
    mars_sign = signs.get("মংগল")
    moon_house = planet_house_map.get("চন্দ্ৰ")
    venus_house = planet_house_map.get("শুক্ৰ")
    guru_house = planet_house_map.get("বৃহস্পতি")

    in_lagna_dosha = mangal_house in MANGAL_DOSHA_HOUSES
    in_moon_dosha = moon_house is not None and ((mangal_house - moon_house) % 12) in MANGAL_DOSHA_HOUSES
    in_venus_dosha = venus_house is not None and ((mangal_house - venus_house) % 12) in MANGAL_DOSHA_HOUSES

    if not in_lagna_dosha:
        return {"present": False, "severity": 0, "houses": [], "info": DOSHA_INFO["mangal_dosha"]}

    affected_houses = [mangal_house + 1]

    # Check classical Mangal Dosha cancellations (Apavaad / Bhanga)
    cancellations = []
    if asc_idx in (3, 4):  # Cancer or Leo Lagna: Mars is Yogakaraka
        cancellations.append("কৰ্কট/সিংহ লগ্নত মংগল যোগকাৰক")
    if mars_sign in (0, 7, 9):  # Own signs (Aries, Scorpio) or Exalted (Capricorn)
        cancellations.append("মংগল স্বগৃহী বা উচ্চ ৰাশিত")

    # Classical house-sign exemptions
    house_sign_exemptions = {
        0: {0, 4, 7, 10},   # 1st house in Aries, Leo, Scorpio, Aquarius
        3: {0, 1, 6, 7},    # 4th house in Aries, Taurus, Libra, Scorpio
        6: {0, 3, 7, 9},    # 7th house in Aries, Cancer, Scorpio, Capricorn
        7: {3, 8, 9, 11},   # 8th house in Cancer, Sagittarius, Capricorn, Pisces
        11: {1, 2, 5, 6},   # 12th house in Taurus, Gemini, Virgo, Libra
    }
    if mars_sign is not None and mars_sign in house_sign_exemptions.get(mangal_house, set()):
        if "মংগল স্বগৃহী বা উচ্চ ৰাশিত" not in cancellations:
            cancellations.append("ভাৱ-ৰাশি বিশেষ নিয়ম অনুসৰি মংগল দোষ ভংগ")

    # Jupiter conjunction cancels; Jupiter aspect softens
    guru_conjunct = guru_house is not None and guru_house == mangal_house
    guru_aspects = _jupiter_aspects_house(guru_house, mangal_house)
    if guru_conjunct:
        cancellations.append("মংগল-বৃহস্পতি যুতিত দোষ ভংগ")

    if cancellations:
        return {
            "present": False,
            "severity": 0,
            "severity_text": DOSHA_INFO["mangal_dosha"]["severity_levels"][0],
            "houses": affected_houses,
            "cancelled": True,
            "cancellation_reasons": cancellations,
            "info": DOSHA_INFO["mangal_dosha"],
        }

    # Grade severity cleanly (1=Mild, 2=Moderate, 3=High, 4=Very High)
    severity = 2 if mangal_house in (6, 7) else 1  # 7th/8th stronger than 1st/4th/12th
    if in_moon_dosha:
        severity += 1
    if in_venus_dosha and mangal_house in (6, 7):
        severity += 1

    # Malefic association increases intensity; Jupiter aspect reduces by 1
    rahu_h = planet_house_map.get("ৰাহু")
    ketu_h = planet_house_map.get("কেতু")
    shani_h = planet_house_map.get("শনি")
    if mangal_house in (rahu_h, ketu_h, shani_h) and mangal_house in (6, 7):
        severity = max(severity, 3)

    if guru_aspects and not guru_conjunct:
        severity = max(1, severity - 1)

    severity = max(1, min(severity, 4))
    reasons = [f"লগ্নৰ পৰা {mangal_house + 1}ম ভাৱত মংগল"]
    if in_moon_dosha:
        reasons.append(f"চন্দ্ৰৰ পৰা {((mangal_house - moon_house) % 12) + 1}ম ভাৱতো মংগল")
    if guru_aspects:
        reasons.append("বৃহস্পতিৰ দৃষ্টিত প্ৰভাৱ কিছু লঘু")

    return {
        "present": True,
        "severity": severity,
        "severity_text": DOSHA_INFO["mangal_dosha"]["severity_levels"][severity],
        "houses": affected_houses,
        "reasons": reasons,
        "info": DOSHA_INFO["mangal_dosha"],
    }


def analyze_kaal_sarp_dosha(planet_house_map: dict, planet_longitudes: dict) -> dict:
    """
    Check Kaal Sarp Dosha: ALL 7 physical planets (Sun..Saturn) must lie on
    ONE side of the Rahu-Ketu axis (no spurious partial 5/6-planet trigger).
    """
    if not planet_longitudes:
        return {"present": False, "severity": 0, "info": DOSHA_INFO["kaal_sarp_dosha"]}

    rahu_lon = planet_longitudes.get("ৰাহু")
    ketu_lon = planet_longitudes.get("কেতু")
    if rahu_lon is None:
        return {"present": False, "severity": 0, "info": DOSHA_INFO["kaal_sarp_dosha"]}
    if ketu_lon is None:
        ketu_lon = (rahu_lon + 180.0) % 360.0

    all_planets = ["ৰবি", "চন্দ্ৰ", "মংগল", "বুধ", "বৃহস্পতি", "শুক্ৰ", "শনি"]

    # Measure forward relative distance from Rahu in [0, 360)
    # Semicircle A (Rahu -> Ketu): 0 <= rel <= 180
    # Semicircle B (Ketu -> Rahu): 180 <= rel < 360 or rel == 0
    in_rk = []
    in_kr = []
    outside_rk = False
    outside_kr = False

    # Small tolerance (~1 deg) handles boundary conjunction right on node
    BOUNDARY_ORB = 1.0
    for p_name in all_planets:
        p_lon = planet_longitudes.get(p_name)
        if p_lon is None:
            return {"present": False, "severity": 0, "info": DOSHA_INFO["kaal_sarp_dosha"]}
        rel = (p_lon - rahu_lon) % 360.0
        # Check if clearly in Rahu->Ketu half (between 1 and 179 deg)
        if BOUNDARY_ORB < rel < (180.0 - BOUNDARY_ORB):
            in_rk.append(p_name)
            outside_kr = True
        # Check if clearly in Ketu->Rahu half (between 181 and 359 deg)
        elif (180.0 + BOUNDARY_ORB) < rel < (360.0 - BOUNDARY_ORB):
            in_kr.append(p_name)
            outside_rk = True
        else:
            # Within 1 deg of Rahu or Ketu: check houses to resolve or treat boundary
            p_h = planet_house_map.get(p_name)
            r_h = planet_house_map.get("ৰাহু")
            k_h = planet_house_map.get("কেতু")
            in_rk.append(p_name)
            in_kr.append(p_name)
            # Boundary planet does not alone break either side if remaining planets are all on one side
            if p_h not in (r_h, k_h):
                if rel < 180.0:
                    outside_kr = True
                else:
                    outside_rk = True

    hemmed_rk = (not outside_rk) and len(in_rk) == len(all_planets)
    hemmed_kr = (not outside_kr) and len(in_kr) == len(all_planets)

    if not (hemmed_rk or hemmed_kr):
        return {"present": False, "severity": 0, "info": DOSHA_INFO["kaal_sarp_dosha"]}

    # Check if Lagna is also on the same hemmed side
    lagna_lon = planet_longitudes.get("লগ্ন")
    lagna_inside = True
    if lagna_lon is not None:
        l_rel = (lagna_lon - rahu_lon) % 360.0
        if hemmed_rk and 180.0 < l_rel < 360.0:
            lagna_inside = False
        elif hemmed_kr and 0.0 < l_rel < 180.0:
            lagna_inside = False

    rahu_house = planet_house_map.get("ৰাহু", 0)
    kaal_sarp_type = KAAL_SARP_NAMES.get(rahu_house % 12, "কাল সৰ্প")
    severity = 3 if lagna_inside else 2
    direction_note = "উদিত/পূৰ্ণ (লগ্ন সহ)" if lagna_inside else "আংশিক লঘু (লগ্ন বিপৰীত দিশত)"

    return {
        "present": True,
        "severity": severity,
        "severity_text": DOSHA_INFO["kaal_sarp_dosha"]["severity_levels"][severity],
        "kaal_sarp_type": kaal_sarp_type,
        "planets_between": all_planets,
        "reasons": [f"{kaal_sarp_type} — {direction_note}"],
        "info": DOSHA_INFO["kaal_sarp_dosha"],
    }


def analyze_pitra_dosha(planet_house_map: dict, planet_longitudes: dict = None,
                        planet_signs: dict = None, asc_rasi_idx: int = None) -> dict:
    """
    Analyze Pitra Dosha:
    1. Sun conjunct Rahu or Ketu
    2. Sun conjunct Saturn
    3. Rahu in 9th house
    4. 9th House Lord conjunct Rahu or Ketu
    """
    signs, asc_idx = _derive_signs_and_asc(planet_house_map, planet_longitudes, planet_signs, asc_rasi_idx)

    sun_house = planet_house_map.get("ৰবি")
    rahu_house = planet_house_map.get("ৰাহু")
    ketu_house = planet_house_map.get("কেতু")
    shani_house = planet_house_map.get("শনি")

    sun_lon = planet_longitudes.get("ৰবি") if planet_longitudes else None
    rahu_lon = planet_longitudes.get("ৰাহু") if planet_longitudes else None
    ketu_lon = planet_longitudes.get("কেতু") if planet_longitudes else None
    shani_lon = planet_longitudes.get("শনি") if planet_longitudes else None

    reasons = []
    score = 0

    if sun_house is not None and rahu_house is not None and sun_house == rahu_house:
        orb = _angular_orb(sun_lon, rahu_lon)
        reasons.append("সূৰ্য্য-ৰাহু যুতি")
        score += 2 if (orb is not None and orb <= 12.0) else 1

    if sun_house is not None and ketu_house is not None and sun_house == ketu_house:
        orb = _angular_orb(sun_lon, ketu_lon)
        reasons.append("সূৰ্য্য-কেতু যুতি")
        score += 2 if (orb is not None and orb <= 12.0) else 1

    if sun_house is not None and shani_house is not None and sun_house == shani_house:
        orb = _angular_orb(sun_lon, shani_lon)
        reasons.append("সূৰ্য্য-শনি যুতি")
        score += 1 if (orb is None or orb > 15.0) else 2

    if rahu_house == 8:  # 9th house (0-indexed)
        reasons.append("ৰাহু নৱম ভাৱত")
        score += 1

    if asc_idx is not None:
        lord_9 = SIGN_LORDS[(asc_idx + 8) % 12]
        h_lord_9 = planet_house_map.get(lord_9)
        if h_lord_9 is not None and (h_lord_9 == rahu_house or h_lord_9 == ketu_house):
            reasons.append("নৱমপতি ৰাহু/কেতুৰ সৈতে যুক্ত")
            score += 1

    present = len(reasons) > 0
    if not present:
        severity = 0
    elif score >= 4:
        severity = 3
    elif score >= 2:
        severity = 2
    else:
        severity = 1

    return {
        "present": present,
        "severity": severity,
        "severity_text": DOSHA_INFO["pitra_dosha"]["severity_levels"][severity],
        "reasons": reasons,
        "info": DOSHA_INFO["pitra_dosha"],
    }


def analyze_grahan_dosha(planet_house_map: dict, planet_longitudes: dict = None) -> dict:
    """
    Check Grahan Dosha: Sun or Moon conjoined with Rahu or Ketu (same house, or within 15 deg).
    """
    sun_house = planet_house_map.get("ৰবি")
    moon_house = planet_house_map.get("চন্দ্ৰ")
    rahu_house = planet_house_map.get("ৰাহু")
    ketu_house = planet_house_map.get("কেতু")

    sun_lon = planet_longitudes.get("ৰবি") if planet_longitudes else None
    moon_lon = planet_longitudes.get("চন্দ্ৰ") if planet_longitudes else None
    rahu_lon = planet_longitudes.get("ৰাহু") if planet_longitudes else None
    ketu_lon = planet_longitudes.get("কেতু") if planet_longitudes else None

    solar_eclipse = False
    lunar_eclipse = False
    reasons = []

    if sun_house is not None:
        if sun_house == rahu_house or (sun_lon is not None and rahu_lon is not None and _angular_orb(sun_lon, rahu_lon) <= 15.0):
            solar_eclipse = True
            reasons.append("সূৰ্য্য-ৰাহু গ্ৰহণ যোগ")
        elif sun_house == ketu_house or (sun_lon is not None and ketu_lon is not None and _angular_orb(sun_lon, ketu_lon) <= 15.0):
            solar_eclipse = True
            reasons.append("সূৰ্য্য-কেতু গ্ৰহণ যোগ")

    if moon_house is not None:
        if moon_house == rahu_house or (moon_lon is not None and rahu_lon is not None and _angular_orb(moon_lon, rahu_lon) <= 15.0):
            lunar_eclipse = True
            reasons.append("চন্দ্ৰ-ৰাহু গ্ৰহণ যোগ")
        elif moon_house == ketu_house or (moon_lon is not None and ketu_lon is not None and _angular_orb(moon_lon, ketu_lon) <= 15.0):
            lunar_eclipse = True
            reasons.append("চন্দ্ৰ-কেতু গ্ৰহণ যোগ")

    if solar_eclipse and lunar_eclipse:
        severity = 3
        grahan_type = "both"
        severity_text = DOSHA_INFO["grahan_dosha"]["severity_levels"][3]
    elif solar_eclipse:
        orb_s = min([x for x in (_angular_orb(sun_lon, rahu_lon), _angular_orb(sun_lon, ketu_lon)) if x is not None], default=20.0)
        severity = 2 if orb_s <= 15.0 else 1
        grahan_type = "solar"
        severity_text = DOSHA_INFO["grahan_dosha"]["severity_levels"][1]
    elif lunar_eclipse:
        orb_m = min([x for x in (_angular_orb(moon_lon, rahu_lon), _angular_orb(moon_lon, ketu_lon)) if x is not None], default=20.0)
        severity = 3 if orb_m <= 12.0 else 2
        grahan_type = "lunar"
        severity_text = DOSHA_INFO["grahan_dosha"]["severity_levels"][2]
    else:
        severity = 0
        grahan_type = "none"
        severity_text = DOSHA_INFO["grahan_dosha"]["severity_levels"][0]

    return {
        "present": solar_eclipse or lunar_eclipse,
        "severity": severity,
        "severity_text": severity_text,
        "grahan_type": grahan_type,
        "preserve_severity_text": True,
        "solar_eclipse": solar_eclipse,
        "lunar_eclipse": lunar_eclipse,
        "reasons": reasons,
        "info": DOSHA_INFO["grahan_dosha"],
    }


def analyze_shani_dosha(planet_house_map: dict, moon_house: int,
                        planet_longitudes: dict = None,
                        transit_saturn_rasi: int = None) -> dict:
    """
    Check Shani Sade Sati / Dhaiya using CURRENT TRANSIT SATURN relative to NATAL MOON SIGN.
    """
    signs, _ = _derive_signs_and_asc(planet_house_map, planet_longitudes)
    moon_rasi_idx = signs.get("চন্দ্ৰ")
    if moon_rasi_idx is None:
        return {"present": False, "severity": 0, "phase": "Not Running", "info": DOSHA_INFO["shani_dosha"]}

    if transit_saturn_rasi is None:
        transit_saturn_rasi = _current_transit_saturn_rasi()

    # Fallback cleanly if ephemeris unavailable
    if transit_saturn_rasi is None:
        shani_rasi = signs.get("শনি")
        if shani_rasi is None:
            return {"present": False, "severity": 0, "phase": "Not Running", "info": DOSHA_INFO["shani_dosha"]}
        transit_saturn_rasi = shani_rasi

    relative = (transit_saturn_rasi - moon_rasi_idx) % 12

    if relative == 11:  # 12th from Moon
        severity = 2
        phase = "Rising"
        severity_text = "সাড়ে সাতী (উদীয়মান)"
    elif relative == 0:  # 1st from Moon
        severity = 3
        phase = "Peak"
        severity_text = "সাড়ে সাতী (শীৰ্ষ চৰণ)"
    elif relative == 1:  # 2nd from Moon
        severity = 2
        phase = "Setting"
        severity_text = "সাড়ে সাতী (অস্তগামী)"
    elif relative == 3:  # 4th from Moon
        severity = 1
        phase = "Dhaiya"
        severity_text = "শনি ঢৈয়া (চতুৰ্থ)"
    elif relative == 7:  # 8th from Moon
        severity = 2
        phase = "Dhaiya"
        severity_text = "শনি ঢৈয়া (অষ্টম)"
    else:
        return {
            "present": False,
            "severity": 0,
            "phase": "Not Running",
            "severity_text": DOSHA_INFO["shani_dosha"]["severity_levels"][0],
            "info": DOSHA_INFO["shani_dosha"],
        }

    return {
        "present": True,
        "severity": severity,
        "severity_text": severity_text,
        "phase": phase,
        "relative_house_from_moon": relative + 1,
        "preserve_severity_text": True,
        "info": DOSHA_INFO["shani_dosha"],
    }


def analyze_guru_chandal_dosha(planet_house_map: dict, planet_longitudes: dict = None,
                               planet_signs: dict = None) -> dict:
    """
    Check Guru-Chandal Dosha:
    - Formed when Jupiter is conjoined with Rahu OR Ketu (same house/sign).
    - Especially impacts family Guru / mentor / childhood elders up to ~7 years.
    - Jupiter + Ketu additionally bestows strong spiritual inclination and sharp intelligence.
    """
    signs, _ = _derive_signs_and_asc(planet_house_map, planet_longitudes, planet_signs)
    guru_house = planet_house_map.get("বৃহস্পতি")
    rahu_house = planet_house_map.get("ৰাহু")
    ketu_house = planet_house_map.get("কেতু")
    guru_sign = signs.get("বৃহস্পতি")

    guru_lon = planet_longitudes.get("বৃহস্পতি") if planet_longitudes else None
    rahu_lon = planet_longitudes.get("ৰাহু") if planet_longitudes else None
    ketu_lon = planet_longitudes.get("কেতু") if planet_longitudes else None

    guru_strong = guru_sign in _OWN_SIGNS.get("বৃহস্পতি", []) or guru_sign == _EXALTATION_SIGNS.get("বৃহস্পতি")
    guru_debil = guru_sign == _DEBILITATION_SIGNS.get("বৃহস্পতি")

    present = False
    severity = 0
    reasons = []

    if guru_house is not None and rahu_house is not None and guru_house == rahu_house:
        present = True
        orb = _angular_orb(guru_lon, rahu_lon)
        reasons.append("বৃহস্পতি-ৰাহু যুতি (৭ বছৰলৈকে ঘৰুৱা গুৰুৰ ক্ষেত্ৰত সাৱধানতা)")
        if guru_debil:
            severity = 3
        elif guru_strong or (orb is not None and orb > 15.0):
            severity = 1
        else:
            severity = 2
    elif guru_house is not None and ketu_house is not None and guru_house == ketu_house:
        present = True
        orb = _angular_orb(guru_lon, ketu_lon)
        reasons.append("বৃহস্পতি-কেতু যুতি (আধ্যাত্মিক জগতৰ প্ৰতি আকৰ্ষণ আৰু অতি বুধিয়ক • ৭ বছৰলৈকে ঘৰুৱা গুৰুৰ ক্ষেত্ৰত সাৱধানতা)")
        if guru_debil:
            severity = 2
        elif (not guru_strong) and (orb is None or orb <= 15.0):
            severity = 2
        else:
            severity = 1

    return {
        "present": present,
        "severity": severity,
        "severity_text": DOSHA_INFO["guru_chandal_dosha"]["severity_levels"][severity],
        "reasons": reasons,
        "info": DOSHA_INFO["guru_chandal_dosha"],
    }


def analyze_kemadruma_dosha(planet_house_map: dict, planet_longitudes: dict = None,
                            planet_signs: dict = None, asc_rasi_idx: int = None) -> dict:
    """
    Check Kemadruma Dosha (BPHS / Phaladeepika):
    - Formed when NEITHER 2nd NOR 12th house from Moon holds any of the 5 Tara Grahas
      (Mars, Mercury, Jupiter, Venus, Saturn — excluding Sun, Rahu, Ketu).
    - Automatically CANCELLED (Kemadruma Bhanga) if:
      1. Any planet (Tara Graha or Sun) is conjunct Moon;
      2. Any Tara Graha is in a Kendra (1, 4, 7, 10) from Moon;
      3. Any natural benefic (Jupiter, Venus, Mercury) is in a Kendra from Lagna;
      4. Jupiter aspects Moon;
      5. Moon is in Own Sign (Cancer) or Exalted (Taurus) in a Kendra from Lagna.
    """
    moon_house = planet_house_map.get("চন্দ্ৰ")
    if moon_house is None:
        return {"present": False, "severity": 0, "info": DOSHA_INFO["kemadruma_dosha"]}

    signs, _ = _derive_signs_and_asc(planet_house_map, planet_longitudes, planet_signs, asc_rasi_idx)
    house_2nd = (moon_house + 1) % 12
    house_12th = (moon_house - 1) % 12

    has_2nd = any(planet_house_map.get(p) == house_2nd for p in FIVE_TARA_GRAHAS)
    has_12th = any(planet_house_map.get(p) == house_12th for p in FIVE_TARA_GRAHAS)

    if has_2nd or has_12th:
        return {
            "present": False,
            "severity": 0,
            "severity_text": DOSHA_INFO["kemadruma_dosha"]["severity_levels"][0],
            "info": DOSHA_INFO["kemadruma_dosha"],
        }

    # Check Kemadruma Bhanga (cancellation) conditions
    cancellations = []
    if any(planet_house_map.get(p) == moon_house for p in FIVE_TARA_GRAHAS + ["ৰবি"]):
        cancellations.append("চন্দ্ৰৰ সৈতে গ্ৰহৰ যুতি")

    if any(planet_house_map.get(p) is not None and ((planet_house_map[p] - moon_house) % 12) in KENDRA_HOUSES for p in FIVE_TARA_GRAHAS):
        cancellations.append("চন্দ্ৰৰ পৰা কেন্দ্ৰত গ্ৰহ অৱস্থান (গজকেশৰী/কেন্দ্ৰ ভংগ)")

    if any(planet_house_map.get(b) in KENDRA_HOUSES for b in NATURAL_BENEFICS):
        cancellations.append("লগ্ন কেন্দ্ৰত শুভ গ্ৰহ")

    if _jupiter_aspects_house(planet_house_map.get("বৃহস্পতি"), moon_house):
        cancellations.append("চন্দ্ৰত বৃহস্পতিৰ শুভ দৃষ্টি")

    moon_sign = signs.get("চন্দ্ৰ")
    if moon_house in KENDRA_HOUSES and moon_sign in (1, 3):  # Exalted Taurus or Own Cancer
        cancellations.append("স্বৰাশি/উচ্চ চন্দ্ৰ কেন্দ্ৰ ভাৱত")

    if cancellations:
        return {
            "present": False,
            "severity": 0,
            "severity_text": DOSHA_INFO["kemadruma_dosha"]["severity_levels"][0],
            "cancelled": True,
            "cancellation_reasons": cancellations,
            "info": DOSHA_INFO["kemadruma_dosha"],
        }

    return {
        "present": True,
        "severity": 2,
        "severity_text": DOSHA_INFO["kemadruma_dosha"]["severity_levels"][1],
        "reasons": ["চন্দ্ৰৰ দ্বিতীয় আৰু দ্বাদশত গ্ৰহশূন্য অৱস্থা (কোনো ভংগ যোগ নাই)"],
        "info": DOSHA_INFO["kemadruma_dosha"],
    }


def get_complete_dosha_analysis(planet_house_map: dict, planet_longitudes: dict,
                                planet_signs: dict = None, asc_rasi_idx: int = None,
                                transit_saturn_rasi: int = None) -> list:
    """
    Run all classical dosha analyses and return structured results.
    """
    moon_house = planet_house_map.get("চন্দ্ৰ", 0)
    signs, asc_idx = _derive_signs_and_asc(planet_house_map, planet_longitudes, planet_signs, asc_rasi_idx)

    results = [
        {"key": "mangal_dosha", **analyze_mangal_dosha(planet_house_map, planet_longitudes, signs, asc_idx)},
        {"key": "kaal_sarp_dosha", **analyze_kaal_sarp_dosha(planet_house_map, planet_longitudes)},
        {"key": "pitra_dosha", **analyze_pitra_dosha(planet_house_map, planet_longitudes, signs, asc_idx)},
        {"key": "grahan_dosha", **analyze_grahan_dosha(planet_house_map, planet_longitudes)},
        {"key": "shani_dosha", **analyze_shani_dosha(planet_house_map, moon_house, planet_longitudes, transit_saturn_rasi)},
        {"key": "guru_chandal_dosha", **analyze_guru_chandal_dosha(planet_house_map, planet_longitudes, signs)},
        {"key": "kemadruma_dosha", **analyze_kemadruma_dosha(planet_house_map, planet_longitudes, signs, asc_idx)},
    ]

    return results
