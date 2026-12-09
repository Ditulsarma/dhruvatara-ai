"""
KP AI Chat Engine — 6-Step Protocol + Gosar (Jupiter Transit) + AI Explanation
==============================================================================
Combines the strict KP 6-step prediction protocol with real-time Jupiter
transit (Gosar Brihaspati) analysis and AI-powered natural language
explanation for marriage timing and all life events.

Architecture:
  1. INGESTION — Map query to event, extract CSL data
  2. PROMISE CHECK — Analyze CSL significations vs positive/negative houses
  3. SIGNIFICATORS — List all planets driving the event
  4. DASHA TIMING — Find Antardasha/Pratyantar Dasha windows
  5. TRANSIT (GOSAR) — Verify with Jupiter + Saturn transit
  6. POST-EVENT — Analyze upcoming periods after the event
  7. AI EXPLANATION — Generate natural language response via Ollama

Special Features:
  - Marriage Timing: 3 KP special rules for 7th house CSL
  - Gosar Brihaspati: Jupiter transit analysis for event fructification
  - Quick event buttons: Marriage, Job, Travel, Property, Childbirth, Litigation
  - 4-language i18n: Assamese, Bengali, Hindi, English

Author: Dhrubatara AI — KP Chat Module
Version: 1.0.0
"""

import json
import requests
import swisseph as swe
from datetime import datetime, timedelta
from typing import Dict, List, Tuple, Optional, Any

# ═══════════════════════════════════════════════════════════════
# Ollama API Configuration
# ═══════════════════════════════════════════════════════════════

OLLAMA_API_KEY = "7c80477b1eed432db28cc89ff8c7b802.tFh71EvzfaFxZ6Lye2nMK4vp"
OLLAMA_MODEL = "deepseek-v4-pro:cloud"
OLLAMA_URL = "https://ollama.com/v1/chat/completions"

# ═══════════════════════════════════════════════════════════════
# I18N Templates (4 languages)
# ═══════════════════════════════════════════════════════════════

I18N = {
    "as": {
        "title": "KP AI চেট — ৬-স্তৰীয় প্ৰট'কল",
        "subtitle": "অন্তৰ্দশা, প্ৰত্যন্তৰ দশা, আৰু গোচৰ বৃহস্পতিৰ সৈতে",
        "placeholder": "আপোনাৰ প্ৰশ্ন লিখক... (যেনে: মোৰ বিবাহ কেতিয়া হ'ব?)",
        "btn_predict": "🔍 ভৱিষ্যবাণী কৰক",
        "quick_marriage": "💍 বিবাহ",
        "quick_job": "💼 চাকৰি",
        "quick_travel": "✈️ ভ্ৰমণ",
        "quick_property": "🏠 সম্পত্তি",
        "quick_childbirth": "👶 সন্তান",
        "quick_litigation": "⚖️ মোকৰ্দমা",
        "quick_health": "🏥 স্বাস্থ্য",
        "quick_finance": "💰 অৰ্থ",
        "quick_education": "🎓 শিক্ষা",
        "step1_label": "স্তৰ ১: প্ৰশ্ন বিশ্লেষণ (Ingestion)",
        "step2_label": "স্তৰ ২: সম্ভাৱনা পৰীক্ষা (Promise Check)",
        "step3_label": "স্তৰ ৩: সূচক গ্ৰহ (Significators)",
        "step4_label": "স্তৰ ৪: দশাৰ সময় (Dasha Timing)",
        "step5_label": "স্তৰ ৫: গোচৰ বিশ্লেষণ (Transit / Gosar)",
        "step6_label": "স্তৰ ৬: পৰৱৰ্তী গতিপথ (Post-Event)",
        "gosar_title": "গোচৰ বৃহস্পতি (Jupiter Transit) বিশ্লেষণ",
        "gosar_position": "বৃহস্পতি বৰ্তমান {rasi} ৰাশিত, {nak} নক্ষত্ৰত অৱস্থিত।",
        "gosar_from_moon": "জন্ম ৰাশি ({moon_rasi})ৰ পৰা {house} নং ঘৰত।",
        "gosar_from_lagna": "লগ্ন ({lagna_rasi})ৰ পৰা {house} নং ঘৰত।",
        "gosar_shubh": "✅ বৃহস্পতি শুভ অৱস্থানত — ঘটনা ফলৱতী হোৱাত সহায়ক।",
        "gosar_ashubh": "⚠️ বৃহস্পতি অশুভ অৱস্থানত — ঘটনাত বাধাৰ সম্ভাৱনা।",
        "gosar_neutral": "○ বৃহস্পতি মধ্যম অৱস্থানত।",
        "gosar_aspect_7th": "বৃহস্পতিৰ ৭ম দৃষ্টি {planet} গ্ৰহৰ ওপৰত পৰিছে — বিবাহৰ বাবে সহায়ক।",
        "gosar_aspect_5th": "বৃহস্পতিৰ ৫ম দৃষ্টি {planet} গ্ৰহৰ ওপৰত পৰিছে — সন্তান/শিক্ষাৰ বাবে সহায়ক।",
        "gosar_aspect_9th": "বৃহস্পতিৰ ৯ম দৃষ্টি {planet} গ্ৰহৰ ওপৰত পৰিছে — ভাগ্যৰ বাবে সহায়ক।",
        "marriage_rules_title": "বিবাহৰ সময় নিৰ্ণয় — KP বিশেষ নিয়ম",
        "ai_explanation": "AI বিশ্লেষণ আৰু পৰামৰ্শ",
        "typing": "⏳ AI চিন্তা কৰি আছে...",
        "error_generic": "⚠️ কিবা ত্ৰুটি হৈছে। পুনৰ চেষ্টা কৰক।",
        "no_kundli": "প্ৰথমে এখন কুণ্ডলী গণনা কৰক।",
        "event_marriage": "বিবাহ",
        "event_job": "চাকৰি / পদোন্নতি",
        "event_travel": "বিদেশ ভ্ৰমণ",
        "event_property": "সম্পত্তি / বাহন",
        "event_childbirth": "সন্তান লাভ",
        "event_litigation": "মোকৰ্দমা",
        "event_health": "স্বাস্থ্য / ৰোগ",
        "event_finance": "অৰ্থ লাভ",
        "event_education": "শিক্ষা / পৰীক্ষা",
    },
    "bn": {
        "title": "KP AI চ্যাট — ৬-স্তরীয় প্রটোকল",
        "subtitle": "অন্তর্দশা, প্রত্যন্তর দশা, এবং গোচর বৃহস্পতি সহ",
        "placeholder": "আপনার প্রশ্ন লিখুন... (যেমন: আমার বিবাহ কখন হবে?)",
        "btn_predict": "🔍 ভবিষ্যদ্বাণী করুন",
        "quick_marriage": "💍 বিবাহ",
        "quick_job": "💼 চাকরি",
        "quick_travel": "✈️ ভ্রমণ",
        "quick_property": "🏠 সম্পত্তি",
        "quick_childbirth": "👶 সন্তান",
        "quick_litigation": "⚖️ মোকদ্দমা",
        "quick_health": "🏥 স্বাস্থ্য",
        "quick_finance": "💰 অর্থ",
        "quick_education": "🎓 শিক্ষা",
        "step1_label": "স্তর ১: প্রশ্ন বিশ্লেষণ (Ingestion)",
        "step2_label": "স্তর ২: সম্ভাবনা পরীক্ষা (Promise Check)",
        "step3_label": "স্তর ৩: সূচক গ্রহ (Significators)",
        "step4_label": "স্তর ৪: দশার সময় (Dasha Timing)",
        "step5_label": "স্তর ৫: গোচর বিশ্লেষণ (Transit / Gosar)",
        "step6_label": "স্তর ৬: পরবর্তী গতিপথ (Post-Event)",
        "gosar_title": "গোচর বৃহস্পতি (Jupiter Transit) বিশ্লেষণ",
        "gosar_position": "বৃহস্পতি বর্তমানে {rasi} রাশিতে, {nak} নক্ষত্রে অবস্থিত।",
        "gosar_from_moon": "জন্ম রাশি ({moon_rasi}) থেকে {house} নং ঘরে।",
        "gosar_from_lagna": "লগ্ন ({lagna_rasi}) থেকে {house} নং ঘরে।",
        "gosar_shubh": "✅ বৃহস্পতি শুভ অবস্থানে — ঘটনা ফলবতী হতে সহায়ক।",
        "gosar_ashubh": "⚠️ বৃহস্পতি অশুভ অবস্থানে — ঘটনায় বাধার সম্ভাবনা।",
        "gosar_neutral": "○ বৃহস্পতি মধ্যম অবস্থানে।",
        "gosar_aspect_7th": "বৃহস্পতির ৭ম দৃষ্টি {planet} গ্রহের উপর পড়েছে — বিবাহের জন্য সহায়ক।",
        "gosar_aspect_5th": "বৃহস্পতির ৫ম দৃষ্টি {planet} গ্রহের উপর পড়েছে — সন্তান/শিক্ষার জন্য সহায়ক।",
        "gosar_aspect_9th": "বৃহস্পতির ৯ম দৃষ্টি {planet} গ্রহের উপর পড়েছে — ভাগ্যের জন্য সহায়ক।",
        "marriage_rules_title": "বিবাহের সময় নির্ণয় — KP বিশেষ নিয়ম",
        "ai_explanation": "AI বিশ্লেষণ এবং পরামর্শ",
        "typing": "⏳ AI চিন্তা করছে...",
        "error_generic": "⚠️ কিছু ত্রুটি হয়েছে। পুনরায় চেষ্টা করুন।",
        "no_kundli": "প্রথমে একটি কুণ্ডলী গণনা করুন।",
        "event_marriage": "বিবাহ",
        "event_job": "চাকরি / পদোন্নতি",
        "event_travel": "বিদেশ ভ্রমণ",
        "event_property": "সম্পত্তি / বাহন",
        "event_childbirth": "সন্তান লাভ",
        "event_litigation": "মোকদ্দমা",
        "event_health": "স্বাস্থ্য / রোগ",
        "event_finance": "অর্থ লাভ",
        "event_education": "শিক্ষা / পরীক্ষা",
    },
    "hi": {
        "title": "KP AI चैट — ६-स्तरीय प्रोटोकॉल",
        "subtitle": "अंतर्दशा, प्रत्यंतर दशा, और गोचर बृहस्पति के साथ",
        "placeholder": "अपना प्रश्न लिखें... (जैसे: मेरा विवाह कब होगा?)",
        "btn_predict": "🔍 भविष्यवाणी करें",
        "quick_marriage": "💍 विवाह",
        "quick_job": "💼 नौकरी",
        "quick_travel": "✈️ यात्रा",
        "quick_property": "🏠 संपत्ति",
        "quick_childbirth": "👶 संतान",
        "quick_litigation": "⚖️ मुकदमा",
        "quick_health": "🏥 स्वास्थ्य",
        "quick_finance": "💰 धन",
        "quick_education": "🎓 शिक्षा",
        "step1_label": "स्तर १: प्रश्न विश्लेषण (Ingestion)",
        "step2_label": "स्तर २: संभावना जाँच (Promise Check)",
        "step3_label": "स्तर ३: सूचक ग्रह (Significators)",
        "step4_label": "स्तर ४: दशा समय (Dasha Timing)",
        "step5_label": "स्तर ५: गोचर विश्लेषण (Transit / Gosar)",
        "step6_label": "स्तर ६: आगामी गतिपथ (Post-Event)",
        "gosar_title": "गोचर बृहस्पति (Jupiter Transit) विश्लेषण",
        "gosar_position": "बृहस्पति वर्तमान में {rasi} राशि में, {nak} नक्षत्र में स्थित है।",
        "gosar_from_moon": "जन्म राशि ({moon_rasi}) से {house} नं भाव में।",
        "gosar_from_lagna": "लग्न ({lagna_rasi}) से {house} नं भाव में।",
        "gosar_shubh": "✅ बृहस्पति शुभ स्थान में — घटना फलित होने में सहायक।",
        "gosar_ashubh": "⚠️ बृहस्पति अशुभ स्थान में — घटना में बाधा की संभावना।",
        "gosar_neutral": "○ बृहस्पति मध्यम स्थान में।",
        "gosar_aspect_7th": "बृहस्पति की ७वीं दृष्टि {planet} ग्रह पर — विवाह के लिए सहायक।",
        "gosar_aspect_5th": "बृहस्पति की ५वीं दृष्टि {planet} ग्रह पर — संतान/शिक्षा के लिए सहायक।",
        "gosar_aspect_9th": "बृहस्पति की ९वीं दृष्टि {planet} ग्रह पर — भाग्य के लिए सहायक।",
        "marriage_rules_title": "विवाह का समय निर्धारण — KP विशेष नियम",
        "ai_explanation": "AI विश्लेषण और सलाह",
        "typing": "⏳ AI विचार कर रहा है...",
        "error_generic": "⚠️ कुछ त्रुटि हुई। पुनः प्रयास करें।",
        "no_kundli": "पहले एक कुंडली गणना करें।",
        "event_marriage": "विवाह",
        "event_job": "नौकरी / पदोन्नति",
        "event_travel": "विदेश यात्रा",
        "event_property": "संपत्ति / वाहन",
        "event_childbirth": "संतान प्राप्ति",
        "event_litigation": "मुकदमा",
        "event_health": "स्वास्थ्य / रोग",
        "event_finance": "धन लाभ",
        "event_education": "शिक्षा / परीक्षा",
    },
    "en": {
        "title": "KP AI Chat — 6-Step Protocol",
        "subtitle": "with Antardasha, Pratyantar Dasha & Jupiter Transit",
        "placeholder": "Type your question... (e.g., When will I get married?)",
        "btn_predict": "🔍 Predict",
        "quick_marriage": "💍 Marriage",
        "quick_job": "💼 Job",
        "quick_travel": "✈️ Travel",
        "quick_property": "🏠 Property",
        "quick_childbirth": "👶 Childbirth",
        "quick_litigation": "⚖️ Litigation",
        "quick_health": "🏥 Health",
        "quick_finance": "💰 Finance",
        "quick_education": "🎓 Education",
        "step1_label": "Step 1: Query Analysis (Ingestion)",
        "step2_label": "Step 2: Promise Check",
        "step3_label": "Step 3: Significators",
        "step4_label": "Step 4: Dasha Timing",
        "step5_label": "Step 5: Transit Analysis (Gosar)",
        "step6_label": "Step 6: Post-Event Trajectory",
        "gosar_title": "Jupiter Transit (Gosar) Analysis",
        "gosar_position": "Jupiter is currently in {rasi} at {nak} nakshatra.",
        "gosar_from_moon": "From natal Moon ({moon_rasi}): {house}th house.",
        "gosar_from_lagna": "From Lagna ({lagna_rasi}): {house}th house.",
        "gosar_shubh": "✅ Jupiter in favorable position — supports event fructification.",
        "gosar_ashubh": "⚠️ Jupiter in unfavorable position — may obstruct the event.",
        "gosar_neutral": "○ Jupiter in neutral position.",
        "gosar_aspect_7th": "Jupiter's 7th aspect on {planet} — favorable for marriage.",
        "gosar_aspect_5th": "Jupiter's 5th aspect on {planet} — favorable for children/education.",
        "gosar_aspect_9th": "Jupiter's 9th aspect on {planet} — favorable for fortune.",
        "marriage_rules_title": "Marriage Timing — KP Special Rules",
        "ai_explanation": "AI Analysis & Guidance",
        "typing": "⏳ AI is thinking...",
        "error_generic": "⚠️ Something went wrong. Please try again.",
        "no_kundli": "Please calculate a kundli first.",
        "event_marriage": "Marriage",
        "event_job": "Job / Promotion",
        "event_travel": "Foreign Travel",
        "event_property": "Property / Vehicle",
        "event_childbirth": "Childbirth",
        "event_litigation": "Litigation",
        "event_health": "Health / Disease",
        "event_finance": "Financial Gain",
        "event_education": "Education / Exam",
    }
}

# ═══════════════════════════════════════════════════════════════
# QUICK EVENT MAPPINGS
# ═══════════════════════════════════════════════════════════════

QUICK_EVENTS = {
    "marriage": {
        "kp_event_key": "marriage",
        "query_template": {
            "as": "মোৰ বিবাহ কেতিয়া হ'ব? বিবাহৰ সময় নিৰ্ণয় কৰক।",
            "bn": "আমার বিবাহ কখন হবে? বিবাহের সময় নির্ণয় করুন।",
            "hi": "मेरा विवाह कब होगा? विवाह का समय बताएं।",
            "en": "When will I get married? Determine my marriage timing."
        },
        "icon": "💍",
        "houses": [2, 7, 11],
        "use_marriage_rules": True,
    },
    "job": {
        "kp_event_key": "job_promotion",
        "query_template": {
            "as": "মোৰ চাকৰি / পদোন্নতি কেতিয়া হ'ব?",
            "bn": "আমার চাকরি / পদোন্নতি কখন হবে?",
            "hi": "मेरी नौकरी / पदोन्नति कब होगी?",
            "en": "When will I get a job / promotion?"
        },
        "icon": "💼",
        "houses": [2, 6, 10, 11],
        "use_marriage_rules": False,
    },
    "travel": {
        "kp_event_key": "foreign_travel",
        "query_template": {
            "as": "মোৰ বিদেশ ভ্ৰমণ কেতিয়া হ'ব?",
            "bn": "আমার বিদেশ ভ্রমণ কখন হবে?",
            "hi": "मेरी विदेश यात्रा कब होगी?",
            "en": "When will I travel abroad?"
        },
        "icon": "✈️",
        "houses": [3, 9, 12],
        "use_marriage_rules": False,
    },
    "property": {
        "kp_event_key": "buy_property",
        "query_template": {
            "as": "মোৰ সম্পত্তি / বাহন ক্ৰয় কেতিয়া হ'ব?",
            "bn": "আমার সম্পত্তি / বাহন ক্রয় কখন হবে?",
            "hi": "मेरी संपत्ति / वाहन खरीद कब होगी?",
            "en": "When will I buy property / a vehicle?"
        },
        "icon": "🏠",
        "houses": [4, 11, 12],
        "use_marriage_rules": False,
    },
    "childbirth": {
        "kp_event_key": "childbirth",
        "query_template": {
            "as": "মোৰ সন্তান লাভ কেতিয়া হ'ব?",
            "bn": "আমার সন্তান লাভ কখন হবে?",
            "hi": "मुझे संतान कब होगी?",
            "en": "When will I have a child?"
        },
        "icon": "👶",
        "houses": [2, 5, 11],
        "use_marriage_rules": False,
    },
    "litigation": {
        "kp_event_key": "litigation",
        "query_template": {
            "as": "মোৰ মোকৰ্দমাৰ ফলাফল কি হ'ব? মোকৰ্দমা কেতিয়া জিকিম?",
            "bn": "আমার মোকদ্দমার ফলাফল কী হবে? কখন জিতব?",
            "hi": "मेरे मुकदमे का परिणाम क्या होगा? कब जीतूंगा?",
            "en": "What will be the outcome of my litigation? When will I win?"
        },
        "icon": "⚖️",
        "houses": [6, 11],
        "use_marriage_rules": False,
    },
    "health": {
        "kp_event_key": "sickness",
        "query_template": {
            "as": "মোৰ স্বাস্থ্য কেনেকুৱা হ'ব? ৰোগৰ পৰা কেতিয়া আৰোগ্য লাভ কৰিম?",
            "bn": "আমার স্বাস্থ্য কেমন হবে? রোগ থেকে কখন আরোগ্য লাভ করব?",
            "hi": "मेरा स्वास्थ्य कैसा रहेगा? बीमारी से कब ठीक होऊंगा?",
            "en": "How will my health be? When will I recover from illness?"
        },
        "icon": "🏥",
        "houses": [1, 5, 6, 8, 11, 12],
        "use_marriage_rules": False,
    },
    "finance": {
        "kp_event_key": "financial_gain",
        "query_template": {
            "as": "মোৰ আৰ্থিক লাভ কেতিয়া হ'ব? ধন লাভৰ সময় কি?",
            "bn": "আমার আর্থিক লাভ কখন হবে? ধন লাভের সময় কী?",
            "hi": "मुझे आर्थिक लाभ कब होगा? धन लाभ का समय क्या है?",
            "en": "When will I have financial gain? What is the timing for wealth?"
        },
        "icon": "💰",
        "houses": [2, 6, 11],
        "use_marriage_rules": False,
    },
    "education": {
        "kp_event_key": "job_promotion",
        "query_template": {
            "as": "মোৰ শিক্ষা / পৰীক্ষাৰ ফলাফল কেনেকুৱা হ'ব?",
            "bn": "আমার শিক্ষা / পরীক্ষার ফলাফল কেমন হবে?",
            "hi": "मेरी शिक्षा / परीक्षा का परिणाम कैसा होगा?",
            "en": "How will my education / exam results be?"
        },
        "icon": "🎓",
        "houses": [2, 4, 5, 9],
        "use_marriage_rules": False,
    },
}


# ═══════════════════════════════════════════════════════════════
# JUPITER TRANSIT (GOSAR) CALCULATION
# ═══════════════════════════════════════════════════════════════

def calculate_jupiter_transit(lat: float = 26.14, lon: float = 91.74) -> Dict:
    """
    Calculate CURRENT Jupiter transit position using Swiss Ephemeris
    with KP Ayanamsa. Returns rasi, nakshatra, degree, and house info.

    Also calculates Saturn and Rahu for combined transit analysis.
    """
    from kp_engine import (
        set_kp_ayanamsa, get_nakshatra_info,
        NAKSHATRAS_27, RASI_NAMES_EN, SIGN_LORDS,
        NAKSHATRA_NAMES_I18N, RASI_NAMES_I18N
    )

    set_kp_ayanamsa()

    now = datetime.utcnow()
    jd = swe.julday(now.year, now.month, now.day,
                    now.hour + now.minute / 60.0)

    planet_ids = {
        "Jupiter": swe.JUPITER,
        "Saturn": swe.SATURN,
        "Rahu": swe.MEAN_NODE,
    }

    transit = {}
    for p_name, p_id in planet_ids.items():
        try:
            pos, _ = swe.calc_ut(jd, p_id, swe.FLG_SIDEREAL | swe.FLG_SWIEPH)
            lon = pos[0] % 360.0
            rasi_idx = int(lon / 30.0) % 12
            nak_info = get_nakshatra_info(lon)
            transit[p_name] = {
                "longitude": round(lon, 6),
                "rasi_idx": rasi_idx,
                "rasi_name_en": RASI_NAMES_EN[rasi_idx],
                "sign_lord": SIGN_LORDS[rasi_idx],
                "nak_idx": nak_info["nak_idx"],
                "nak_name_en": nak_info["nak_name"],
                "star_lord": nak_info["star_lord"],
                "degree_in_rasi": round(lon % 30.0, 6),
            }
        except Exception as e:
            transit[p_name] = {"error": str(e)}

    # Ketu = Rahu + 180
    if "Rahu" in transit and "error" not in transit["Rahu"]:
        ketu_lon = (transit["Rahu"]["longitude"] + 180.0) % 360.0
        ketu_nak = get_nakshatra_info(ketu_lon)
        ketu_rasi = int(ketu_lon / 30.0) % 12
        transit["Ketu"] = {
            "longitude": round(ketu_lon, 6),
            "rasi_idx": ketu_rasi,
            "rasi_name_en": RASI_NAMES_EN[ketu_rasi],
            "sign_lord": SIGN_LORDS[ketu_rasi],
            "nak_idx": ketu_nak["nak_idx"],
            "nak_name_en": ketu_nak["nak_name"],
            "star_lord": ketu_nak["star_lord"],
            "degree_in_rasi": round(ketu_lon % 30.0, 6),
        }

    return transit


def get_gosar_analysis(chart: Dict, event_key: str, lang: str = "as") -> Dict:
    """
    Analyze Jupiter transit (Gosar Brihaspati) in relation to:
    1. Natal Moon sign (Janma Rashi)
    2. Natal Lagna (Ascendant)
    3. Event-specific houses
    4. Vedic aspects (5th, 7th, 9th) on event-significant planets

    Returns comprehensive Gosar analysis dict.
    """
    t = I18N.get(lang, I18N["en"])

    # Get natal data
    asc = chart.get("ascendant", {})
    lagna_rasi_idx = asc.get("rasi_idx", 0)
    lagna_rasi = asc.get("rasi_name", "")

    planets = chart.get("planets", {})
    moon_data = planets.get("Moon", {})
    moon_rasi_idx = moon_data.get("rasi_idx", 0)
    moon_rasi = moon_data.get("rasi_name", "")

    # Get current Jupiter transit
    inp = chart.get("input", {})
    lat = inp.get("lat", 26.14)
    lon = inp.get("lon", 91.74)
    transit = calculate_jupiter_transit(lat, lon)

    jupiter = transit.get("Jupiter", {})
    if "error" in jupiter:
        return {"error": jupiter["error"]}

    jup_rasi_idx = jupiter["rasi_idx"]
    jup_nak_idx = jupiter["nak_idx"]

    # Localize names
    from kp_engine import RASI_NAMES_I18N, NAKSHATRA_NAMES_I18N
    rasi_names = RASI_NAMES_I18N.get(lang, RASI_NAMES_I18N["en"])
    nak_names = NAKSHATRA_NAMES_I18N.get(lang, NAKSHATRA_NAMES_I18N["en"])

    jup_rasi_local = rasi_names[jup_rasi_idx]
    jup_nak_local = nak_names[jup_nak_idx]

    # ── Position relative to natal Moon ──
    jup_from_moon = (jup_rasi_idx - moon_rasi_idx) % 12
    jup_from_moon_house = jup_from_moon + 1

    # ── Position relative to Lagna ──
    jup_from_lagna = (jup_rasi_idx - lagna_rasi_idx) % 12
    jup_from_lagna_house = jup_from_lagna + 1

    # ── Determine if Jupiter is shubh/ashubh from Moon ──
    # Shubh: 2,5,7,9,11 from Moon (1,4,6,8,10 in 0-indexed)
    shubh_from_moon = jup_from_moon in [1, 4, 6, 8, 10]
    ashubh_from_moon = jup_from_moon in [5, 7, 11]  # 6,8,12

    # ── Determine if Jupiter is shubh/ashubh from Lagna ──
    shubh_from_lagna = jup_from_lagna in [1, 4, 6, 8, 10]
    ashubh_from_lagna = jup_from_lagna in [5, 7, 11]

    # ── Check if Jupiter is in event-positive houses ──
    event_houses = QUICK_EVENTS.get(event_key, {}).get("houses", [])
    jup_in_event_house = (jup_from_lagna_house in event_houses) or (jup_from_moon_house in event_houses)

    # ── Vedic aspects: Jupiter aspects 5th, 7th, 9th from itself ──
    jup_aspect_houses = [
        (jup_rasi_idx + 4) % 12,  # 5th aspect
        (jup_rasi_idx + 6) % 12,  # 7th aspect
        (jup_rasi_idx + 8) % 12,  # 9th aspect
    ]

    aspected_planets = []
    for p_name, p_data in planets.items():
        if p_name in ("Sun", "Moon", "Mars", "Mercury", "Jupiter",
                       "Venus", "Saturn", "Rahu", "Ketu"):
            p_rasi = p_data.get("rasi_idx", 0)
            if p_rasi in jup_aspect_houses:
                aspect_type = None
                if p_rasi == jup_aspect_houses[0]:
                    aspect_type = "5th"
                elif p_rasi == jup_aspect_houses[1]:
                    aspect_type = "7th"
                elif p_rasi == jup_aspect_houses[2]:
                    aspect_type = "9th"
                aspected_planets.append({
                    "planet": p_name,
                    "aspect": aspect_type,
                    "house_num": p_data.get("house_num", 0),
                })

    # ── Saturn transit for combined analysis ──
    saturn = transit.get("Saturn", {})
    sat_analysis = ""
    if "error" not in saturn:
        sat_rasi_idx = saturn["rasi_idx"]
        sat_from_moon = (sat_rasi_idx - moon_rasi_idx) % 12
        if sat_from_moon in [11, 0, 1]:  # 12,1,2 = Sade Sati
            sat_analysis = "sade_sati"
        elif sat_from_moon in [3, 7]:  # 4,8 = Dhaiya
            sat_analysis = "dhaiya"

    # ── Build analysis text ──
    analysis_lines = []
    analysis_lines.append(t["gosar_position"].format(
        rasi=jup_rasi_local, nak=jup_nak_local
    ))
    analysis_lines.append(t["gosar_from_moon"].format(
        moon_rasi=moon_rasi, house=jup_from_moon_house
    ))
    analysis_lines.append(t["gosar_from_lagna"].format(
        lagna_rasi=lagna_rasi, house=jup_from_lagna_house
    ))

    if shubh_from_moon:
        analysis_lines.append(t["gosar_shubh"])
    elif ashubh_from_moon:
        analysis_lines.append(t["gosar_ashubh"])
    else:
        analysis_lines.append(t["gosar_neutral"])

    # Aspect notes
    for ap in aspected_planets:
        if ap["aspect"] == "7th":
            analysis_lines.append(t["gosar_aspect_7th"].format(planet=ap["planet"]))
        elif ap["aspect"] == "5th":
            analysis_lines.append(t["gosar_aspect_5th"].format(planet=ap["planet"]))
        elif ap["aspect"] == "9th":
            analysis_lines.append(t["gosar_aspect_9th"].format(planet=ap["planet"]))

    # Combined Saturn-Jupiter note
    if sat_analysis and shubh_from_moon:
        analysis_lines.append(
            "গুৰুত্বপূৰ্ণ: শনিৰ সাৰে সাতি/ধেয়া চলি থাকিলেও, বৃহস্পতি শুভ অৱস্থানত থকাৰ বাবে "
            "ইয়াৰ অশুভ প্ৰভাৱ বহু পৰিমাণে হ্ৰাস পাব। বৃহস্পতিৰ ৰক্ষাকৱচে আপোনাক সুৰক্ষা দিব।"
            if lang == "as" else
            "Important: Even though Saturn's Sade Sati/Dhaiya is active, Jupiter's "
            "favorable position will significantly reduce its malefic effects."
        )
    elif sat_analysis and ashubh_from_moon:
        analysis_lines.append(
            "সতৰ্কবাণী: শনিৰ সাৰে সাতি/ধেয়া চলি আছে আৰু বৃহস্পতিও অশুভ অৱস্থানত — "
            "এই সময়ত অতি সাৱধানতা অৱলম্বন কৰা উচিত।"
            if lang == "as" else
            "Warning: Saturn's Sade Sati/Dhaiya is active AND Jupiter is in unfavorable "
            "position — exercise extreme caution during this period."
        )

    return {
        "jupiter": jupiter,
        "jup_rasi_local": jup_rasi_local,
        "jup_nak_local": jup_nak_local,
        "jup_from_moon_house": jup_from_moon_house,
        "jup_from_lagna_house": jup_from_lagna_house,
        "shubh_from_moon": shubh_from_moon,
        "ashubh_from_moon": ashubh_from_moon,
        "shubh_from_lagna": shubh_from_lagna,
        "ashubh_from_lagna": ashubh_from_lagna,
        "jup_in_event_house": jup_in_event_house,
        "aspected_planets": aspected_planets,
        "saturn_transit": saturn,
        "sat_analysis": sat_analysis,
        "analysis_text": "\n".join(analysis_lines),
        "transit_all": transit,
    }


# ═══════════════════════════════════════════════════════════════
# MAIN KP CHAT PREDICTION FUNCTION
# ═══════════════════════════════════════════════════════════════

def kp_chat_predict(chart: Dict, query: str, lang: str = "as",
                    user_name: str = "", gender: str = "male",
                    event_key_override: str = None) -> Dict:
    """
    Full KP AI Chat prediction combining:
    - 6-step KP protocol (from kp_prediction_engine)
    - Marriage timing rules (from marriage_timing_engine)
    - Jupiter transit / Gosar analysis
    - AI-powered natural language explanation

    Args:
        chart: Complete KP chart dict from calculate_kp_chart()
        query: User's question (free text or from quick button)
        lang: Language code ("as", "bn", "hi", "en")
        user_name: User's name
        gender: "male" or "female"
        event_key_override: Force a specific event key (for quick buttons)

    Returns:
        Comprehensive dict with all 6 steps + AI explanation
    """
    from kp_prediction_engine import (
        predict_query, _match_query_to_event, KP_RULES,
        I18N_TEMPLATES as KP_I18N,
    )

    t = I18N.get(lang, I18N["en"])

    # ── STEP 1: Determine event key ──
    # Map quick event keys to actual KP_RULES keys
    QUICK_TO_KP = {
        "marriage": "marriage",
        "job": "job_promotion",
        "travel": "foreign_travel",
        "property": "buy_property",
        "childbirth": "childbirth",
        "litigation": "litigation",
        "health": "sickness",
        "finance": "financial_gain",
        "education": "job_promotion",  # uses career houses
    }

    if event_key_override:
        # Map quick event key to KP_RULES key
        event_key = QUICK_TO_KP.get(event_key_override, event_key_override)
    else:
        event_key = _match_query_to_event(query)
        if not event_key:
            # Try matching against quick events
            for qe_key, qe_data in QUICK_EVENTS.items():
                if qe_key in query.lower():
                    event_key = qe_data["kp_event_key"]
                    break

    if not event_key or event_key not in KP_RULES:
        return {
            "error": True,
            "message": "Could not determine the event type. Please be more specific.",
            "query": query,
        }

    # ── STEP 2-4: Run 6-step KP protocol ──
    # If quick event override, use the query template for proper matching
    if event_key_override and event_key_override in QUICK_EVENTS:
        qe = QUICK_EVENTS[event_key_override]
        effective_query = qe["query_template"].get(lang, qe["query_template"]["en"])
    else:
        effective_query = query

    kp_result = predict_query(chart, effective_query, lang)

    # ── STEP 5: Gosar (Jupiter Transit) Analysis ──
    gosar = get_gosar_analysis(chart, event_key, lang)

    # ── STEP 6: Marriage timing rules (if applicable) ──
    marriage_timing = None
    if event_key == "marriage" or event_key_override == "marriage":
        try:
            from marriage_timing_engine import find_marriage_timing_windows
            marriage_timing = find_marriage_timing_windows(chart, lang, min_age=18)
        except ImportError:
            marriage_timing = None

    # ── Build structured result ──
    result = {
        "query": query,
        "event_key": event_key,
        "event_label": t.get(f"event_{event_key}", event_key),
        "language": lang,
        "user_name": user_name,
        "gender": gender,

        # Step 1-4: KP Protocol
        "kp_protocol": kp_result,

        # Step 5: Gosar
        "gosar": gosar,

        # Step 6: Marriage timing (if applicable)
        "marriage_timing": marriage_timing,

        # Will be filled by AI
        "ai_explanation": None,
    }

    # ── Generate AI prompt ──
    ai_prompt = _build_ai_prompt(result, chart, lang, user_name, gender)

    # ── Call Ollama AI ──
    try:
        ai_response = _call_ollama(ai_prompt, lang)
        result["ai_explanation"] = ai_response
    except Exception as e:
        result["ai_explanation"] = f"[AI explanation unavailable: {str(e)}]"
        result["ai_error"] = str(e)

    return result


def _build_ai_prompt(result: Dict, chart: Dict, lang: str,
                     user_name: str, gender: str) -> str:
    """Build the AI system + user prompt for Ollama."""
    kp = result.get("kp_protocol", {})
    gosar = result.get("gosar", {})
    marriage = result.get("marriage_timing", {})

    event_label = result.get("event_label", "")
    verdict = kp.get("verdict", "")
    confidence = kp.get("confidence", "")
    csl_planet = kp.get("csl_planet", "")
    csl_nakshatra = kp.get("csl_nakshatra", "")
    csl_nakshatra_lord = kp.get("csl_nakshatra_lord", "")
    csl_nakshatra_lord_local = kp.get("csl_nakshatra_lord_local", "")
    csl_sub_lord = kp.get("csl_sub_lord", "")
    csl_sub_lord_local = kp.get("csl_sub_lord_local", "")
    csl_rasi = kp.get("csl_rasi", "")
    csl_rasi_local = kp.get("csl_rasi_local", "")
    pos_houses = kp.get("positive_houses", [])
    neg_houses = kp.get("negative_houses", [])
    promise_text = kp.get("promise_text", "")
    best_window = kp.get("best_window", {})
    transit_note = kp.get("transit_note", "")
    post_event = kp.get("post_event_trajectory", "")

    # Get birth details
    inp = chart.get("input", {})
    asc = chart.get("ascendant", {})
    moon = chart.get("planets", {}).get("Moon", {})

    gender_text = "মহিলা" if gender == "female" else "পুৰুষ"

    system_prompt = """তুমি এজন অভিজ্ঞ KP (কৃষ্ণমূৰ্তি পদ্ধতি) জ্যোতিষী পণ্ডিত।
তুমি অসমীয়া ভাষাত উত্তৰ দিবা।

গুৰুত্বপূৰ্ণ নিৰ্দেশনা:
- তুমি নিজেই এজন বিশেষজ্ঞ KP জ্যোতিষী। কেতিয়াও "আন এজন জ্যোতিষীৰ পৰামৰ্শ লওক" বুলি নকবা।
- তুমি KP ৬-স্তৰীয় প্ৰট'কলৰ ভিত্তিত বিশ্লেষণ কৰিবা।
- তুমি গোচৰ বৃহস্পতি (Jupiter Transit)ৰ প্ৰভাৱ বিশ্লেষণ কৰিবা।
- পোনপটীয়াকৈ বিশ্লেষণলৈ আহিবা — কোনো পাতনি বা অস্বীকাৰ নালাগে।

KP বিশ্লেষণৰ সূত্ৰ:
1. CSL (Cusp Sub-Lord) সূত্ৰ: ঘৰৰ কাস্পৰ উপ-অধিপতিয়ে সেই ঘৰৰ বিষয় ফলৱতী হ'ব নে নহয় নিৰ্ণয় কৰে।
2. দশা সূত্ৰ: মহাদশা, অন্তৰ্দশা, প্ৰত্যন্তৰ দশাৰ গ্ৰহসমূহৰ অৱস্থান অনুসৰি ঘটনাৰ সময় নিৰ্ণয় হয়।

3. গোচৰ বৃহস্পতি (Jupiter Transit / Gosar Brihaspati) সূত্ৰ:
   - বৃহস্পতি জন্ম ৰাশিৰ পৰা ২,৫,৭,৯,১১ ঘৰত = শুভ (ঘটনা ফলৱতী কৰে, শনিৰ অশুভ প্ৰভাৱ নিষ্ক্ৰিয় কৰে)
   - বৃহস্পতি জন্ম ৰাশিৰ পৰা ৬,৮,১২ ঘৰত = অশুভ (বাধা সৃষ্টি কৰে, শনিৰ অশুভ প্ৰভাৱ বৃদ্ধি কৰে)
   - বৃহস্পতি লগ্নৰ পৰা ২,৫,৭,৯,১১ ঘৰত = শুভ
   - বৃহস্পতি লগ্নৰ পৰা ৬,৮,১২ ঘৰত = অশুভ
   - বৃহস্পতিৰ ৫ম, ৭ম, ৯ম দৃষ্টি ঘটনা-সম্পৰ্কীয় গ্ৰহৰ ওপৰত পৰিলে অতি শুভ।
   - বৃহস্পতি + শনিৰ একত্ৰিত গোচৰ বিশ্লেষণ কৰিবা।

4. বিবাহৰ সময় নিৰ্ণয়ৰ KP বিশেষ নিয়ম (৩টা নিয়ম) — এই নিয়মসমূহ স্পষ্টভাৱে বুজাই দিবা:
   নিয়ম ১: ৭ম ঘৰৰ Sub-Lord (উপ-অধিপতি) গ্ৰহটো যি নক্ষত্ৰত বহি থাকে, সেই নক্ষত্ৰৰ অধিপতি (Star Lord / Nakshatra Lord) গ্ৰহৰ অন্তৰ্দশা (Antardasha) নাইবা প্ৰত্যন্তৰ দশা (Pratyantar Dasha)ত বিবাহ হোৱাৰ সম্ভাবনা থাকে।
   নিয়ম ২: ৭ম ঘৰৰ Sub-Lord গ্ৰহটো যি Sub-Lordৰ ভাগত বহি থাকে, সেই Sub-Lord গ্ৰহৰ অন্তৰ্দশা নাইবা প্ৰত্যন্তৰ দশাত বিবাহ হোৱাৰ সম্ভাবনা থাকে।
   নিয়ম ৩: ৭ম ঘৰৰ Sub-Lord গ্ৰহৰ নিজৰ প্ৰত্যন্তৰ দশাত বিবাহ হোৱাৰ সম্ভাবনা থাকে।
   এই তিনিওটা নিয়মৰ দশাৰ সময়চোৱা মিলাই (merge কৰি) একত্ৰিত সময়চোৱা নিৰ্ণয় কৰিবা।
   উত্তৰত স্পষ্টকৈ উল্লেখ কৰিবা: "৭ম ঘৰৰ CSL হৈছে X। X গ্ৰহটো Y নক্ষত্ৰত (নক্ষত্ৰপতি Z) আৰু W উপ-অধিপতিৰ ভাগত বহি আছে। সেয়েহে Z, W, আৰু X — এই তিনিটা গ্ৰহৰ দশাত বিবাহ সম্ভৱ।"

5. অন্যান্য ঘটনাৰ বাবে: প্ৰশ্নৰ ধৰণ অনুসৰি প্ৰাসংগিক ঘৰৰ CSL বিশ্লেষণ কৰি দশাৰ সময়চোৱা নিৰ্ণয় কৰিবা।

যদি কোনো নেতিবাচক প্ৰভাৱ থাকে, নিৰ্দিষ্ট বৈদিক প্ৰতিকাৰ (মন্ত্ৰ, ৰত্ন, দান) দিবা।"""

    user_prompt = f"""তলত এজন গ্ৰাহকৰ KP জ্যোতিষ বিশ্লেষণ দিয়া হৈছে:

গ্ৰাহক: {user_name} ({gender_text})
জন্ম: {inp.get('day', '')}/{inp.get('month', '')}/{inp.get('year', '')}
লগ্ন: {asc.get('rasi_name', '')}
চন্দ্ৰ ৰাশি: {moon.get('rasi_name', '')}

প্ৰশ্ন: {result.get('query', '')}
ঘটনা: {event_label}

【KP ৬-স্তৰীয় প্ৰট'কলৰ ফলাফল】

স্তৰ ১-২ (সম্ভাৱনা পৰীক্ষা):
- ৰায়: {verdict} (বিশ্বাস: {confidence})
- CSL গ্ৰহ: {csl_planet}
- CSL ৰাশি: {csl_rasi_local if csl_rasi_local else csl_rasi}
- CSL নক্ষত্ৰ: {csl_nakshatra} (নক্ষত্ৰপতি: {csl_nakshatra_lord_local if csl_nakshatra_lord_local else csl_nakshatra_lord})
- CSLৰ উপ-অধিপতি (Sub Lord): {csl_sub_lord_local if csl_sub_lord_local else csl_sub_lord}
- সহায়ক ঘৰ: {pos_houses}
- বাধাজনক ঘৰ: {neg_houses}
- {promise_text}

স্তৰ ৩ (সূচক গ্ৰহ):
{kp.get('significators', [])}

স্তৰ ৪ (দশাৰ সময়):
{best_window if best_window else 'কোনো নিৰ্দিষ্ট সময়চোৱা পোৱা নাই।'}
{transit_note}

স্তৰ ৫ (গোচৰ বৃহস্পতি — Jupiter Transit / Gosar Brihaspati):
{gosar.get('analysis_text', '')}
বৃহস্পতিৰ বৰ্তমান অৱস্থান:
- ৰাশি: {gosar.get('jup_rasi_local', '')}
- নক্ষত্ৰ: {gosar.get('jup_nak_local', '')}
- জন্ম ৰাশিৰ পৰা: {gosar.get('jup_from_moon_house', '')} নং ঘৰ
- লগ্নৰ পৰা: {gosar.get('jup_from_lagna_house', '')} নং ঘৰ
- শুভ (জন্ম ৰাশিৰ পৰা): {gosar.get('shubh_from_moon', '')}
- অশুভ (জন্ম ৰাশিৰ পৰা): {gosar.get('ashubh_from_moon', '')}
- শনিৰ সাৰে সাতি/ধেয়া: {gosar.get('sat_analysis', 'নাই')}

স্তৰ ৬ (পৰৱৰ্তী গতিপথ):
{post_event if post_event else 'পৰৱৰ্তী সময়ৰ বিশ্লেষণ উপলব্ধ নহয়।'}

{_format_marriage_timing(marriage) if marriage else ''}

ওপৰৰ KP বিশ্লেষণৰ ভিত্তিত, দয়া কৰি এটা সম্পূৰ্ণ উত্তৰ দিয়া য'ত তলৰ বিষয়সমূহ অন্তৰ্ভুক্ত থাকিব:

1. ঘটনাটো সম্ভৱ নে নহয় — ৰায় আৰু কাৰণ
2. সম্ভাৱ্য সময়চোৱা — কেতিয়া ঘটিব পাৰে (অন্তৰ্দশা + প্ৰত্যন্তৰ দশাৰ ভিত্তিত)
3. গোচৰ বৃহস্পতিৰ প্ৰভাৱ — লগ্ন আৰু জন্ম ৰাশি দুয়োটাৰ পৰা বিশ্লেষণ কৰি ই ঘটনাত কেনে সহায়/বাধা দিব
4. কি কি গ্ৰহে ঘটনাটোত সহায় বা বাধা দিছে
5. পৰৱৰ্তী সময়ত কি আশা কৰিব পাৰি
6. যদি কোনো নেতিবাচক প্ৰভাৱ থাকে, নিৰ্দিষ্ট প্ৰতিকাৰ

মনত ৰাখিবা: কোনো পাতনি নালাগে। পোনপটীয়াকৈ বিশ্লেষণ দিয়া।"""

    return {
        "system": system_prompt,
        "user": user_prompt,
    }


def _format_marriage_timing(mt: Dict) -> str:
    """Format marriage timing windows for AI prompt with detailed rule explanation."""
    if not mt:
        return ""
    csl = mt.get("csl_info", {})
    csl_planet = csl.get("csl_planet", "")
    csl_local = csl.get("csl_planet_local", "")
    nak_lord = csl.get("csl_nakshatra_lord", "")
    nak_lord_local = csl.get("csl_nakshatra_lord_local", "")
    sub_lord = csl.get("csl_sub_lord", "")
    sub_lord_local = csl.get("csl_sub_lord_local", "")
    csl_nak = csl.get("csl_nakshatra", "")
    csl_rasi = csl.get("csl_rasi", "")

    lines = ["\n【বিবাহৰ সময় নিৰ্ণয় — KP বিশেষ নিয়ম (সবিশেষ)】"]
    lines.append("")
    lines.append(f"৭ম ঘৰৰ কাস্পৰ উপ-অধিপতি (7th CSL): {csl_local} ({csl_planet})")
    lines.append(f"{csl_local} গ্ৰহটো {csl_rasi} ৰাশিত, {csl_nak} নক্ষত্ৰত অৱস্থিত।")
    lines.append("")
    lines.append("── KP বিবাহৰ ৩টা বিশেষ নিয়ম ──")
    lines.append(f"নিয়ম ১: ৭ম ঘৰৰ CSL ({csl_local})ৰ নক্ষত্ৰপতি (Star Lord) = {nak_lord_local} ({nak_lord})")
    lines.append(f"  → {nak_lord_local}ৰ অন্তৰ্দশা (Antardasha) বা প্ৰত্যন্তৰ দশা (Pratyantar Dasha)ত বিবাহ সম্ভৱ।")
    lines.append(f"  কাৰণ: {csl_local} গ্ৰহটো {nak_lord_local}ৰ নক্ষত্ৰত ({csl_nak}) বহি আছে।")
    lines.append("")
    lines.append(f"নিয়ম ২: ৭ম ঘৰৰ CSL ({csl_local})ৰ উপ-অধিপতি (Sub Lord) = {sub_lord_local} ({sub_lord})")
    lines.append(f"  → {sub_lord_local}ৰ অন্তৰ্দশা বা প্ৰত্যন্তৰ দশাত বিবাহ সম্ভৱ।")
    lines.append(f"  কাৰণ: {csl_local} গ্ৰহটো {sub_lord_local}ৰ উপ-অধিপতিৰ ভাগত বহি আছে।")
    lines.append("")
    lines.append(f"নিয়ম ৩: ৭ম ঘৰৰ CSL ({csl_local})ৰ নিজৰ প্ৰত্যন্তৰ দশাত বিবাহ সম্ভৱ।")
    lines.append(f"  কাৰণ: {csl_local} নিজেই ৭ম ঘৰৰ CSL।")
    lines.append("")
    lines.append(f"সাৰাংশ: {csl_local}, {nak_lord_local}, আৰু {sub_lord_local} — এই তিনিটা গ্ৰহৰ দশাত বিবাহ হোৱাৰ সম্ভাৱনা সৰ্বাধিক।")
    lines.append("")

    merged = mt.get("merged_windows", [])
    if merged:
        lines.append(f"── একত্ৰিত (Merged) সময়চোৱা: {len(merged)}টা ──")
        for i, mw in enumerate(merged[:8], 1):
            rules = ", ".join(f"নিয়ম {r}" for r in sorted(mw.get("rules", [])))
            lines.append(f"  {i}. {mw['start']} → {mw['end']} [{rules}] বয়স: {mw.get('age_at_start', '')}")

    return "\n".join(lines)


def _call_ollama(prompt: Dict, lang: str) -> str:
    """Call Ollama API and return the AI response."""
    headers = {
        "Authorization": f"Bearer {OLLAMA_API_KEY}",
        "Content-Type": "application/json"
    }
    payload = {
        "model": OLLAMA_MODEL,
        "messages": [
            {"role": "system", "content": prompt["system"]},
            {"role": "user", "content": prompt["user"]}
        ],
        "temperature": 0.7,
        "max_tokens": 1500,
    }

    resp = requests.post(OLLAMA_URL, headers=headers, json=payload, timeout=90)
    resp.raise_for_status()
    data = resp.json()

    if "choices" in data and len(data["choices"]) > 0:
        return data["choices"][0]["message"]["content"]
    return "[No response from AI]"


def kp_chat_to_json(result: Dict) -> Dict:
    """Ensure the result is JSON-serializable."""
    import copy
    return copy.deepcopy(result)


# ═══════════════════════════════════════════════════════════════
# SELF-TEST
# ═══════════════════════════════════════════════════════════════

if __name__ == "__main__":
    from kp_engine import calculate_kp_chart
    import json

    print("=" * 70)
    print("KP AI CHAT ENGINE — SELF-TEST")
    print("=" * 70)

    chart = calculate_kp_chart(
        year=1990, month=5, day=15, hour=10.5,
        lat=26.1445, lon=91.7362, tz_offset=5.5, lang="as"
    )

    # Test Gosar analysis
    print("\n--- GOSAR (Jupiter Transit) Analysis ---")
    gosar = get_gosar_analysis(chart, "marriage", "as")
    print(gosar["analysis_text"])
    print(f"Shubh from Moon: {gosar['shubh_from_moon']}")
    print(f"Aspected planets: {gosar['aspected_planets']}")

    # Test full prediction (without AI call to save time)
    print("\n--- KP Chat Predict (structured only, no AI) ---")
    result = kp_chat_predict(
        chart,
        query="মোৰ বিবাহ কেতিয়া হ'ব?",
        lang="as",
        user_name="ৰাজ",
        gender="male",
        event_key_override="marriage"
    )

    print(f"Event: {result['event_label']}")
    print(f"Verdict: {result['kp_protocol'].get('verdict', 'N/A')}")
    print(f"CSL: {result['kp_protocol'].get('csl_planet', 'N/A')}")
    if result.get('marriage_timing'):
        print(f"Marriage windows: {result['marriage_timing']['total_windows']}")
    print(f"AI explanation available: {result['ai_explanation'] is not None}")

    print("\n" + "=" * 70)
    print("SELF-TEST COMPLETE")
    print("=" * 70)
