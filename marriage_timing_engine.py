"""
বিবাহৰ সময় নিৰ্ণয় ইঞ্জিন (Marriage Timing Engine)
=====================================================
KP (কৃষ্ণমূৰ্তি পদ্ধতি)ৰ বিশেষ নিয়ম অনুসৰি বিবাহৰ সময় নিৰ্ণয় কৰা হয়।

নিয়মসমূহ (Rules):
  ১ নং নিয়ম: ৭ম ঘৰৰ উপ-অধিপতি (Sub-Lord) গ্ৰহটো যি নক্ষত্ৰত বহি থাকে,
              সেই নক্ষত্ৰৰ অধিপতি (Star Lord / Nakshatra Lord) গ্ৰহৰ
              অন্তৰ্দশা (Antardasha) নাইবা প্ৰত্যন্তৰ দশা (Pratyantar Dasha)ত
              বিবাহ হোৱাৰ সম্ভাবনা থাকে।

  ২ নং নিয়ম: ৭ম ঘৰৰ উপ-অধিপতি গ্ৰহটো যি উপ-অধিপতিৰ (Sub-Lord) ভাগত বহি থাকে,
              সেই উপ-অধিপতি গ্ৰহৰ অন্তৰ্দশা নাইবা প্ৰত্যন্তৰ দশাত
              বিবাহ হোৱাৰ সম্ভাবনা থাকে।

  ৩ নং নিয়ম: ৭ম ঘৰৰ উপ-অধিপতি গ্ৰহৰ নিজৰ প্ৰত্যন্তৰ দশাত
              বিবাহ হোৱাৰ সম্ভাবনা থাকে।

এই ইঞ্জিনে ওপৰোক্ত তিনিওটা নিয়মৰ ভিত্তিত দশাৰ সময়চোৱা (Timing Windows)
নিৰ্ণয় কৰে আৰু সেইবোৰ মিলাই (merge কৰি) এক সম্পূৰ্ণ তালিকা প্ৰস্তুত কৰে।

Author: Dhrubatara AI - Marriage Timing Module
Version: 1.0.0
"""

from datetime import datetime, timedelta
from typing import Dict, List, Tuple, Optional, Set

# ═══════════════════════════════════════════════════════════════
# I18N: স্থানীয় ভাষাৰ টেমপ্লেট (Assamese, Bengali, Hindi, English)
# ═══════════════════════════════════════════════════════════════

I18N = {
    "as": {
        "title": "বিবাহৰ সময় নিৰ্ণয় — KP বিশেষ নিয়ম অনুসৰি",
        "rule1_label": "নিয়ম ১: ৭ম ঘৰৰ উপ-অধিপতিৰ নক্ষত্ৰপতিৰ দশা",
        "rule2_label": "নিয়ম ২: ৭ম ঘৰৰ উপ-অধিপতিৰ উপ-অধিপতিৰ দশা",
        "rule3_label": "নিয়ম ৩: ৭ম ঘৰৰ উপ-অধিপতিৰ নিজৰ প্ৰত্যন্তৰ দশা",
        "csl_7th_info": "৭ম ঘৰৰ কাস্পৰ উপ-অধিপতি (CSL): {sub_lord}",
        "csl_position": "{sub_lord} গ্ৰহটো {rasi} ৰাশিৰ {degree} ডিগ্ৰীত, {nak} নক্ষত্ৰত অৱস্থিত।",
        "csl_nak_lord": "ইয়াৰ নক্ষত্ৰপতি (Star Lord): {star_lord}",
        "csl_sub_lord": "ইয়াৰ উপ-অধিপতি (Sub Lord): {sub_lord_of_planet}",
        "csl_sub_sub_lord": "ইয়াৰ উপ-উপ-অধিপতি (Sub-Sub Lord): {sub_sub_lord}",
        "rule1_desc": "নক্ষত্ৰপতি {star_lord}ৰ অন্তৰ্দশা বা প্ৰত্যন্তৰ দশাত বিবাহ সম্ভৱ।",
        "rule2_desc": "উপ-অধিপতি {sub_lord_of_planet}ৰ অন্তৰ্দশা বা প্ৰত্যন্তৰ দশাত বিবাহ সম্ভৱ।",
        "rule3_desc": "উপ-অধিপতি {csl_planet}ৰ নিজৰ প্ৰত্যন্তৰ দশাত বিবাহ সম্ভৱ।",
        "window_ad": "অন্তৰ্দশা (AD): {ad_lord} — {start} ৰ পৰা {end}",
        "window_pd": "প্ৰত্যন্তৰ দশা (PD): {pd_lord} (AD: {ad_lord}) — {start} ৰ পৰা {end}",
        "age_at": "বয়স: {age} বছৰ",
        "no_windows": "বৰ্তমানলৈকে কোনো সম্ভাৱ্য বিবাহৰ সময়চোৱা পোৱা নাই।",
        "total_windows": "মুঠ {count}টা সম্ভাৱ্য সময়চোৱা পোৱা গ'ল।",
        "best_window": "সৰ্বোত্তম সম্ভাৱ্য সময়চোৱা:",
        "merged_windows": "একত্ৰিত (Merged) সময়চোৱাসমূহ:",
        "rule_match": "নিয়ম {rule_num}ৰ দ্বাৰা চিহ্নিত",
        "summary_header": "সাৰাংশ",
        "summary_line": "৭ম ঘৰৰ CSL {csl}ৰ বিশ্লেষণ অনুসৰি, ওপৰোক্ত দশাৰ সময়চোৱাসমূহত বিবাহ হোৱাৰ সম্ভাৱনা সৰ্বাধিক।",
        "note": "টোকা: এই সময়চোৱাসমূহ KP বিশেষ নিয়মৰ ভিত্তিত গণনা কৰা হৈছে। প্ৰকৃত বিবাহৰ সময় গোচৰ (Transit) আৰু অন্যান্য গ্ৰহৰ প্ৰভাৱৰ ওপৰতো নিৰ্ভৰ কৰে।",
    },
    "bn": {
        "title": "বিবাহের সময় নির্ণয় — KP বিশেষ নিয়ম অনুসারে",
        "rule1_label": "নিয়ম ১: ৭ম ঘরের উপ-অধিপতির নক্ষত্রপতির দশা",
        "rule2_label": "নিয়ম ২: ৭ম ঘরের উপ-অধিপতির উপ-অধিপতির দশা",
        "rule3_label": "নিয়ম ৩: ৭ম ঘরের উপ-অধিপতির নিজের প্রত্যন্তর দশা",
        "csl_7th_info": "৭ম ঘরের কাস্পের উপ-অধিপতি (CSL): {sub_lord}",
        "csl_position": "{sub_lord} গ্রহটি {rasi} রাশির {degree} ডিগ্রীতে, {nak} নক্ষত্রে অবস্থিত।",
        "csl_nak_lord": "এর নক্ষত্রপতি (Star Lord): {star_lord}",
        "csl_sub_lord": "এর উপ-অধিপতি (Sub Lord): {sub_lord_of_planet}",
        "csl_sub_sub_lord": "এর উপ-উপ-অধিপতি (Sub-Sub Lord): {sub_sub_lord}",
        "rule1_desc": "নক্ষত্রপতি {star_lord}এর অন্তর্দশা বা প্রত্যন্তর দশায় বিবাহ সম্ভব।",
        "rule2_desc": "উপ-অধিপতি {sub_lord_of_planet}এর অন্তর্দশা বা প্রত্যন্তর দশায় বিবাহ সম্ভব।",
        "rule3_desc": "উপ-অধিপতি {csl_planet}এর নিজের প্রত্যন্তর দশায় বিবাহ সম্ভব।",
        "window_ad": "অন্তর্দশা (AD): {ad_lord} — {start} থেকে {end}",
        "window_pd": "প্রত্যন্তর দশা (PD): {pd_lord} (AD: {ad_lord}) — {start} থেকে {end}",
        "age_at": "বয়স: {age} বছর",
        "no_windows": "বর্তমান পর্যন্ত কোনো সম্ভাব্য বিবাহের সময়সীমা পাওয়া যায়নি।",
        "total_windows": "মোট {count}টি সম্ভাব্য সময়সীমা পাওয়া গেছে।",
        "best_window": "সর্বোত্তম সম্ভাব্য সময়সীমা:",
        "merged_windows": "একত্রিত (Merged) সময়সীমাসমূহ:",
        "rule_match": "নিয়ম {rule_num} দ্বারা চিহ্নিত",
        "summary_header": "সারাংশ",
        "summary_line": "৭ম ঘরের CSL {csl}র বিশ্লেষণ অনুসারে, উপরের দশার সময়সীমাসমূহে বিবাহ হওয়ার সম্ভাবনা সর্বাধিক।",
        "note": "টীকা: এই সময়সীমাসমূহ KP বিশেষ নিয়মের ভিত্তিতে গণনা করা হয়েছে। প্রকৃত বিবাহের সময় গোচর (Transit) এবং অন্যান্য গ্রহের প্রভাবের উপরও নির্ভর করে।",
    },
    "hi": {
        "title": "विवाह का समय निर्धारण — KP विशेष नियम अनुसार",
        "rule1_label": "नियम १: ७वें भाव के उप-स्वामी के नक्षत्रपति की दशा",
        "rule2_label": "नियम २: ७वें भाव के उप-स्वामी के उप-स्वामी की दशा",
        "rule3_label": "नियम ३: ७वें भाव के उप-स्वामी की स्वयं की प्रत्यंतर दशा",
        "csl_7th_info": "७वें भाव के कस्प का उप-स्वामी (CSL): {sub_lord}",
        "csl_position": "{sub_lord} ग्रह {rasi} राशि के {degree} अंश में, {nak} नक्षत्र में स्थित है।",
        "csl_nak_lord": "इसका नक्षत्रपति (Star Lord): {star_lord}",
        "csl_sub_lord": "इसका उप-स्वामी (Sub Lord): {sub_lord_of_planet}",
        "csl_sub_sub_lord": "इसका प्रति-उप-स्वामी (Sub-Sub Lord): {sub_sub_lord}",
        "rule1_desc": "नक्षत्रपति {star_lord} की अंतर्दशा या प्रत्यंतर दशा में विवाह संभव।",
        "rule2_desc": "उप-स्वामी {sub_lord_of_planet} की अंतर्दशा या प्रत्यंतर दशा में विवाह संभव।",
        "rule3_desc": "उप-स्वामी {csl_planet} की स्वयं की प्रत्यंतर दशा में विवाह संभव।",
        "window_ad": "अंतर्दशा (AD): {ad_lord} — {start} से {end}",
        "window_pd": "प्रत्यंतर दशा (PD): {pd_lord} (AD: {ad_lord}) — {start} से {end}",
        "age_at": "आयु: {age} वर्ष",
        "no_windows": "अभी तक कोई संभावित विवाह समय-सीमा नहीं मिली।",
        "total_windows": "कुल {count} संभावित समय-सीमाएँ मिलीं।",
        "best_window": "सर्वोत्तम संभावित समय-सीमा:",
        "merged_windows": "एकीकृत (Merged) समय-सीमाएँ:",
        "rule_match": "नियम {rule_num} द्वारा चिह्नित",
        "summary_header": "सारांश",
        "summary_line": "७वें भाव के CSL {csl} के विश्लेषण अनुसार, उपरोक्त दशा समय-सीमाओं में विवाह होने की संभावना सर्वाधिक है।",
        "note": "नोट: ये समय-सीमाएँ KP विशेष नियमों के आधार पर गणना की गई हैं। वास्तविक विवाह का समय गोचर (Transit) और अन्य ग्रहों के प्रभाव पर भी निर्भर करता है।",
    },
    "en": {
        "title": "Marriage Timing — KP Special Rules",
        "rule1_label": "Rule 1: Nakshatra Lord of 7th CSL's Dasha",
        "rule2_label": "Rule 2: Sub-Lord of 7th CSL's Dasha",
        "rule3_label": "Rule 3: 7th CSL's Own Pratyantar Dasha",
        "csl_7th_info": "7th House Cusp Sub-Lord (CSL): {sub_lord}",
        "csl_position": "{sub_lord} is in {rasi} at {degree}°, in {nak} nakshatra.",
        "csl_nak_lord": "Its Nakshatra Lord (Star Lord): {star_lord}",
        "csl_sub_lord": "Its Sub Lord: {sub_lord_of_planet}",
        "csl_sub_sub_lord": "Its Sub-Sub Lord: {sub_sub_lord}",
        "rule1_desc": "Marriage possible during Antardasha or Pratyantar Dasha of {star_lord}.",
        "rule2_desc": "Marriage possible during Antardasha or Pratyantar Dasha of {sub_lord_of_planet}.",
        "rule3_desc": "Marriage possible during Pratyantar Dasha of {csl_planet} itself.",
        "window_ad": "Antardasha (AD): {ad_lord} — {start} to {end}",
        "window_pd": "Pratyantar Dasha (PD): {pd_lord} (AD: {ad_lord}) — {start} to {end}",
        "age_at": "Age: {age} years",
        "no_windows": "No potential marriage timing windows found so far.",
        "total_windows": "Total {count} potential timing windows found.",
        "best_window": "Best potential timing window:",
        "merged_windows": "Merged Timing Windows:",
        "rule_match": "Matched by Rule {rule_num}",
        "summary_header": "Summary",
        "summary_line": "Based on analysis of 7th house CSL {csl}, the above dasha periods show the highest probability for marriage.",
        "note": "Note: These windows are calculated based on KP special rules. Actual marriage timing also depends on transit and other planetary influences.",
    }
}

# ═══════════════════════════════════════════════════════════════
# গ্ৰহৰ নাম (স্থানীয় ভাষা)
# ═══════════════════════════════════════════════════════════════

PLANET_NAMES_LOCAL = {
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
    },
    "en": {
        "Sun": "Sun", "Moon": "Moon", "Mars": "Mars",
        "Mercury": "Mercury", "Jupiter": "Jupiter", "Venus": "Venus",
        "Saturn": "Saturn", "Rahu": "Rahu", "Ketu": "Ketu"
    }
}

# ৰাশি নাম (স্থানীয়)
RASI_NAMES_LOCAL = {
    "as": ["মেষ", "বৃষ", "মিথুন", "কৰ্কট", "সিংহ", "কন্যা",
           "তুলা", "বৃশ্চিক", "ধনু", "মকৰ", "কুম্ভ", "মীন"],
    "bn": ["মেষ", "বৃষ", "মিথুন", "কর্কট", "সিংহ", "কন্যা",
           "তুলা", "বৃশ্চিক", "ধনু", "মকর", "কুম্ভ", "মীন"],
    "hi": ["मेष", "वृषभ", "मिथुन", "कर्क", "सिंह", "कन्या",
           "तुला", "वृश्चिक", "धनु", "मकर", "कुम्भ", "मीन"],
    "en": ["Aries", "Taurus", "Gemini", "Cancer", "Leo", "Virgo",
           "Libra", "Scorpio", "Sagittarius", "Capricorn", "Aquarius", "Pisces"]
}

# নক্ষত্ৰ নাম (স্থানীয়)
NAKSHATRA_NAMES_LOCAL = {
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
    ],
    "en": [
        "Ashwini", "Bharani", "Krittika", "Rohini", "Mrigashira", "Ardra",
        "Punarvasu", "Pushya", "Ashlesha", "Magha", "Purva Phalguni",
        "Uttara Phalguni", "Hasta", "Chitra", "Swati", "Vishakha",
        "Anuradha", "Jyeshtha", "Mula", "Purva Ashadha", "Uttara Ashadha",
        "Shravana", "Dhanishta", "Shatabhisha", "Purva Bhadrapada",
        "Uttara Bhadrapada", "Revati"
    ]
}


# ═══════════════════════════════════════════════════════════════
# মূল গণনা ফাংচন (Core Calculation Functions)
# ═══════════════════════════════════════════════════════════════

def _parse_date(date_str: str) -> Optional[datetime]:
    """Parse DD/MM/YYYY date string to datetime object."""
    try:
        return datetime.strptime(date_str, "%d/%m/%Y")
    except (ValueError, TypeError):
        return None


def _get_local_planet(name_en: str, lang: str) -> str:
    """Get localized planet name."""
    return PLANET_NAMES_LOCAL.get(lang, {}).get(name_en, name_en)


def _get_local_rasi(idx: int, lang: str) -> str:
    """Get localized rasi name by index (0-11)."""
    names = RASI_NAMES_LOCAL.get(lang, RASI_NAMES_LOCAL["en"])
    return names[idx % 12]


def _get_local_nakshatra(idx: int, lang: str) -> str:
    """Get localized nakshatra name by index (0-26)."""
    names = NAKSHATRA_NAMES_LOCAL.get(lang, NAKSHATRA_NAMES_LOCAL["en"])
    return names[idx % 27]


def get_7th_csl_info(chart: Dict, lang: str = "as") -> Dict:
    """
    ৭ম ঘৰৰ কাস্পৰ উপ-অধিপতি (CSL) সম্পৰ্কীয় সকলো তথ্য সংগ্ৰহ কৰে।

    Returns:
        Dict with:
            - csl_planet: 7th house cusp sub-lord (English name)
            - csl_planet_local: Localized name
            - csl_nakshatra_lord: Nakshatra lord of the CSL planet's position
            - csl_sub_lord: Sub-lord of the CSL planet's position
            - csl_sub_sub_lord: Sub-sub-lord of the CSL planet's position
            - csl_rasi: Rasi name where CSL planet is placed
            - csl_nakshatra: Nakshatra name where CSL planet is placed
            - csl_degree: Degree within rasi
    """
    # Get 7th house cusp data (index 6 = 7th house)
    cusp_7 = chart["cusps"][6]
    csl_planet = cusp_7["sub_lord"]  # 7th house CSL

    # Get the planet data for this CSL planet
    planets = chart["planets"]
    csl_planet_data = planets.get(csl_planet, {})

    # Extract position info
    csl_rasi_idx = csl_planet_data.get("rasi_idx", 0)
    csl_nak_idx = csl_planet_data.get("nak_idx", 0)
    csl_degree = csl_planet_data.get("degree_in_rasi", 0)
    csl_star_lord = csl_planet_data.get("star_lord", "")  # Nakshatra lord
    csl_sub_lord = csl_planet_data.get("sub_lord", "")    # Sub-lord
    csl_sub_sub_lord = csl_planet_data.get("sub_sub_lord", "")  # Sub-sub-lord

    return {
        "csl_planet": csl_planet,
        "csl_planet_local": _get_local_planet(csl_planet, lang),
        "csl_nakshatra_lord": csl_star_lord,
        "csl_nakshatra_lord_local": _get_local_planet(csl_star_lord, lang),
        "csl_sub_lord": csl_sub_lord,
        "csl_sub_lord_local": _get_local_planet(csl_sub_lord, lang),
        "csl_sub_sub_lord": csl_sub_sub_lord,
        "csl_sub_sub_lord_local": _get_local_planet(csl_sub_sub_lord, lang),
        "csl_rasi": _get_local_rasi(csl_rasi_idx, lang),
        "csl_nakshatra": _get_local_nakshatra(csl_nak_idx, lang),
        "csl_degree": round(csl_degree, 2),
        "csl_rasi_idx": csl_rasi_idx,
        "csl_nak_idx": csl_nak_idx,
    }


def find_marriage_timing_windows(chart: Dict, lang: str = "as",
                                  min_age: int = 18,
                                  max_future_years: int = 20) -> Dict:
    """
    তিনিটা KP বিশেষ নিয়মৰ ভিত্তিত বিবাহৰ সম্ভাৱ্য দশাৰ সময়চোৱা নিৰ্ণয় কৰে।

    নিয়ম ১: ৭ম ঘৰৰ CSLৰ নক্ষত্ৰপতিৰ অন্তৰ্দশা / প্ৰত্যন্তৰ দশা
    নিয়ম ২: ৭ম ঘৰৰ CSLৰ উপ-অধিপতিৰ অন্তৰ্দশা / প্ৰত্যন্তৰ দশা
    নিয়ম ৩: ৭ম ঘৰৰ CSLৰ নিজৰ প্ৰত্যন্তৰ দশা

    Args:
        chart: Complete KP chart dict from calculate_kp_chart()
        lang: Language code ("as", "bn", "hi", "en")
        min_age: Minimum age for marriage consideration (default 18)
        max_future_years: Maximum years into future to search (default 20)

    Returns:
        Comprehensive dict with:
            - csl_info: 7th house CSL details
            - rule1_windows: Timing windows from Rule 1
            - rule2_windows: Timing windows from Rule 2
            - rule3_windows: Timing windows from Rule 3
            - all_windows: Combined and sorted list of ALL windows
            - merged_windows: Overlapping windows merged together
            - best_window: The nearest/best window
            - summary_text: Human-readable summary in requested language
    """
    t = I18N.get(lang, I18N["en"])

    # ── Get birth date ──
    inp = chart.get("input", {})
    birth_year = inp.get("year")
    birth_month = inp.get("month")
    birth_day = inp.get("day")
    birth_hour = inp.get("hour", 0)

    if birth_year and birth_month and birth_day:
        birth_dt = datetime(birth_year, birth_month, birth_day,
                            int(birth_hour), int((birth_hour % 1) * 60))
    else:
        birth_dt = None

    now = datetime.now()
    horizon_date = now + timedelta(days=max_future_years * 365.25)

    def _age_at_date(date_str: str) -> float:
        """Calculate age at a given date string."""
        if not birth_dt:
            return 999.0
        dt = _parse_date(date_str)
        if not dt:
            return 999.0
        return (dt - birth_dt).days / 365.25

    # ── STEP 1: Get 7th house CSL info ──
    csl_info = get_7th_csl_info(chart, lang)
    csl_planet = csl_info["csl_planet"]
    nak_lord = csl_info["csl_nakshatra_lord"]       # Rule 1 target
    sub_lord_of_csl = csl_info["csl_sub_lord"]       # Rule 2 target
    # Rule 3 target = csl_planet itself

    # ── STEP 2: Define the three rule targets ──
    # Rule 1: Antardasha OR Pratyantar Dasha of nak_lord
    # Rule 2: Antardasha OR Pratyantar Dasha of sub_lord_of_csl
    # Rule 3: Pratyantar Dasha ONLY of csl_planet

    rule1_windows = []  # AD or PD of nak_lord
    rule2_windows = []  # AD or PD of sub_lord_of_csl
    rule3_windows = []  # PD only of csl_planet

    seen_keys = set()

    dasha = chart["dasha"]
    for md in dasha["mahadashas"]:
        md_start_dt = _parse_date(md.get("start", ""))
        if md_start_dt and md_start_dt > horizon_date:
            continue

        for ad in md["bhuktis"]:
            ad_lord = ad["lord"]
            ad_start_dt = _parse_date(ad.get("start", ""))
            if ad_start_dt and ad_start_dt > horizon_date:
                continue

            # ── Rule 1: AD lord == nak_lord ──
            if ad_lord == nak_lord:
                age_at_ad = _age_at_date(ad["start"])
                if age_at_ad >= min_age:
                    key = (1, "AD", ad_lord, ad["start"])
                    if key not in seen_keys:
                        seen_keys.add(key)
                        rule1_windows.append({
                            "rule": 1,
                            "level": "antardasha",
                            "md_lord": md["lord"],
                            "ad_lord": ad_lord,
                            "pd_lord": None,
                            "start": ad["start"],
                            "end": ad["end"],
                            "age_at_start": round(age_at_ad, 1),
                            "target_planet": nak_lord,
                        })

            # ── Rule 2: AD lord == sub_lord_of_csl ──
            if ad_lord == sub_lord_of_csl:
                age_at_ad = _age_at_date(ad["start"])
                if age_at_ad >= min_age:
                    key = (2, "AD", ad_lord, ad["start"])
                    if key not in seen_keys:
                        seen_keys.add(key)
                        rule2_windows.append({
                            "rule": 2,
                            "level": "antardasha",
                            "md_lord": md["lord"],
                            "ad_lord": ad_lord,
                            "pd_lord": None,
                            "start": ad["start"],
                            "end": ad["end"],
                            "age_at_start": round(age_at_ad, 1),
                            "target_planet": sub_lord_of_csl,
                        })

            # ── Check Pratyantar Dashas (PD) ──
            for pd in ad.get("antaras", []):
                pd_lord = pd["lord"]
                pd_start_dt = _parse_date(pd.get("start", ""))
                if pd_start_dt and pd_start_dt > horizon_date:
                    continue

                age_at_pd = _age_at_date(pd["start"])

                # ── Rule 1: PD lord == nak_lord ──
                if pd_lord == nak_lord and age_at_pd >= min_age:
                    key = (1, "PD", pd_lord, pd["start"])
                    if key not in seen_keys:
                        seen_keys.add(key)
                        rule1_windows.append({
                            "rule": 1,
                            "level": "pratyantar",
                            "md_lord": md["lord"],
                            "ad_lord": ad_lord,
                            "pd_lord": pd_lord,
                            "start": pd["start"],
                            "end": pd["end"],
                            "age_at_start": round(age_at_pd, 1),
                            "target_planet": nak_lord,
                        })

                # ── Rule 2: PD lord == sub_lord_of_csl ──
                if pd_lord == sub_lord_of_csl and age_at_pd >= min_age:
                    key = (2, "PD", pd_lord, pd["start"])
                    if key not in seen_keys:
                        seen_keys.add(key)
                        rule2_windows.append({
                            "rule": 2,
                            "level": "pratyantar",
                            "md_lord": md["lord"],
                            "ad_lord": ad_lord,
                            "pd_lord": pd_lord,
                            "start": pd["start"],
                            "end": pd["end"],
                            "age_at_start": round(age_at_pd, 1),
                            "target_planet": sub_lord_of_csl,
                        })

                # ── Rule 3: PD lord == csl_planet (PD ONLY) ──
                if pd_lord == csl_planet and age_at_pd >= min_age:
                    key = (3, "PD", pd_lord, pd["start"])
                    if key not in seen_keys:
                        seen_keys.add(key)
                        rule3_windows.append({
                            "rule": 3,
                            "level": "pratyantar",
                            "md_lord": md["lord"],
                            "ad_lord": ad_lord,
                            "pd_lord": pd_lord,
                            "start": pd["start"],
                            "end": pd["end"],
                            "age_at_start": round(age_at_pd, 1),
                            "target_planet": csl_planet,
                        })

    # ── STEP 3: Sort all windows by start date ──
    def _sort_key(w):
        dt = _parse_date(w["start"])
        return dt if dt else datetime(2100, 1, 1)

    rule1_windows.sort(key=_sort_key)
    rule2_windows.sort(key=_sort_key)
    rule3_windows.sort(key=_sort_key)

    # ── STEP 4: Combine ALL windows ──
    all_windows = rule1_windows + rule2_windows + rule3_windows
    all_windows.sort(key=_sort_key)

    # ── STEP 5: Merge overlapping/consecutive windows ──
    merged = _merge_timing_windows(all_windows)

    # ── STEP 6: Find best window ──
    best_window = all_windows[0] if all_windows else None

    # ── STEP 7: Generate summary text ──
    summary_text = _generate_summary(
        csl_info, all_windows, merged, best_window, lang
    )

    return {
        "csl_info": csl_info,
        "rule1_windows": rule1_windows,
        "rule2_windows": rule2_windows,
        "rule3_windows": rule3_windows,
        "all_windows": all_windows,
        "merged_windows": merged,
        "best_window": best_window,
        "total_windows": len(all_windows),
        "total_rule1": len(rule1_windows),
        "total_rule2": len(rule2_windows),
        "total_rule3": len(rule3_windows),
        "summary_text": summary_text,
        "language": lang,
    }


def _merge_timing_windows(windows: List[Dict]) -> List[Dict]:
    """
    Merge overlapping or adjacent timing windows into combined periods.
    Two windows are merged if they overlap or are within 30 days of each other.
    """
    if not windows:
        return []

    merged = []
    current = dict(windows[0])  # copy
    current["rules"] = [current["rule"]]
    current["levels"] = [current["level"]]

    for i in range(1, len(windows)):
        w = windows[i]
        curr_end = _parse_date(current["end"])
        w_start = _parse_date(w["start"])

        if curr_end and w_start:
            gap_days = (w_start - curr_end).days
        else:
            gap_days = 999

        # Merge if overlapping or within 30 days
        if gap_days <= 30:
            # Extend end date if this window ends later
            w_end = _parse_date(w["end"])
            if w_end and w_end > curr_end:
                current["end"] = w["end"]
            # Collect rules
            if w["rule"] not in current["rules"]:
                current["rules"].append(w["rule"])
            if w["level"] not in current["levels"]:
                current["levels"].append(w["level"])
            # Use earliest age
            current["age_at_start"] = min(current["age_at_start"], w["age_at_start"])
        else:
            merged.append(current)
            current = dict(w)
            current["rules"] = [w["rule"]]
            current["levels"] = [w["level"]]

    merged.append(current)
    return merged


def _generate_summary(csl_info: Dict, all_windows: List[Dict],
                      merged: List[Dict], best_window: Optional[Dict],
                      lang: str) -> str:
    """Generate human-readable summary text in the requested language."""
    t = I18N.get(lang, I18N["en"])

    lines = []
    lines.append("=" * 60)
    lines.append(t["title"])
    lines.append("=" * 60)
    lines.append("")

    # CSL Info
    csl_local = csl_info["csl_planet_local"]
    lines.append(t["csl_7th_info"].format(sub_lord=csl_local))
    lines.append(t["csl_position"].format(
        sub_lord=csl_local,
        rasi=csl_info["csl_rasi"],
        degree=csl_info["csl_degree"],
        nak=csl_info["csl_nakshatra"]
    ))
    lines.append(t["csl_nak_lord"].format(star_lord=csl_info["csl_nakshatra_lord_local"]))
    lines.append(t["csl_sub_lord"].format(sub_lord_of_planet=csl_info["csl_sub_lord_local"]))
    lines.append(t["csl_sub_sub_lord"].format(sub_sub_lord=csl_info["csl_sub_sub_lord_local"]))
    lines.append("")

    # Rule descriptions
    lines.append("─" * 60)
    lines.append(t["rule1_label"])
    lines.append(t["rule1_desc"].format(star_lord=csl_info["csl_nakshatra_lord_local"]))
    lines.append("")
    lines.append(t["rule2_label"])
    lines.append(t["rule2_desc"].format(sub_lord_of_planet=csl_info["csl_sub_lord_local"]))
    lines.append("")
    lines.append(t["rule3_label"])
    lines.append(t["rule3_desc"].format(csl_planet=csl_local))
    lines.append("")

    # Windows
    lines.append("─" * 60)
    if not all_windows:
        lines.append(t["no_windows"])
    else:
        lines.append(t["total_windows"].format(count=len(all_windows)))
        lines.append("")

        if best_window:
            lines.append(t["best_window"])
            lines.append(_format_window(best_window, lang, t))
            lines.append("")

        if merged:
            lines.append(t["merged_windows"])
            for i, mw in enumerate(merged, 1):
                rules_str = ", ".join(
                    t["rule_match"].format(rule_num=r) for r in sorted(mw["rules"])
                )
                lines.append(f"  {i}. {mw['start']} → {mw['end']}")
                lines.append(f"     {rules_str} | {t['age_at'].format(age=mw['age_at_start'])}")
            lines.append("")

    # Summary
    lines.append("─" * 60)
    lines.append(t["summary_header"])
    lines.append(t["summary_line"].format(csl=csl_local))
    lines.append("")
    lines.append(t["note"])

    return "\n".join(lines)


def _format_window(w: Dict, lang: str, t: Dict) -> str:
    """Format a single timing window for display."""
    if w["level"] == "antardasha":
        line = t["window_ad"].format(
            ad_lord=_get_local_planet(w["ad_lord"], lang),
            start=w["start"],
            end=w["end"]
        )
    else:
        line = t["window_pd"].format(
            pd_lord=_get_local_planet(w["pd_lord"], lang),
            ad_lord=_get_local_planet(w["ad_lord"], lang),
            start=w["start"],
            end=w["end"]
        )
    rule_tag = t["rule_match"].format(rule_num=w["rule"])
    age_tag = t["age_at"].format(age=w["age_at_start"])
    return f"  {line}  [{rule_tag}] [{age_tag}]"


def marriage_timing_to_json(result: Dict) -> Dict:
    """
    Convert the marriage timing result to a JSON-serializable format
    suitable for frontend consumption.
    """
    import copy
    return copy.deepcopy(result)


# ═══════════════════════════════════════════════════════════════
# SELF-TEST / DEMO
# ═══════════════════════════════════════════════════════════════

if __name__ == "__main__":
    """
    Demo: Run the marriage timing engine on a sample KP chart.
    """
    import json
    from kp_engine import calculate_kp_chart

    print("=" * 70)
    print("MARRIAGE TIMING ENGINE — SELF-TEST")
    print("=" * 70)

    # Sample birth data: May 15, 1990, 10:30 AM IST, Guwahati, Assam
    chart = calculate_kp_chart(
        year=1990, month=5, day=15, hour=10.5,
        lat=26.1445, lon=91.7362, tz_offset=5.5, lang="as"
    )

    # Run in Assamese
    print("\n" + "=" * 70)
    print("LANGUAGE: ASSAMESE (অসমীয়া)")
    print("=" * 70)
    result_as = find_marriage_timing_windows(chart, "as", min_age=18)
    print(result_as["summary_text"])

    # Run in English
    print("\n\n" + "=" * 70)
    print("LANGUAGE: ENGLISH")
    print("=" * 70)
    result_en = find_marriage_timing_windows(chart, "en", min_age=18)
    print(result_en["summary_text"])

    # JSON output
    print("\n\n" + "=" * 70)
    print("JSON OUTPUT (first 1500 chars):")
    print("=" * 70)
    json_str = json.dumps(marriage_timing_to_json(result_as),
                          indent=2, ensure_ascii=False)
    print(json_str[:1500] + "...")

    print("\n" + "=" * 70)
    print("SELF-TEST COMPLETE")
    print("=" * 70)
