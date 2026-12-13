"""
ধ্ৰুৱতৰা AI - যোগ বিশ্লেষণ ইঞ্জিন
Yoga Detection Engine: Pancha Mahapurusha Yogas, Raja Yogas, Dhan Yogas,
Vipareeta Raj Yogas, Chandra Yogas, Neecha Bhanga, Parvata, Kahala, Amala, Saraswati, Adhi.
"""

from dasha_engine import (
    _EXALTATION_SIGNS,
    _DEBILITATION_SIGNS,
    _OWN_SIGNS,
    _COMBUST_DEGREES,
)

YOGA_INFO = {
    "ruchaka": {
        "name": "ৰুচক যোগ (পঞ্চ মহাপুৰুষ)",
        "icon": "🛡️",
        "category": "পঞ্চ মহাপুৰুষ যোগ",
        "description": "মঙ্গল গ্ৰহ স্বৰাশিত বা উচ্চ ৰাশিত কেন্দ্ৰ ভাৱত (১,৪,৭,১০) অৱস্থান কৰিলে ৰুচক যোগ হয়। ব্যক্তি সাহসী, পৰাক্ৰমী, আৰু নেতৃত্বগুণ সম্পন্ন হয়।",
        "effect": "সামৰিক/প্ৰশাসনিক ক্ষেত্ৰত সফলতা, ধন-সম্পত্তি, আৰু উচ্চ পদ প্ৰাপ্তি।",
    },
    "bhadra": {
        "name": "ভদ্ৰ যোগ (পঞ্চ মহাপুৰুষ)",
        "icon": "💎",
        "category": "পঞ্চ মহাপুৰুষ যোগ",
        "description": "বুধ গ্ৰহ স্বৰাশিত বা উচ্চ ৰাশিত কেন্দ্ৰ ভাৱত অৱস্থান কৰিলে ভদ্ৰ যোগ হয়। ব্যক্তি বুদ্ধিমান, বিদ্বান, আৰু বাক্পটু হয়।",
        "effect": "শিক্ষা, বাণিজ্য, আৰু যোগাযোগ ক্ষেত্ৰত অসাধাৰণ সফলতা।",
    },
    "hamsa": {
        "name": "হংস যোগ (পঞ্চ মহাপুৰুষ)",
        "icon": "🦢",
        "category": "পঞ্চ মহাপুৰুষ যোগ",
        "description": "বৃহস্পতি গ্ৰহ স্বৰাশিত বা উচ্চ ৰাশিত কেন্দ্ৰ ভাৱত অৱস্থান কৰিলে হংস যোগ হয়। ব্যক্তি জ্ঞানী, ধাৰ্মিক, আৰু পৰোপকাৰী হয়।",
        "effect": "আধ্যাত্মিক জ্ঞান, শিক্ষকতা, আৰু ধৰ্মীয় ক্ষেত্ৰত উচ্চ সন্মান।",
    },
    "malavya": {
        "name": "মালব্য যোগ (পঞ্চ মহাপুৰুষ)",
        "icon": "💫",
        "category": "পঞ্চ মহাপুৰুষ যোগ",
        "description": "শুক্ৰ গ্ৰহ স্বৰাশিত বা উচ্চ ৰাশিত কেন্দ্ৰ ভাৱত অৱস্থান কৰিলে মালব্য যোগ হয়। ব্যক্তি সুন্দৰ, কলাপ্ৰিয়, আৰু বিলাসী হয়।",
        "effect": "কলা, সংগীত, আৰু বিলাসী জীৱন; ধন-সম্পত্তি আৰু সুখ।",
    },
    "sasa": {
        "name": "শশ যোগ (পঞ্চ মহাপুৰুষ)",
        "icon": "👑",
        "category": "পঞ্চ মহাপুৰুষ যোগ",
        "description": "শনি গ্ৰহ স্বৰাশিত বা উচ্চ ৰাশিত কেন্দ্ৰ ভাৱত অৱস্থান কৰিলে শশ যোগ হয়। ব্যক্তি নেতা, শাসক, আৰু দীৰ্ঘজীৱী হয়।",
        "effect": "ৰাজনীতি, প্ৰশাসন, আৰু নেতৃত্বত অসাধাৰণ সফলতা।",
    },
    "gajakesari": {
        "name": "গজকেশৰী যোগ",
        "icon": "🐘",
        "category": "শুভ যোগ",
        "description": "বৃহস্পতি চন্দ্ৰৰ পৰা কেন্দ্ৰ ভাৱত (১,৪,৭,১০) বলৱান অৱস্থাত (নীচ/অস্ত নহয়) থাকিলে গজকেশৰী যোগ হয়। ব্যক্তি যশস্বী, ধনৱান, আৰু প্ৰভাৱশালী হয়।",
        "effect": "খ্যাতি, সন্মান, আৰু সামাজিক প্ৰভাৱ।",
    },
    "budhaditya": {
        "name": "বুধাদিত্য যোগ",
        "icon": "☀️",
        "category": "শুভ যোগ",
        "description": "সূৰ্য্য আৰু বুধ একত্ৰিত হ'লে (বুধ অস্ত বা নীচ নহ'লে) বুধাদিত্য যোগ হয়। ব্যক্তি অত্যন্ত বুদ্ধিমান, শিক্ষিত, আৰু প্ৰশাসনিক দক্ষতা সম্পন্ন হয়।",
        "effect": "উচ্চ শিক্ষা, প্ৰশাসনিক পদ, আৰু বুদ্ধিভিত্তিক সফলতা।",
    },
    "lakshmi": {
        "name": "লক্ষ্মী যোগ",
        "icon": "💰",
        "category": "ধন যোগ",
        "description": "নৱমপতি স্বগৃহী বা উচ্চ হৈ কেন্দ্ৰ/ত্ৰিকোণত থাকি লগ্নপতি বলৱান হ'লে, অথবা লগ্নপতি-নৱমপতিৰ শুভ সম্পৰ্ক হ'লে লক্ষ্মী যোগ হয়।",
        "effect": "অপৰিসীম ধন-সম্পত্তি, ভাগ্যোদয়, আৰু ব্যৱসায়িক সফলতা।",
    },
    "vipareeta_raja": {
        "name": "বিপৰীত ৰাজযোগ",
        "icon": "🔄",
        "category": "ৰাজযোগ",
        "description": "৬, ৮ বা ১২ ভাৱৰ অধিপতি গ্ৰহ ৬, ৮ বা ১২ ভাৱত অৱস্থান কৰিলে (আৰু লগ্নপতি সুস্থিৰ হ'লে) বিপৰীত ৰাজযোগ (হৰ্ষ/সৰলা/বিমলা) হয়।",
        "effect": "সংকটৰ পিছত বৃহৎ সফলতা, শত্ৰুৰ ওপৰত বিজয়।",
    },
    "dhana": {
        "name": "ধন যোগ",
        "icon": "💵",
        "category": "ধন যোগ",
        "description": "ধন (২য়) বা লাভ (১১শ) ভাৱৰ অধিপতিৰ ১ম, ২য়, ৫ম, ৯ম বা ১১শ ভাৱৰ অধিপতিৰ সৈতে শুভ যুতি, পৰস্পৰ দৃষ্টি বা ৰাশি বিনিময় হ'লে ধন যোগ হয়।",
        "effect": "স্থিৰ আৰ্থিক অৱস্থা, সম্পত্তি, আৰু ধনাগম।",
    },
    "raja": {
        "name": "ৰাজযোগ",
        "icon": "👑",
        "category": "ৰাজযোগ",
        "description": "কেন্দ্ৰ (১,৪,৭,১০) আৰু ত্ৰিকোণ (১,৫,৯) ভাৱৰ অধিপতিৰ যুতি, পৰস্পৰ দৃষ্টি বা ৰাশি বিনিময় (অথবা কেন্দ্ৰ/ত্ৰিকোণত যোগকাৰক গ্ৰহ) হ'লে ৰাজযোগ হয়।",
        "effect": "উচ্চ প্ৰশাসনিক পদ, ৰাজনৈতিক সফলতা, ক্ষমতা।",
    },
    "neecha_bhanga": {
        "name": "নীচভংগ ৰাজযোগ",
        "icon": "🦅",
        "category": "ৰাজযোগ",
        "description": "কোনো গ্ৰহ নীচ ৰাশিত থাকি তাৰ ৰাশিপতি বা উক্ত ৰাশিত উচ্চ হোৱা গ্ৰহ লগ্ন বা চন্দ্ৰৰ পৰা কেন্দ্ৰত থাকিলে নীচভংগ ৰাজযোগ হয়।",
        "effect": "প্ৰাৰম্ভিক সংগ্ৰামৰ পিছত অসাধাৰণ উত্থান আৰু ৰাজ্যসম সন্মান।",
    },
    "sunapha": {
        "name": "সুনফা যোগ",
        "icon": "🌙",
        "category": "চন্দ্ৰ যোগ",
        "description": "চন্দ্ৰৰ দ্বিতীয় ভাৱত সূৰ্য্য, ৰাহু, কেতু বাদে আন গ্ৰহ (মংগল, বুধ, বৃহস্পতি, শুক্ৰ বা শনি) থাকিলে সুনফা যোগ হয়।",
        "effect": "স্ব-উপাৰ্জিত ধন, বুদ্ধি, আৰু সামাজিক সন্মান।",
    },
    "anapha": {
        "name": "অনফা যোগ",
        "icon": "🌙",
        "category": "চন্দ্ৰ যোগ",
        "description": "চন্দ্ৰৰ দ্বাদশ ভাৱত সূৰ্য্য, ৰাহু, কেতু বাদে আন তাৰাগ্ৰহ থাকিলে অনফা যোগ হয়। ব্যক্তি সুস্থ, আকৰ্ষণীয়, আৰু সফল হয়।",
        "effect": "উত্তম স্বাস্থ্য, খ্যাতি, আৰু আকৰ্ষণীয় ব্যক্তিত্ব।",
    },
    "durudhara": {
        "name": "দুৰুধৰা যোগ",
        "icon": "🌙",
        "category": "চন্দ্ৰ যোগ",
        "description": "চন্দ্ৰৰ উভয় পাৰ্শ্বত (২য় আৰু ১২শ ভাৱত) তাৰাগ্ৰহ (ৰবি, ৰাহু, কেতু বাদে) থাকিলে দুৰুধৰা যোগ হয়।",
        "effect": "অপৰিসীম ধন, বাহন-সম্পত্তি, প্ৰভাৱ, আৰু সফলতা।",
    },
    "chandra_mangala": {
        "name": "চন্দ্ৰ-মংগল যোগ",
        "icon": "🌕",
        "category": "ধন যোগ",
        "description": "চন্দ্ৰ আৰু মংগল একত্ৰিত হ'লে বা পৰস্পৰ সপ্তম দৃষ্টিত থাকিলে চন্দ্ৰ-মংগল যোগ হয়।",
        "effect": "আৰ্থিক দক্ষতা, সাহস, ব্যৱসায়িক উন্নতি।",
    },
    "vasumati": {
        "name": "বসুমতী যোগ",
        "icon": "💎",
        "category": "ধন যোগ",
        "description": "সকলো শুভ গ্ৰহ (বুধ, বৃহস্পতি, শুক্ৰ) লগ্ন বা চন্দ্ৰৰ পৰা উপচয় ভাৱত (৩, ৬, ১০, ১১) অৱস্থান কৰিলে বসুমতী যোগ হয়।",
        "effect": "স্থাৱৰ সম্পত্তি, ধন-ধান্য, আৰু আজীৱন সুখ-সমৃদ্ধি।",
    },
    "amala": {
        "name": "অমলা যোগ",
        "icon": "✨",
        "category": "শুভ যোগ",
        "description": "লগ্ন বা চন্দ্ৰৰ পৰা দশম ভাৱত অশুভ গ্ৰহবিহীন কেৱল শুভ গ্ৰহ অৱস্থান কৰিলে অমলা যোগ হয়। ব্যক্তি সৎ, দানশীল, আৰু যশস্বী হয়।",
        "effect": "স্থায়ী সন্মান, পৱিত্ৰ কীৰ্তি, আৰু কৰ্মক্ষেত্ৰত সফলতা।",
    },
    "parvata": {
        "name": "পৰ্বত যোগ",
        "icon": "⛰️",
        "category": "শুভ যোগ",
        "description": "কেন্দ্ৰ ভাৱত শুভ গ্ৰহ, ৬ষ্ঠ আৰু ৮ম ভাৱ অশুভ গ্ৰহমুক্ত, আৰু লগ্নপতি বলৱান হ'লে পৰ্বত যোগ হয়।",
        "effect": "ধন, উচ্চ জ্ঞান, প্ৰশাসনিক ক্ষমতা, আৰু সৌভাগ্য।",
    },
    "kahala": {
        "name": "কহল যোগ",
        "icon": "🎯",
        "category": "শুভ যোগ",
        "description": "চতুৰ্থ আৰু নৱম ভাৱৰ অধিপতি পৰস্পৰ কেন্দ্ৰত থাকি লগ্নপতি বলৱান হ'লে কহল যোগ হয়। ব্যক্তি সাহসী আৰু পৰাক্ৰমী হয়।",
        "effect": "অসীম সাহস, নেতৃত্ব, আৰু ভূমি-সম্পত্তি লাভ।",
    },
    "saraswati": {
        "name": "সৰস্বতী যোগ",
        "icon": "📚",
        "category": "শুভ যোগ",
        "description": "বুধ, বৃহস্পতি আৰু শুক্ৰ কেন্দ্ৰ, ত্ৰিকোণ বা দ্বিতীয় ভাৱত থাকি বৃহস্পতি স্বৰাশি, উচ্চ বা মিত্ৰ ৰাশিত বলৱান হ'লে সৰস্বতী যোগ হয়।",
        "effect": "অসাধাৰণ পাণ্ডিত্য, কলা-সাহিত্য, সংগীত, আৰু উচ্চ শিক্ষাত খ্যাতি।",
    },
    "adhi": {
        "name": "অধি যোগ",
        "icon": "🌟",
        "category": "শুভ যোগ",
        "description": "চন্দ্ৰৰ ৬ষ্ঠ, ৭ম আৰু ৮ম ভাৱত শুভ গ্ৰহ (বুধ, বৃহস্পতি, শুক্ৰ) অশুভ গ্ৰহৰ মিশ্ৰণ নোহোৱাকৈ অৱস্থান কৰিলে অধি যোগ হয়।",
        "effect": "নেতৃত্ব, শত্ৰু জয়, উত্তম স্বাস্থ্য, আৰু সুখময় জীৱন।",
    },
}

# Planet ownerships (sign lords)
SIGN_LORDS = {
    0: "মংগল", 1: "শুক্ৰ", 2: "বুধ", 3: "চন্দ্ৰ",
    4: "ৰবি", 5: "বুধ", 6: "শুক্ৰ", 7: "মংগল",
    8: "বৃহস্পতি", 9: "শনি", 10: "শনি", 11: "বৃহস্পতি",
}

EXALTATION_SIGNS = dict(_EXALTATION_SIGNS)
DEBILITATION_SIGNS = dict(_DEBILITATION_SIGNS)
OWN_SIGNS = dict(_OWN_SIGNS)

KENDRA = [0, 3, 6, 9]       # 1,4,7,10 (0-indexed)
TRIKONA = [0, 4, 8]         # 1,5,9 (0-indexed)
UPACHAYA = [2, 5, 9, 10]    # 3,6,10,11 (0-indexed)
DUSTHANA = [5, 7, 11]       # 6,8,12 (0-indexed)

FIVE_TARA_GRAHAS = ["মংগল", "বুধ", "বৃহস্পতি", "শুক্ৰ", "শনি"]
NATURAL_BENEFICS = ["বৃহস্পতি", "শুক্ৰ", "বুধ"]
NATURAL_MALEFICS = ["শনি", "মংগল", "ৰবি", "ৰাহু", "কেতু"]

# Jupiter friendly signs (Aries 0, Leo 4, Scorpio 7 + Own 8,11 + Exalt 3)
JUPITER_GOOD_SIGNS = {0, 3, 4, 7, 8, 11}


def get_house_lord(house_idx: int) -> str:
    """Get the lord of a zodiac sign (0-indexed)"""
    return SIGN_LORDS[house_idx % 12]


def is_kendra(house_idx: int) -> bool:
    return house_idx in KENDRA


def is_trikona(house_idx: int) -> bool:
    return house_idx in TRIKONA


def is_own_sign(planet: str, sign_idx: int) -> bool:
    return sign_idx in OWN_SIGNS.get(planet, [])


def is_exalted(planet: str, sign_idx: int) -> bool:
    return EXALTATION_SIGNS.get(planet) == sign_idx


def is_debilitated(planet: str, sign_idx: int) -> bool:
    return DEBILITATION_SIGNS.get(planet) == sign_idx


def _is_combust(planet: str, planet_longitudes: dict = None) -> bool:
    """Return True if planet is within classical combustion orb of the Sun."""
    if not planet_longitudes or planet in ("ৰবি", "ৰাহু", "কেতু", "লগ্ন"):
        return False
    sun_lon = planet_longitudes.get("ৰবি")
    p_lon = planet_longitudes.get(planet)
    if sun_lon is None or p_lon is None:
        return False
    orb = abs((p_lon % 360.0) - (sun_lon % 360.0))
    orb = min(orb, 360.0 - orb)
    limit = _COMBUST_DEGREES.get(planet)
    if planet == "বুধ":
        limit = _COMBUST_DEGREES.get("বুধ_বক্ৰি", 13)
    return limit is not None and orb < limit


def _planet_aspects(planet: str, from_house: int, to_house: int) -> bool:
    """Return True if planet casts Vedic aspect from from_house onto to_house."""
    if from_house is None or to_house is None or from_house == to_house:
        return False
    diff = (to_house - from_house) % 12
    if diff == 6:  # 7th aspect for all planets
        return True
    if planet == "মংগল" and diff in (3, 7):      # 4th, 8th
        return True
    if planet == "বৃহস্পতি" and diff in (4, 8):   # 5th, 9th
        return True
    if planet == "শনি" and diff in (2, 9):        # 3rd, 10th
        return True
    return False


def _are_mutually_aspecting(p1: str, h1: int, p2: str, h2: int) -> bool:
    return _planet_aspects(p1, h1, h2) and _planet_aspects(p2, h2, h1)


def _are_in_parivartana(p1: str, p2: str, planet_signs: dict) -> bool:
    """Sign exchange between two distinct planets."""
    if p1 == p2:
        return False
    s1 = planet_signs.get(p1)
    s2 = planet_signs.get(p2)
    return s1 is not None and s2 is not None and (s1 in OWN_SIGNS.get(p2, [])) and (s2 in OWN_SIGNS.get(p1, []))


def _has_neecha_bhanga(planet: str, planet_signs: dict, planet_houses: dict) -> bool:
    """Check whether a debilitated planet achieves classical Neecha Bhanga."""
    sign = planet_signs.get(planet)
    if sign is None or not is_debilitated(planet, sign):
        return False
    moon_h = planet_houses.get("চন্দ্ৰ")
    p_h = planet_houses.get(planet)

    debil_lord = SIGN_LORDS[sign]
    debil_lord_h = planet_houses.get(debil_lord)

    exalt_planet_in_sign = next((pl for pl, es in EXALTATION_SIGNS.items() if es == sign), None)
    exalt_planet_h = planet_houses.get(exalt_planet_in_sign) if exalt_planet_in_sign else None

    # Exaltation sign lord of this planet
    exalt_sign_of_p = EXALTATION_SIGNS.get(planet)
    exalt_lord_of_p = SIGN_LORDS[exalt_sign_of_p] if exalt_sign_of_p is not None else None
    exalt_lord_h = planet_houses.get(exalt_lord_of_p) if exalt_lord_of_p else None

    def _in_kendra_lagna_or_moon(h):
        if h is None:
            return False
        if h in KENDRA:
            return True
        return moon_h is not None and ((h - moon_h) % 12) in KENDRA

    if _in_kendra_lagna_or_moon(debil_lord_h):
        return True
    if _in_kendra_lagna_or_moon(exalt_planet_h):
        return True
    if _in_kendra_lagna_or_moon(exalt_lord_h):
        return True
    if debil_lord_h is not None and p_h is not None:
        if debil_lord_h == p_h or _planet_aspects(debil_lord, debil_lord_h, p_h):
            return True
    return False


def _is_planet_functional_or_strong(planet: str, planet_signs: dict, planet_houses: dict,
                                    planet_longitudes: dict = None) -> bool:
    """Planet has usable strength (not combust, and not uncancelled-debilitated)."""
    sign = planet_signs.get(planet)
    if _is_combust(planet, planet_longitudes):
        return False
    if sign is not None and is_debilitated(planet, sign) and not _has_neecha_bhanga(planet, planet_signs, planet_houses):
        return False
    return True


def _build_house_lords(asc_sign: int) -> dict:
    return {h: SIGN_LORDS[(asc_sign + h) % 12] for h in range(12)}


def _is_lord_strong(planet: str, planet_signs: dict, planet_houses: dict) -> bool:
    """Check if Lagna lord (or key lord) is placed strongly."""
    sign = planet_signs.get(planet)
    house = planet_houses.get(planet)
    if sign is None or house is None:
        return False
    if is_debilitated(planet, sign) and not _has_neecha_bhanga(planet, planet_signs, planet_houses):
        return False
    return (
        is_own_sign(planet, sign)
        or is_exalted(planet, sign)
        or house in KENDRA
        or house in TRIKONA
    )


def detect_pancha_mahapurusha(planet_signs: dict, planet_houses: dict,
                              planet_longitudes: dict = None) -> list:
    """Detect Pancha Mahapurusha Yogas (non-combust own/exalted planet in Lagna Kendra)."""
    yogas = []
    configs = [
        ("মংগল", "ruchaka"),
        ("বুধ", "bhadra"),
        ("বৃহস্পতি", "hamsa"),
        ("শুক্ৰ", "malavya"),
        ("শনি", "sasa"),
    ]
    for planet, yoga_key in configs:
        sign = planet_signs.get(planet)
        house = planet_houses.get(planet)
        if sign is not None and house is not None:
            if (is_own_sign(planet, sign) or is_exalted(planet, sign)) and is_kendra(house):
                if not _is_combust(planet, planet_longitudes):
                    yogas.append({"key": yoga_key, **YOGA_INFO[yoga_key]})
    return yogas


def detect_gajakesari(planet_houses: dict, planet_signs: dict = None,
                      planet_longitudes: dict = None) -> list:
    """Detect Gajakesari Yoga: Strong, non-combust Jupiter in Kendra (1,4,7,10) from Moon."""
    yogas = []
    moon_house = planet_houses.get("চন্দ্ৰ")
    guru_house = planet_houses.get("বৃহস্পতি")

    if moon_house is not None and guru_house is not None:
        if (guru_house - moon_house) % 12 in KENDRA:
            signs = planet_signs or {}
            if _is_planet_functional_or_strong("বৃহস্পতি", signs, planet_houses, planet_longitudes):
                yogas.append({"key": "gajakesari", **YOGA_INFO["gajakesari"]})
    return yogas


def detect_budhaditya(planet_houses: dict, planet_signs: dict = None,
                      planet_longitudes: dict = None) -> list:
    """Detect Budhaditya Yoga: Sun + Mercury conjunct without combust/uncancelled-debilitation."""
    yogas = []
    sun_house = planet_houses.get("ৰবি")
    budh_house = planet_houses.get("বুধ")
    if sun_house is not None and budh_house is not None and sun_house == budh_house:
        signs = planet_signs or {}
        if _is_planet_functional_or_strong("বুধ", signs, planet_houses, planet_longitudes):
            yogas.append({"key": "budhaditya", **YOGA_INFO["budhaditya"]})
    return yogas


def detect_chandra_yogas(planet_houses: dict) -> list:
    """
    Detect Sunapha, Anapha, Durudhara Yogas.
    Per classical Parashari rules, strictly uses the 5 Tara Grahas (excluding Sun, Rahu, Ketu).
    """
    yogas = []
    moon_house = planet_houses.get("চন্দ্ৰ")
    if moon_house is None:
        return yogas

    house_2nd = (moon_house + 1) % 12
    house_12th = (moon_house - 1) % 12

    has_2nd = any(planet_houses.get(p) == house_2nd for p in FIVE_TARA_GRAHAS)
    has_12th = any(planet_houses.get(p) == house_12th for p in FIVE_TARA_GRAHAS)

    if has_2nd and has_12th:
        yogas.append({"key": "durudhara", **YOGA_INFO["durudhara"]})
    elif has_2nd:
        yogas.append({"key": "sunapha", **YOGA_INFO["sunapha"]})
    elif has_12th:
        yogas.append({"key": "anapha", **YOGA_INFO["anapha"]})

    return yogas


def detect_raja_yogas(planet_houses: dict, asc_sign: int,
                      planet_signs: dict = None, planet_longitudes: dict = None) -> list:
    """
    Detect classical Raja Yogas, Yogakaraka, Vipareeta Raja Yogas, and Neecha Bhanga Rajyoga.
    """
    yogas = []
    signs = planet_signs or {p: (asc_sign + h) % 12 for p, h in planet_houses.items() if h is not None}
    house_lords = _build_house_lords(asc_sign)

    # 1. Kendra-Trikona Raja Yoga (Conjunction, Mutual Aspect, Parivartana, or Yogakaraka)
    raja_found = False

    pure_kendra_lords = {house_lords[h] for h in (3, 6, 9)}
    pure_trikona_lords = {house_lords[h] for h in (4, 8)}
    lagna_lord = house_lords[0]

    # Case A: Single-planet Yogakaraka (rules BOTH a pure Kendra {4,7,10} and a pure Trikona {5,9})
    for yk in (pure_kendra_lords & pure_trikona_lords):
        yk_h = planet_houses.get(yk)
        if yk_h is not None and (yk_h in KENDRA or yk_h in TRIKONA):
            if _is_planet_functional_or_strong(yk, signs, planet_houses, planet_longitudes):
                raja_found = True
                break

    # Case B: Conjunction, Mutual Aspect, or Parivartana of Kendra & Trikona lords
    if not raja_found:
        kendra_set = {house_lords[h] for h in KENDRA}
        trikona_set = {house_lords[h] for h in TRIKONA}
        lord_7 = house_lords[6]

        for kl in kendra_set:
            if raja_found:
                break
            for tl in trikona_set:
                if kl == tl:
                    continue
                # Avoid weak pure Maraka (7th) + Lagna unless 7th isn't placed poorly
                if {kl, tl} == {lagna_lord, lord_7}:
                    # 1st+7th alone without {4,5,9,10} connection isn't a classic Raja Yoga
                    if lord_7 not in (house_lords[3], house_lords[4], house_lords[8], house_lords[9]):
                        continue

                kl_h = planet_houses.get(kl)
                tl_h = planet_houses.get(tl)
                if kl_h is None or tl_h is None:
                    continue

                # Both strong (non-combust, not uncancelled debilitated)
                if not (_is_planet_functional_or_strong(kl, signs, planet_houses, planet_longitudes)
                        and _is_planet_functional_or_strong(tl, signs, planet_houses, planet_longitudes)):
                    continue

                # Ignore pairs languishing together in Dusthana (6/8/12)
                conj_good = (kl_h == tl_h) and (kl_h not in DUSTHANA)
                aspect_good = _are_mutually_aspecting(kl, kl_h, tl, tl_h) and (kl_h not in DUSTHANA or tl_h not in DUSTHANA)
                parivartana_good = _are_in_parivartana(kl, tl, signs)

                if conj_good or aspect_good or parivartana_good:
                    raja_found = True
                    break

    if raja_found:
        yogas.append({"key": "raja", **YOGA_INFO["raja"]})

    # 2. Vipareeta Raja Yoga: 6th, 8th, or 12th lord in 6th, 8th, or 12th (Harsha/Sarala/Vimala)
    # Exclude pure Lagna lord placement unless supported; ensure Lagna lord itself isn't uncancelled weak
    lagna_h = planet_houses.get(lagna_lord)
    lagna_ok = lagna_h is not None and _is_planet_functional_or_strong(lagna_lord, signs, planet_houses, planet_longitudes)
    vip_count = 0
    for dh in DUSTHANA:
        dl = house_lords[dh]
        dl_h = planet_houses.get(dl)
        if dl_h in DUSTHANA and dl != lagna_lord:
            vip_count += 1

    if vip_count >= 1 and (lagna_ok or vip_count >= 2):
        yogas.append({"key": "vipareeta_raja", **YOGA_INFO["vipareeta_raja"]})

    # 3. Neecha Bhanga Rajyoga
    for p in ("ৰবি", "চন্দ্ৰ", "মংগল", "বুধ", "বৃহস্পতি", "শুক্ৰ", "শনি"):
        if _has_neecha_bhanga(p, signs, planet_houses):
            yogas.append({"key": "neecha_bhanga", **YOGA_INFO["neecha_bhanga"]})
            break

    return yogas


def detect_dhana_yogas(planet_houses: dict, asc_sign: int,
                       planet_signs: dict = None, planet_longitudes: dict = None) -> list:
    """
    Detect Dhana Yoga, Lakshmi Yoga, Chandra-Mangala Yoga, and Vasumati Yoga (BPHS).
    """
    yogas = []
    signs = planet_signs or {p: (asc_sign + h) % 12 for p, h in planet_houses.items() if h is not None}
    house_lords = _build_house_lords(asc_sign)

    lord_1 = house_lords[0]
    lord_2 = house_lords[1]
    lord_5 = house_lords[4]
    lord_9 = house_lords[8]
    lord_11 = house_lords[10]

    # 1. Dhana Yoga: connection of {2nd, 11th} with {1st, 2nd, 5th, 9th, 11th}
    dhana_found = False
    wealth_anchors = [lord_2, lord_11]
    prosperity_lords = [lord_1, lord_2, lord_5, lord_9, lord_11]
    for w1 in wealth_anchors:
        if dhana_found:
            break
        for w2 in prosperity_lords:
            if w1 == w2:
                continue
            h_a = planet_houses.get(w1)
            h_b = planet_houses.get(w2)
            if h_a is None or h_b is None:
                continue
            if not (_is_planet_functional_or_strong(w1, signs, planet_houses, planet_longitudes)
                    and _is_planet_functional_or_strong(w2, signs, planet_houses, planet_longitudes)):
                continue
            conj = (h_a == h_b) and (h_a not in DUSTHANA)
            aspect = _are_mutually_aspecting(w1, h_a, w2, h_b) and (h_a not in DUSTHANA or h_b not in DUSTHANA)
            exch = _are_in_parivartana(w1, w2, signs)
            if conj or aspect or exch:
                dhana_found = True
                break

    if dhana_found:
        yogas.append({"key": "dhana", **YOGA_INFO["dhana"]})

    # 2. Lakshmi Yoga:
    # Classical: (a) 9th lord in Own/Exalt in Kendra/Trikona + strong Lagna lord, OR
    #            (b) 1st lord & 9th lord in mutual relationship (conjunction in good house, mutual aspect, exchange)
    lakshmi_found = False
    s9 = signs.get(lord_9)
    h9 = planet_houses.get(lord_9)
    h1 = planet_houses.get(lord_1)
    if (
        s9 is not None and h9 is not None
        and (is_own_sign(lord_9, s9) or is_exalted(lord_9, s9))
        and (h9 in KENDRA or h9 in TRIKONA)
        and _is_lord_strong(lord_1, signs, planet_houses)
    ):
        lakshmi_found = True
    elif lord_1 != lord_9 and h1 is not None and h9 is not None:
        if _is_planet_functional_or_strong(lord_1, signs, planet_houses, planet_longitudes) and _is_planet_functional_or_strong(lord_9, signs, planet_houses, planet_longitudes):
            if ((h1 == h9 and h1 not in DUSTHANA)
                    or _are_mutually_aspecting(lord_1, h1, lord_9, h9)
                    or _are_in_parivartana(lord_1, lord_9, signs)):
                lakshmi_found = True

    if lakshmi_found:
        yogas.append({"key": "lakshmi", **YOGA_INFO["lakshmi"]})

    # 3. Chandra-Mangala Yoga: Moon + Mars conjunction or mutual 7th aspect
    moon_h = planet_houses.get("চন্দ্ৰ")
    mars_h = planet_houses.get("মংগল")
    if moon_h is not None and mars_h is not None:
        if moon_h == mars_h or ((moon_h - mars_h) % 12 == 6):
            if _is_planet_functional_or_strong("চন্দ্ৰ", signs, planet_houses, planet_longitudes) and _is_planet_functional_or_strong("মংগল", signs, planet_houses, planet_longitudes):
                yogas.append({"key": "chandra_mangala", **YOGA_INFO["chandra_mangala"]})

    # 4. Vasumati Yoga (BPHS): All 3 natural benefics (Jupiter, Venus, Mercury)
    # placed in Upachaya houses (3, 6, 10, 11 -> indices 2, 5, 9, 10) from Lagna OR Moon
    if all(planet_houses.get(b) is not None for b in NATURAL_BENEFICS):
        upachaya_from_lagna = all(planet_houses[b] in UPACHAYA for b in NATURAL_BENEFICS)
        upachaya_from_moon = moon_h is not None and all(((planet_houses[b] - moon_h) % 12) in UPACHAYA for b in NATURAL_BENEFICS)
        if upachaya_from_lagna or upachaya_from_moon:
            yogas.append({"key": "vasumati", **YOGA_INFO["vasumati"]})

    return yogas


def detect_other_yogas(planet_houses: dict, asc_sign: int = None,
                       planet_signs: dict = None, planet_longitudes: dict = None) -> list:
    """
    Detect Amala, Parvata, Kahala, Saraswati, and Adhi Yogas.
    """
    yogas = []
    moon_h = planet_houses.get("চন্দ্ৰ")
    signs = planet_signs or ({p: (asc_sign + h) % 12 for p, h in planet_houses.items() if h is not None} if asc_sign is not None else {})

    # 1. Amala Yoga: Only natural benefics (no malefics) in 10th from Lagna OR 10th from Moon
    amala_from_lagna = False
    occupants_10_lagna = [p for p, h in planet_houses.items() if p != "লগ্ন" and h == 9]
    if occupants_10_lagna and all(p in (NATURAL_BENEFICS + ["চন্দ্ৰ"]) for p in occupants_10_lagna):
        if any(p in NATURAL_BENEFICS for p in occupants_10_lagna):
            amala_from_lagna = True

    amala_from_moon = False
    if moon_h is not None:
        h10_moon = (moon_h + 9) % 12
        occupants_10_moon = [p for p, h in planet_houses.items() if p != "লগ্ন" and h == h10_moon]
        if occupants_10_moon and all(p in NATURAL_BENEFICS for p in occupants_10_moon):
            amala_from_moon = True

    if amala_from_lagna or amala_from_moon:
        yogas.append({"key": "amala", **YOGA_INFO["amala"]})

    # 2. Parvata Yoga: Natural benefics in Kendra (1,4,7,10), 6th & 8th free of malefics, strong Lagna lord
    has_benefic_kendra = any(planet_houses.get(b) in KENDRA for b in NATURAL_BENEFICS)
    malefics_in_6_or_8 = any(planet_houses.get(m) in (5, 7) for m in ("শনি", "মংগল", "ৰাহু", "কেতু"))
    if has_benefic_kendra and not malefics_in_6_or_8:
        if asc_sign is not None:
            house_lords = _build_house_lords(asc_sign)
            if _is_lord_strong(house_lords[0], signs, planet_houses):
                yogas.append({"key": "parvata", **YOGA_INFO["parvata"]})

    # 3. Kahala Yoga: 4th lord & 9th lord in mutual Kendras + strong Lagna lord
    if asc_sign is not None:
        house_lords = _build_house_lords(asc_sign)
        lord_1 = house_lords[0]
        lord_4 = house_lords[3]
        lord_9 = house_lords[8]
        h4 = planet_houses.get(lord_4)
        h9 = planet_houses.get(lord_9)
        if lord_4 != lord_9 and h4 is not None and h9 is not None:
            if ((h4 - h9) % 12) in KENDRA and _is_lord_strong(lord_1, signs, planet_houses):
                yogas.append({"key": "kahala", **YOGA_INFO["kahala"]})

    # 4. Saraswati Yoga: Jupiter, Venus, Mercury all in Kendra (1,4,7,10), Trikona (1,5,9), or 2nd house,
    #    with Jupiter in Own, Exalted, or Friendly sign and non-combust
    good_saraswati_houses = {0, 1, 3, 4, 6, 8, 9}
    if all(planet_houses.get(b) in good_saraswati_houses for b in NATURAL_BENEFICS):
        guru_s = signs.get("বৃহস্পতি")
        if (guru_s in JUPITER_GOOD_SIGNS) and not _is_combust("বৃহস্পতি", planet_longitudes):
            yogas.append({"key": "saraswati", **YOGA_INFO["saraswati"]})

    # 5. Adhi Yoga: Natural benefics occupy 6th, 7th, 8th from Moon with NO malefics there
    if moon_h is not None:
        h_678_from_moon = {(moon_h + offset) % 12 for offset in (5, 6, 7)}
        malefics_in_678 = any(planet_houses.get(m) in h_678_from_moon for m in NATURAL_MALEFICS)
        if not malefics_in_678 and all(planet_houses.get(b) in h_678_from_moon for b in NATURAL_BENEFICS):
            yogas.append({"key": "adhi", **YOGA_INFO["adhi"]})

    return yogas


def get_complete_yoga_analysis(planet_houses: dict, planet_signs: dict,
                               asc_sign: int, planet_longitudes: dict = None) -> list:
    """
    Run all classical yoga detections and return results without duplicates.
    """
    all_yogas = []
    seen_keys = set()

    def _add(items):
        for item in items:
            k = item.get("key")
            if k and k not in seen_keys:
                seen_keys.add(k)
                all_yogas.append(item)

    _add(detect_pancha_mahapurusha(planet_signs, planet_houses, planet_longitudes))
    _add(detect_gajakesari(planet_houses, planet_signs, planet_longitudes))
    _add(detect_budhaditya(planet_houses, planet_signs, planet_longitudes))
    _add(detect_chandra_yogas(planet_houses))
    _add(detect_raja_yogas(planet_houses, asc_sign, planet_signs, planet_longitudes))
    _add(detect_dhana_yogas(planet_houses, asc_sign, planet_signs, planet_longitudes))
    _add(detect_other_yogas(planet_houses, asc_sign, planet_signs, planet_longitudes))

    return all_yogas
