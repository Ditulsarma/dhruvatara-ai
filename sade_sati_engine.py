"""
Accurate Multilingual Shani Sade Sati & Dhaiya Engine (JSON-Driven)
===================================================================
Reads exact astronomical Saturn transit windows from `sade_sati.json`
(12 Moon signs, 2017-01-27 through 2108-09-28 including retrograde re-entries).

Provides pure, script-clean localization in all 4 supported languages:
  - 'as' (Assamese — uses ৰ/ৱ, zero Bengali র)
  - 'bn' (Bengali — uses র, zero Assamese ৰ/ৱ)
  - 'hi' (Hindi — pure Devanagari)
  - 'en' (English)

Renders cohesive, stylish, table-wise HTML for BOTH:
  - All PDF reports (mode="pdf") — standard & custom PDFs
  - Web result page (mode="web") — mobile-responsive cards/table
"""

import html
import json
import os
import unicodedata
from datetime import date, datetime
from typing import Any, Dict, List, Optional, Tuple

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
SADE_SATI_JSON_PATH = os.path.join(BASE_DIR, "sade_sati.json")

_CACHE: Dict[str, Any] = {"mtime": None, "data": None}

# Canonical keys in exact zodiac order (0=Aries/Mesh ... 11=Pisces/Meen)
ZODIAC_KEYS = [
    "Mesh", "Vrish", "Mithun", "Karkat", "Singha", "Kanya",
    "Tula", "Vrishchik", "Dhanu", "Makar", "Kumbha", "Meen",
]
ZODIAC_INDEX = {k.lower(): i for i, k in enumerate(ZODIAC_KEYS)}

# Alternate English names mapping to zodiac index 0..11
_ENGLISH_ALIASES = {
    "aries": 0, "mesh": 0, "mesha": 0,
    "taurus": 1, "vrish": 1, "vrishabha": 1, "brisha": 1,
    "gemini": 2, "mithun": 2, "mithuna": 2,
    "cancer": 3, "karkat": 3, "karka": 3, "karkata": 3,
    "leo": 4, "singha": 4, "simha": 4, "singh": 4,
    "virgo": 5, "kanya": 5,
    "libra": 6, "tula": 6,
    "scorpio": 7, "vrishchik": 7, "vrishchika": 7, "brischik": 7,
    "sagittarius": 8, "dhanu": 8, "dhanus": 8,
    "capricorn": 9, "makar": 9, "makara": 9,
    "aquarius": 10, "kumbha": 10, "kumbh": 10,
    "pisces": 11, "meen": 11, "meena": 11,
}

# Pure, script-clean localized Rashi names (no cross-script mixing)
RASHI_I18N: Dict[str, List[str]] = {
    "as": ["মেষ", "বৃষ", "মিথুন", "কৰ্কট", "সিংহ", "কন্যা", "তুলা", "বৃশ্চিক", "ধনু", "মকৰ", "কুম্ভ", "মীন"],
    "bn": ["মেষ", "বৃষ", "মিথুন", "কর্কট", "সিংহ", "কন্যা", "তুলা", "বৃশ্চিক", "ধনু", "মকর", "কুম্ভ", "মীন"],
    "hi": ["मेष", "वृष", "मिथुन", "कर्क", "सिंह", "कन्या", "तुला", "वृश्चिक", "धनु", "मकर", "कुंभ", "मीन"],
    "en": [
        "Mesh (Aries)", "Vrish (Taurus)", "Mithun (Gemini)", "Karkat (Cancer)",
        "Singha (Leo)", "Kanya (Virgo)", "Tula (Libra)", "Vrishchik (Scorpio)",
        "Dhanu (Sagittarius)", "Makar (Capricorn)", "Kumbha (Aquarius)", "Meen (Pisces)",
    ],
}

_UI_TEXT: Dict[str, Dict[str, Any]] = {
    "as": {
        "title": "শনিৰ সাৰে সাতি আৰু ধেয়াৰ সম্পূৰ্ণ সময়সূচী",
        "subtitle": "জন্ম চন্দ্ৰ ৰাশি অনুসৰি শনিৰ প্ৰকৃত ৰাশি পৰিৱৰ্তন (বক্ৰী পুনঃপ্ৰৱেশসহ)",
        "lbl_moon_sign": "চন্দ্ৰ ৰাশি",
        "lbl_current_status": "বৰ্তমান স্থিতি",
        "lbl_curr_next": "চলমান / পৰৱৰ্তী সময়",
        "lbl_summary": "মুঠ সময়কাল",
        "status_active": "চলমান",
        "status_inactive": "এতিয়া মুক্ত",
        "status_past": "সম্পন্ন",
        "status_upcoming": "আসন্ন",
        "next_prefix": "পৰৱৰ্তী:",
        "active_prefix": "চলমান:",
        "none_remaining": "বাকী নাই",
        "count_fmt": "{ss} টা সাৰে সাতি · {dh} টা ধেয়া",
        "type_sade_sati": "সাৰে সাতি",
        "type_dhaiya": "ধেয়া",
        "phase_uday": "উদয় (১ম চৰণ)",
        "phase_shikhar": "শিখৰ (২য় চৰণ)",
        "phase_astha": "অস্ত (৩য় চৰণ)",
        "phase_dhaiya_4": "৪ৰ্থ ভাব (কণ্টক শনি)",
        "phase_dhaiya_8": "৮ম ভাব (অষ্টম শনি)",
        "house_fmt": "চন্দ্ৰৰ পৰা {h}ম ভাব",
        "col_num": "#",
        "col_type": "প্ৰকাৰ",
        "col_rashi": "শনি ৰাশি",
        "col_phase": "চৰণ / অৱস্থান",
        "col_start": "আৰম্ভ তাৰিখ",
        "col_end": "সমাপ্তি তাৰিখ",
        "col_duration": "স্থায়িত্ব",
        "col_age": "বয়স (বছৰ)",
        "col_status": "স্থিতি",
        "dur_y": "ব.",
        "dur_m": "মা.",
        "dur_d": "দি.",
        "coverage_note": "টোকা: এই সূক্ষ্ম গ্ৰহচাৰ সূচী ২০১৭ চনৰ জানুৱাৰীৰ পৰা ২১০৮ চনলৈকে প্ৰকৃত জ্যোতিৰ্বৈজ্ঞানিক তাৰিখ (বক্ৰী পুনঃপ্ৰৱেশসহ) অনুসৰি প্ৰস্তুত কৰা হৈছে।",
        "empty": "এই চন্দ্ৰ ৰাশিৰ বাবে সাৰে সাতি তথ্য উপলব্ধ নহয়।",
        "guide_title": "চৰণ অনুসৰি প্ৰভাৱ, সাৱধানতা আৰু উপায়",
        "gcol_phase": "চৰণ / ভাব অৱস্থান",
        "gcol_effects": "মুখ্য প্ৰভাৱসমূহ",
        "gcol_remedy": "সাৱধানতা আৰু প্ৰতিকাৰ",
        "special_note_lbl": "বিশেষ দ্ৰষ্টব্য",
        "special_note": "শনি ন্যায়াধীশ গ্ৰহ। শৈশৱত ইয়াৰ প্ৰভাৱ তুলনামূলকভাৱে কম হয়; কৰ্মজীৱন আৰু মধ্য বয়সত ই আটাইতকৈ গুৰুত্বপূৰ্ণ হয়। সৎ কৰ্ম, ধৈৰ্য, শৃংখলা আৰু শনিবাৰৰ উপাসনাই সাৰে সাতিৰ অশুভ প্ৰভাৱ বহুগুণে কমায়।",
        "guide_rows": [
            (
                "১. উদয় (১ম চৰণ)",
                "চন্দ্ৰৰ পৰা দ্বাদশ ভাব (~২.৫ বছৰ)",
                "অপ্ৰত্যাশিত খৰচ বৃদ্ধি, কৰ্মক্ষেত্ৰত বিলম্ব বা মতানৈক্য, গুপ্ত শত্ৰুৰ সক্ৰিয়তা আৰু ভ্ৰমণৰ ক্লান্তি।",
                "বাজেট নিয়ন্ত্ৰণ কৰক, ডাঙৰ বিত্তীয় ঝুঁকি এৰাই চলক, দূৰণিৰ যাত্ৰাত সাৱধান হওক আৰু শনিবাৰে সৰিয়হৰ তেলৰ চাকি জ্বলাওক।"
            ),
            (
                "২. শিখৰ (২য় চৰণ)",
                "চন্দ্ৰৰ পৰা প্ৰথম ভাব / জন্ম ৰাশি (~২.৫ বছৰ)",
                "সাৰে সাতিৰ আটাইতকৈ গুৰুত্বপূৰ্ণ চৰণ — মানসিক চাপ, স্বাস্থ্যত সাৱধানতা, পৰিয়াল/সম্পৰ্কত ভুল বুজাবুজি আৰু পৰিশ্ৰম বৃদ্ধি।",
                "ধৈৰ্য আৰু মানসিক স্থিৰতা বজাই ৰাখক, তৰ্ক-বিতৰ্ক এৰাই চলক, নিয়মিত হনুমান চালিছা পাঠ কৰক আৰু দুখীয়াক দান-সাহায্য কৰক।"
            ),
            (
                "৩. অস্ত (৩য় চৰণ)",
                "চন্দ্ৰৰ পৰা দ্বিতীয় ভাব (~২.৫ বছৰ)",
                "আগৰ তুলনাত সকাহ আৰম্ভ হয়, তথাপি হঠাতে ধনহানি, কটু বাক্যৰ বাবে বিবাদ আৰু পিতৃ-মাতৃৰ স্বাস্থ্যত চিন্তা থাকিব পাৰে।",
                "কথা-বতৰাত সংযম ৰাখক, যান-বাহন চলোৱাত সাৱধান হওক, সম্পত্তিৰ লেনদেনত কাগজ-পত্ৰ ভালদৰে পৰীক্ষা কৰক আৰু বয়োজ্যেষ্ঠক সেৱা কৰক।"
            ),
            (
                "৪. ৪ৰ্থ ধেয়া (কণ্টক শনি)",
                "চন্দ্ৰৰ পৰা চতুৰ্থ ভাব (~২.৫ বছৰ)",
                "পাৰিবাৰিক অশান্তি, ঘৰ-মাটি বা বাহন সম্পৰ্কীয় কামত বাধা, মাতৃৰ স্বাস্থ্য চিন্তা আৰু কৰ্মক্ষেত্ৰত অধিক পৰিশ্ৰম।",
                "সম্পত্তি ক্ৰয়-বিক্ৰয়ত সতৰ্ক থাকক, পৰিয়ালত শান্তি বজাই ৰাখক, শনিবাৰে ব্ৰত বা জপ কৰক আৰু ক'লা তিল দান কৰক।"
            ),
            (
                "৫. ৮ম ধেয়া (অষ্টম শনি)",
                "চন্দ্ৰৰ পৰা অষ্টম ভাব (~২.৫ বছৰ)",
                "হঠাতে বাধা, স্বাস্থ্য বা অস্ত্ৰোপচাৰৰ আশংকা, কৰ্মজীৱনত সংগ্ৰাম, ভুল বুজাবুজি আৰু গোপন শত্ৰুৰ পৰা ক্ষতি।",
                "অতীব সাৱধানে বাহন চলাওক, বাক্য সংযম ৰাখক, স্বাস্থ্যৰ নিয়মিত পৰীক্ষা কৰাওক আৰু মহামৃত্যুঞ্জয় মন্ত্ৰ বা শনি স্তোত্ৰ পাঠ কৰক।"
            ),
        ],
    },
    "bn": {
        "title": "শনির সাড়ে সাতি ও ধৈয়ার সম্পূর্ণ সময়সূচি",
        "subtitle": "জন্ম চন্দ্র রাশি অনুযায়ী শনির প্রকৃত গোচর তারিখ (বক্রী পুনঃপ্রবেশসহ)",
        "lbl_moon_sign": "চন্দ্র রাশি",
        "lbl_current_status": "বর্তমান স্থিতি",
        "lbl_curr_next": "চলমান / পরবর্তী সময়",
        "lbl_summary": "মোট সময়কাল",
        "status_active": "চলমান",
        "status_inactive": "বর্তমানে মুক্ত",
        "status_past": "সম্পন্ন",
        "status_upcoming": "আসন্ন",
        "next_prefix": "পরবর্তী:",
        "active_prefix": "চলমান:",
        "none_remaining": "বাকি নেই",
        "count_fmt": "{ss}টি সাড়ে সাতি · {dh}টি ধৈয়া",
        "type_sade_sati": "সাড়ে সাতি",
        "type_dhaiya": "ধৈয়া",
        "phase_uday": "উদয় (১ম পর্যায়)",
        "phase_shikhar": "শিখর (২য় পর্যায়)",
        "phase_astha": "অস্ত (৩য় পর্যায়)",
        "phase_dhaiya_4": "৪র্থ ভাব (কণ্টক শনি)",
        "phase_dhaiya_8": "৮ম ভাব (অষ্টম শনি)",
        "house_fmt": "চন্দ্র থেকে {h}ম ভাব",
        "col_num": "#",
        "col_type": "ধরন",
        "col_rashi": "শনি রাশি",
        "col_phase": "পর্যায় / অবস্থান",
        "col_start": "শুরুর তারিখ",
        "col_end": "শেষের তারিখ",
        "col_duration": "স্থায়িত্ব",
        "col_age": "বয়স (বছর)",
        "col_status": "অবস্থা",
        "dur_y": "ব.",
        "dur_m": "মা.",
        "dur_d": "দি.",
        "coverage_note": "দ্রষ্টব্য: এই সূক্ষ্ম গোচর তালিকাটি জানুয়ারি ২০১৭ থেকে ২১০৮ সাল পর্যন্ত প্রকৃত জ্যোতির্বৈজ্ঞানিক তারিখ (বক্রী পুনঃপ্রবেশসহ) অনুযায়ী প্রস্তুত করা হয়েছে।",
        "empty": "এই চন্দ্র রাশির জন্য সাড়ে সাতির তথ্য পাওয়া যায়নি।",
        "guide_title": "পর্যায় অনুযায়ী প্রভাব, সতর্কতা ও প্রতিকার",
        "gcol_phase": "পর্যায় / ভাব অবস্থান",
        "gcol_effects": "মূল প্রভাবসমূহ",
        "gcol_remedy": "সতর্কতা ও প্রতিকার",
        "special_note_lbl": "বিশেষ দ্রষ্টব্য",
        "special_note": "শনি ন্যায়াধীশ গ্রহ। শৈশবে এর প্রভাব তুলনামূলক কম থাকে; কর্মজীবন ও মধ্যবয়সে এটি সবচেয়ে বেশি কার্যকর হয়। সৎকর্ম, ধৈর্য, শৃঙ্খলা ও শনিবারের উপাসনায় অশুভ প্রভাব অনেক কমে।",
        "guide_rows": [
            (
                "১. উদয় (১ম পর্যায়)",
                "চন্দ্র থেকে দ্বাদশ ভাব (~২.৫ বছর)",
                "অপ্রত্যাশিত খরচ বৃদ্ধি, কর্মক্ষেত্রে বিলম্ব বা মতানৈক্য, গুপ্ত শত্রুতা এবং ভ্রমণজনিত ক্লান্তি।",
                "বাজেট নিয়ন্ত্রণ করুন, বড় আর্থিক ঝুঁকি এড়িয়ে চলুন, দূরযাত্রায় সতর্ক থাকুন এবং শনিবার সরিষার তেলের প্রদীপ জ্বালান।"
            ),
            (
                "২. শিখর (২য় পর্যায়)",
                "চন্দ্র থেকে প্রথম ভাব / জন্ম রাশি (~২.৫ বছর)",
                "সাড়ে সাতির সবচেয়ে গুরুত্বপূর্ণ পর্যায় — মানসিক চাপ, স্বাস্থ্য সচেতনতা, সম্পর্কে ভুল বোঝাবুঝি ও পরিশ্রম বৃদ্ধি।",
                "ধৈর্য ও মানসিক স্থিরতা বজায় রাখুন, তর্ক এড়িয়ে চলুন, নিয়মিত হনুমান চালিশা পাঠ করুন এবং দরিদ্রদের সাহায্য করুন।"
            ),
            (
                "৩. অস্ত (৩য় পর্যায়)",
                "চন্দ্র থেকে দ্বিতীয় ভাব (~২.৫ বছর)",
                "আগের তুলনায় স্বস্তি শুরু হয়, তবে হঠাৎ অর্থহানি, কটু বাক্যে বিবাদ ও পিতামাতার স্বাস্থ্য চিন্তা থাকতে পারে।",
                "কথাবার্তায় সংযম রাখুন, যানবাহন চালনায় সতর্ক হন, সম্পত্তি লেনদেনে কাগজপত্র যাচাই করুন এবং গুরুজনদের সেবা করুন।"
            ),
            (
                "৪. ৪র্থ ধৈয়া (কণ্টক শনি)",
                "চন্দ্র থেকে চতুর্থ ভাব (~২.৫ বছর)",
                "পারিবারিক অশান্তি, গৃহ বা যানবাহন সংক্রান্ত কাজে বাধা, মায়ের স্বাস্থ্য চিন্তা ও কর্মক্ষেত্রে অতিরিক্ত পরিশ্রম।",
                "সম্পত্তি কেনাবেচায় সতর্ক থাকুন, পরিবারে শান্তি বজায় রাখুন, শনিবার শনি উপাসনা করুন এবং কালো তিল দান করুন।"
            ),
            (
                "৫. ৮ম ধৈয়া (অষ্টম শনি)",
                "চন্দ্র থেকে অষ্টম ভাব (~২.৫ বছর)",
                "হঠাৎ বাধা, স্বাস্থ্য বা অস্ত্রোপচারের আশঙ্কা, কর্মজীবনে সংগ্রাম, ভুল বোঝাবুঝি ও গোপন শত্রুর ক্ষতি।",
                "সাবধানে গাড়ি চালান, বাক্য সংযম করুন, নিয়মিত স্বাস্থ্য পরীক্ষা করান এবং মহামৃত্যুঞ্জয় মন্ত্র বা শনি স্তোত্র পাঠ করুন।"
            ),
        ],
    },
    "hi": {
        "title": "शनि की साढ़े साती और ढैय्या की संपूर्ण समय-सारिणी",
        "subtitle": "जन्म चंद्र राशि अनुसार शनि के सटीक गोचर दिनांक (वक्री पुनः प्रवेश सहित)",
        "lbl_moon_sign": "चंद्र राशि",
        "lbl_current_status": "वर्तमान स्थिति",
        "lbl_curr_next": "चल रही / आगामी अवधि",
        "lbl_summary": "कुल अवधियाँ",
        "status_active": "चल रही है",
        "status_inactive": "वर्तमान में मुक्त",
        "status_past": "पूर्ण",
        "status_upcoming": "आगामी",
        "next_prefix": "अगली:",
        "active_prefix": "सक्रिय:",
        "none_remaining": "शेष नहीं",
        "count_fmt": "{ss} साढ़े साती · {dh} ढैय्या",
        "type_sade_sati": "साढ़े साती",
        "type_dhaiya": "ढैय्या",
        "phase_uday": "उदय (प्रथम चरण)",
        "phase_shikhar": "शिखर (द्वितीय चरण)",
        "phase_astha": "अस्त (तृतीय चरण)",
        "phase_dhaiya_4": "चतुर्थ भाव (कंटक शनि)",
        "phase_dhaiya_8": "अष्टम भाव (अष्टम शनि)",
        "house_fmt": "चंद्र से {h}वाँ भाव",
        "col_num": "#",
        "col_type": "प्रकार",
        "col_rashi": "शनि राशि",
        "col_phase": "चरण / स्थान",
        "col_start": "प्रारंभ तिथि",
        "col_end": "समाप्ति तिथि",
        "col_duration": "अवधि",
        "col_age": "आयु (वर्ष)",
        "col_status": "स्थिति",
        "dur_y": "व.",
        "dur_m": "मा.",
        "dur_d": "दि.",
        "coverage_note": "नोट: यह सटीक गोचर सारिणी जनवरी 2017 से 2108 तक के वास्तविक खगोलीय दिनांक (वक्री पुनः प्रवेश सहित) के आधार पर तैयार की गई है।",
        "empty": "इस चंद्र राशि के लिए साढ़े साती विवरण उपलब्ध नहीं है।",
        "guide_title": "चरण अनुसार प्रभाव, सावधानियाँ एवं उपाय",
        "gcol_phase": "चरण / भाव स्थान",
        "gcol_effects": "मुख्य प्रभाव",
        "gcol_remedy": "सावधानियाँ एवं उपाय",
        "special_note_lbl": "विशेष टिप्पणी",
        "special_note": "शनि न्याय के देवता हैं। बचपन में इसका प्रभाव अपेक्षाकृत कम रहता है, जबकि कर्मजीवन व मध्य आयु में अधिक स्पष्ट होता है। सत्कर्म, धैर्य, अनुशासन और शनिवार की आराधना से अशुभ प्रभाव काफी कम होता है।",
        "guide_rows": [
            (
                "1. उदय (प्रथम चरण)",
                "चंद्र से बारहवाँ भाव (~2.5 वर्ष)",
                "अप्रत्याशित खर्च बढ़ना, कार्यक्षेत्र में विलंब या मतभेद, गुप्त शत्रुओं की सक्रियता और यात्रा की थकान।",
                "बजट नियंत्रित रखें, बड़े आर्थिक जोखिम से बचें, लंबी यात्रा में सतर्क रहें और शनिवार को सरसों के तेल का दीपक जलाएँ।"
            ),
            (
                "2. शिखर (द्वितीय चरण)",
                "चंद्र से प्रथम भाव / जन्म राशि (~2.5 वर्ष)",
                "साढ़े साती का सबसे महत्वपूर्ण चरण — मानसिक तनाव, स्वास्थ्य पर ध्यान, रिश्तों में गलतफहमी और परिश्रम में वृद्धि।",
                "धैर्य और मानसिक संतुलन बनाए रखें, वाद-विवाद से बचें, नियमित हनुमान चालीसा पढ़ें और जरूरतमंदों की सहायता करें।"
            ),
            (
                "3. अस्त (तृतीय चरण)",
                "चंद्र से द्वितीय भाव (~2.5 वर्ष)",
                "पहले से राहत मिलती है, फिर भी अचानक धन हानि, कठोर वाणी से विवाद और माता-पिता के स्वास्थ्य की चिंता रह सकती है।",
                "वाणी पर संयम रखें, वाहन सावधानी से चलाएँ, संपत्ति लेनदेन के दस्तावेज़ जाँचें और बड़ों की सेवा करें।"
            ),
            (
                "4. चतुर्थ ढैय्या (कंटक शनि)",
                "चंद्र से चतुर्थ भाव (~2.5 वर्ष)",
                "पारिवारिक अशांति, मकान/वाहन संबंधी कार्यों में बाधा, माता के स्वास्थ्य की चिंता और कार्यक्षेत्र में अधिक मेहनत।",
                "संपत्ति क्रय-विक्रय में सावधानी रखें, परिवार में शांति बनाए रखें, शनिवार को शनि साधना करें और काले तिल दान करें।"
            ),
            (
                "5. अष्टम ढैय्या (अष्टम शनि)",
                "चंद्र से अष्टम भाव (~2.5 वर्ष)",
                "अचानक रुकावटें, स्वास्थ्य या शल्य-चिकित्सा की आशंका, कर्मक्षेत्र में संघर्ष, गलतफहमी और गुप्त विरोध।",
                "वाहन अत्यंत सावधानी से चलाएँ, वाणी नियंत्रित रखें, नियमित स्वास्थ्य जाँच कराएँ और महामृत्युंजय मंत्र या शनि स्तोत्र का पाठ करें।"
            ),
        ],
    },
    "en": {
        "title": "Complete Shani Sade Sati & Dhaiya Schedule",
        "subtitle": "Exact astronomical Saturn transit periods by Moon Sign (including retrograde re-entries)",
        "lbl_moon_sign": "Moon Sign",
        "lbl_current_status": "Current Status",
        "lbl_curr_next": "Active / Next Period",
        "lbl_summary": "Total Records",
        "status_active": "Active Now",
        "status_inactive": "Not Active",
        "status_past": "Completed",
        "status_upcoming": "Upcoming",
        "next_prefix": "Next:",
        "active_prefix": "Active:",
        "none_remaining": "None remaining",
        "count_fmt": "{ss} Sade Sati · {dh} Dhaiya",
        "type_sade_sati": "Sade Sati",
        "type_dhaiya": "Dhaiya",
        "phase_uday": "Uday (Rising · 1st)",
        "phase_shikhar": "Shikhar (Peak · 2nd)",
        "phase_astha": "Astha (Setting · 3rd)",
        "phase_dhaiya_4": "4th House (Kantak Shani)",
        "phase_dhaiya_8": "8th House (Ashtama Shani)",
        "house_fmt": "{h}th from Moon",
        "col_num": "#",
        "col_type": "Type",
        "col_rashi": "Saturn Sign",
        "col_phase": "Phase / House",
        "col_start": "Start Date",
        "col_end": "End Date",
        "col_duration": "Duration",
        "col_age": "Age (yrs)",
        "col_status": "Status",
        "dur_y": "y",
        "dur_m": "m",
        "dur_d": "d",
        "coverage_note": "Note: These exact Saturn transit dates (including retrograde re-entries) are sourced from the astronomical dataset covering Jan 2017 to Sep 2108.",
        "empty": "No Sade Sati records available for this Moon Sign.",
        "guide_title": "Phase-Wise Effects, Precautions & Remedies",
        "gcol_phase": "Phase / House Position",
        "gcol_effects": "Key Life Effects",
        "gcol_remedy": "Precautions & Remedies",
        "special_note_lbl": "Special Note",
        "special_note": "Saturn (Shani) is the planet of justice and karma. Effects are typically gentler in childhood and most defining during career and mid-life. Integrity, patience, discipline, and Saturday remedies significantly reduce harshness.",
        "guide_rows": [
            (
                "1. Rising (Uday)",
                "12th House from Moon (~2.5 yrs)",
                "Unexpected expenses, workplace delays or friction, hidden opposition, and travel fatigue.",
                "Control budgets, avoid high-risk speculation, stay alert during long travel, and light a mustard-oil lamp on Saturdays."
            ),
            (
                "2. Peak (Shikhar)",
                "1st House / Natal Moon (~2.5 yrs)",
                "The most intense phase — mental stress, health vigilance, relationship misunderstandings, and heavier workload.",
                "Practice patience and calm focus, avoid unnecessary arguments, recite Hanuman Chalisa regularly, and help the needy."
            ),
            (
                "3. Setting (Astha)",
                "2nd House from Moon (~2.5 yrs)",
                "Gradual relief begins, though sudden expenses, harsh-speech conflicts, and parents' health may still require attention.",
                "Speak thoughtfully, drive carefully, verify property/financial paperwork thoroughly, and respect elders."
            ),
            (
                "4. 4th House Dhaiya (Kantak Shani)",
                "4th House from Moon (~2.5 yrs)",
                "Domestic restlessness, property/vehicle hurdles, concern for mother's health, and extra work pressure.",
                "Be cautious in real-estate deals, keep peace at home, observe Saturday discipline, and donate black sesame seeds."
            ),
            (
                "5. 8th House Dhaiya (Ashtama Shani)",
                "8th House from Moon (~2.5 yrs)",
                "Sudden setbacks, health or surgical caution, career struggle, misunderstandings, and hidden obstacles.",
                "Drive with extra care, watch speech, schedule regular health checkups, and chant Mahamrityunjaya Mantra or Shani Stotra."
            ),
        ],
    },
}


def _norm_lang(lang: str) -> str:
    l = (lang or "as").strip().lower()
    return l if l in ("as", "bn", "hi", "en") else "as"


def _esc(val: Any) -> str:
    return html.escape("" if val is None else str(val), quote=True)


def _normalize_indic(s: str) -> str:
    if not s:
        return ""
    s = unicodedata.normalize("NFC", s.strip().lower())
    # Fold Assamese ৰ/ৱ to Bengali র/ব for cross-variant lookup matching only
    return s.replace("\u09f0", "\u09b0").replace("\u09f1", "\u09ac")


def load_sade_sati_data() -> Dict[str, List[Dict[str, Any]]]:
    """Load and cache `sade_sati.json` using UTF-8-SIG (handles BOM cleanly)."""
    if not os.path.exists(SADE_SATI_JSON_PATH):
        return {}
    mtime = os.path.getmtime(SADE_SATI_JSON_PATH)
    if _CACHE["data"] is not None and _CACHE["mtime"] == mtime:
        return _CACHE["data"]
    with open(SADE_SATI_JSON_PATH, "r", encoding="utf-8-sig") as f:
        data = json.load(f)
    _CACHE["mtime"] = mtime
    _CACHE["data"] = data
    return data


def resolve_moon_rashi_index(moon_rasi: Any) -> Optional[int]:
    """Resolve any zodiac index (0..11), English key/name, or Indic name to 0..11."""
    if moon_rasi is None:
        return None
    if isinstance(moon_rasi, int) and 0 <= moon_rasi <= 11:
        return moon_rasi
    raw = str(moon_rasi).strip()
    if not raw:
        return None
    if raw.isdigit():
        idx = int(raw)
        if 0 <= idx <= 11:
            return idx
    low = raw.lower()
    if low in ZODIAC_INDEX:
        return ZODIAC_INDEX[low]
    first_tok = low.split("(")[0].split()[0].strip()
    if first_tok in _ENGLISH_ALIASES:
        return _ENGLISH_ALIASES[first_tok]
    if low in _ENGLISH_ALIASES:
        return _ENGLISH_ALIASES[low]
    # Check parentheses e.g. "Meen (Pisces)"
    if "(" in low and ")" in low:
        inner = low.split("(", 1)[1].split(")", 1)[0].strip()
        if inner in _ENGLISH_ALIASES:
            return _ENGLISH_ALIASES[inner]
    norm = _normalize_indic(raw)
    for lcode in ("as", "bn", "hi", "en"):
        for idx, name in enumerate(RASHI_I18N[lcode]):
            if _normalize_indic(name) == norm:
                return idx
    return None


def _parse_dob(user_dob: str) -> Optional[date]:
    s = (user_dob or "").strip()
    if not s:
        return None
    for fmt in ("%Y-%m-%d", "%d-%m-%Y", "%d/%m/%Y"):
        try:
            return datetime.strptime(s[:10], fmt).date()
        except ValueError:
            continue
    return None


def _format_duration(days: int, ui: Dict[str, Any]) -> str:
    if days <= 0:
        return f"1 {ui['dur_d']}"
    years = days // 365
    rem = days % 365
    months = rem // 30
    d_rem = rem % 30
    parts = []
    if years:
        parts.append(f"{years} {ui['dur_y']}")
    if months:
        parts.append(f"{months} {ui['dur_m']}")
    if not years and d_rem:
        parts.append(f"{d_rem} {ui['dur_d']}")
    return " ".join(parts) if parts else f"{days} {ui['dur_d']}"


def _house_ordinal_label(house_num: int, lang: str, ui: Dict[str, Any]) -> str:
    if lang == "en":
        sfx = {1: "st", 2: "nd", 3: "rd"}.get(house_num, "th")
        return f"{house_num}{sfx} from Moon"
    if lang == "hi":
        return f"चंद्र से {house_num}वाँ भाव"
    if lang == "bn":
        sfx_bn = {1: "ম", 2: "য়", 4: "র্থ", 8: "ম", 12: "শ"}.get(house_num, "ম")
        return f"চন্দ্র থেকে {house_num}{sfx_bn} ভাব"
    # Assamese
    sfx_as = {1: "ম", 2: "য়", 4: "ৰ্থ", 8: "ম", 12: "শ"}.get(house_num, "ম")
    return f"চন্দ্ৰৰ পৰা {house_num}{sfx_as} ভাব"


def get_sade_sati_report(
    moon_rasi: Any,
    user_dob: str = "",
    lang: str = "as",
    today: Optional[date] = None,
) -> Dict[str, Any]:
    """Compute accurate Sade Sati & Dhaiya schedule directly from `sade_sati.json`."""
    lcode = _norm_lang(lang)
    ui = _UI_TEXT[lcode]
    moon_idx = resolve_moon_rashi_index(moon_rasi)
    today = today or date.today()
    birth_date = _parse_dob(user_dob)
    dataset = load_sade_sati_data()

    if moon_idx is None or not dataset:
        return {
            "moon_idx": moon_idx,
            "moon_rashi": RASHI_I18N[lcode][moon_idx] if moon_idx is not None else str(moon_rasi or ""),
            "events": [],
            "active_events": [],
            "next_event": None,
            "sade_sati_count": 0,
            "dhaiya_count": 0,
            "coverage_note": "",
            "lang": lcode,
            "ui": ui,
        }

    moon_key = ZODIAC_KEYS[moon_idx]
    raw_rows = dataset.get(moon_key) or []
    events: List[Dict[str, Any]] = []
    ss_count = 0
    dh_count = 0
    dataset_min = date(2017, 1, 27)

    for row in raw_rows:
        try:
            sd = datetime.strptime(row["start_date"], "%Y-%m-%d").date()
            ed = datetime.strptime(row["end_date"], "%Y-%m-%d").date()
        except Exception:
            continue

        # Exclude transits that already ended before birth
        if birth_date and ed < birth_date:
            continue

        shani_idx = resolve_moon_rashi_index(row.get("rashi_en") or row.get("rashi_bn"))
        if shani_idx is None:
            continue

        rel = (shani_idx - moon_idx) % 12
        house_num = rel + 1
        type_en = (row.get("type_en") or "").strip().lower()
        phase_en = (row.get("phase_en") or "").strip().lower()
        is_ss = "sade" in type_en or rel in (11, 0, 1)

        if is_ss:
            type_code = "sade_sati"
            type_label = ui["type_sade_sati"]
            ss_count += 1
            if "uday" in phase_en or "rising" in phase_en or rel == 11:
                phase_code = "uday"
                phase_label = ui["phase_uday"]
                house_num = 12
            elif "shikhar" in phase_en or "peak" in phase_en or rel == 0:
                phase_code = "shikhar"
                phase_label = ui["phase_shikhar"]
                house_num = 1
            else:
                phase_code = "astha"
                phase_label = ui["phase_astha"]
                house_num = 2
        else:
            type_code = "dhaiya"
            type_label = ui["type_dhaiya"]
            dh_count += 1
            if rel == 3:
                phase_code = "dhaiya_4"
                phase_label = ui["phase_dhaiya_4"]
                house_num = 4
            elif rel == 7:
                phase_code = "dhaiya_8"
                phase_label = ui["phase_dhaiya_8"]
                house_num = 8
            else:
                phase_code = f"dhaiya_{house_num}"
                phase_label = _house_ordinal_label(house_num, lcode, ui)

        duration_days = (ed - sd).days + 1
        if ed < today:
            status = "past"
            status_label = ui["status_past"]
        elif sd <= today <= ed:
            status = "active"
            status_label = ui["status_active"]
        else:
            status = "upcoming"
            status_label = ui["status_upcoming"]

        age_start: Optional[float] = None
        age_end: Optional[float] = None
        age_display = "—"
        if birth_date:
            a_s = max(0.0, (sd - birth_date).days / 365.25)
            a_e = max(0.0, (ed - birth_date).days / 365.25)
            age_start = round(a_s, 1)
            age_end = round(a_e, 1)
            age_display = f"{age_start:.1f} – {age_end:.1f}"

        events.append({
            "idx": len(events) + 1,
            "type_code": type_code,
            "type_label": type_label,
            "phase_code": phase_code,
            "phase": phase_label,
            "house_num": house_num,
            "house_label": _house_ordinal_label(house_num, lcode, ui),
            "rasi": RASHI_I18N[lcode][shani_idx],
            "rasi_idx": shani_idx,
            "start_date_iso": sd.isoformat(),
            "end_date_iso": ed.isoformat(),
            "start_date_display": sd.strftime("%d/%m/%Y"),
            "end_date_display": ed.strftime("%d/%m/%Y"),
            "year_start": sd.year,
            "year_end": ed.year,
            "duration_days": duration_days,
            "duration_str": _format_duration(duration_days, ui),
            "age_start": age_start if age_start is not None else 0.0,
            "age_end": age_end if age_end is not None else 0.0,
            "age_display": age_display,
            "has_dob": birth_date is not None,
            "status": status,
            "status_label": status_label,
        })

    active_events = [e for e in events if e["status"] == "active"]
    next_event = next((e for e in events if e["status"] == "upcoming"), None)
    coverage_note = ui["coverage_note"] if (birth_date is None or birth_date < dataset_min) else ""

    return {
        "moon_idx": moon_idx,
        "moon_key": moon_key,
        "moon_rashi": RASHI_I18N[lcode][moon_idx],
        "events": events,
        "active_events": active_events,
        "next_event": next_event,
        "sade_sati_count": ss_count,
        "dhaiya_count": dh_count,
        "coverage_note": coverage_note,
        "lang": lcode,
        "ui": ui,
    }


def get_sade_sati_events(
    moon_rasi: Any,
    user_dob: str = "",
    lang: str = "as",
    today: Optional[date] = None,
) -> List[Dict[str, Any]]:
    """Backwards-compatible event list getter powered strictly by `sade_sati.json`."""
    return get_sade_sati_report(moon_rasi, user_dob=user_dob, lang=lang, today=today)["events"]


def render_sade_sati_html(report: Dict[str, Any], mode: str = "pdf") -> str:
    """Render stylish table-wise Sade Sati & Dhaiya HTML for PDF or Web."""
    ui = report.get("ui") or _UI_TEXT[_norm_lang(report.get("lang", "as"))]
    events = report.get("events") or []
    if not events:
        return f'<div class="ss-v2-empty">{_esc(ui["empty"])}</div>'

    active_ev = (report.get("active_events") or [None])[0]
    next_ev = report.get("next_event")
    has_dob = any(e.get("has_dob") for e in events)

    if active_ev:
        status_cls = "ss-stat-active"
        status_txt = f"● {_esc(ui['status_active'])} — {_esc(active_ev['type_label'])} ({_esc(active_ev['phase'])})"
        curr_next_txt = f"{_esc(active_ev['start_date_display'])} → {_esc(active_ev['end_date_display'])}"
    else:
        status_cls = "ss-stat-safe"
        status_txt = f"✓ {_esc(ui['status_inactive'])}"
        if next_ev:
            curr_next_txt = (
                f"{_esc(ui['next_prefix'])} {_esc(next_ev['type_label'])} "
                f"({_esc(next_ev['start_date_display'])})"
            )
        else:
            curr_next_txt = _esc(ui["none_remaining"])

    summary_val = ui["count_fmt"].format(
        ss=report.get("sade_sati_count", 0),
        dh=report.get("dhaiya_count", 0),
    )

    # Transit rows
    rows_html: List[str] = []
    for e in events:
        row_classes = []
        if e["status"] == "active":
            row_classes.append("ss-row-active")
        elif e["status"] == "past":
            row_classes.append("ss-row-past")
        elif e["phase_code"] == "shikhar":
            row_classes.append("ss-row-peak")
        elif e["type_code"] == "dhaiya":
            row_classes.append("ss-row-dhaiya")
        cls_attr = f' class="{" ".join(row_classes)}"' if row_classes else ""

        type_badge_cls = "ss-badge-ss" if e["type_code"] == "sade_sati" else "ss-badge-dh"
        st_badge_cls = (
            "ss-st-active" if e["status"] == "active"
            else ("ss-st-past" if e["status"] == "past" else "ss-st-upcoming")
        )
        age_cell = f'<td class="ss-num" data-label="{_esc(ui["col_age"])}">{_esc(e["age_display"])}</td>' if has_dob else ""
        rows_html.append(
            f"<tr{cls_attr}>"
            f'<td class="ss-num" data-label="{_esc(ui["col_num"])}">{e["idx"]}</td>'
            f'<td data-label="{_esc(ui["col_type"])}"><span class="ss-badge {type_badge_cls}">{_esc(e["type_label"])}</span></td>'
            f'<td class="ss-rashi" data-label="{_esc(ui["col_rashi"])}">{_esc(e["rasi"])}</td>'
            f'<td class="ss-phase" data-label="{_esc(ui["col_phase"])}">'
            f'<div class="ss-phase-main">{_esc(e["phase"])}</div>'
            f'<div class="ss-phase-sub">{_esc(e["house_label"])}</div>'
            f"</td>"
            f'<td class="ss-date" data-label="{_esc(ui["col_start"])}">{_esc(e["start_date_display"])}</td>'
            f'<td class="ss-date" data-label="{_esc(ui["col_end"])}">{_esc(e["end_date_display"])}</td>'
            f'<td class="ss-dur" data-label="{_esc(ui["col_duration"])}">{_esc(e["duration_str"])}</td>'
            f"{age_cell}"
            f'<td data-label="{_esc(ui["col_status"])}"><span class="ss-st {st_badge_cls}">{_esc(e["status_label"])}</span></td>'
            "</tr>"
        )

    age_th = f'<th>{_esc(ui["col_age"])}</th>' if has_dob else ""
    cov_html = (
        f'<div class="ss-v2-cov">{_esc(report["coverage_note"])}</div>'
        if report.get("coverage_note")
        else ""
    )

    # Guide table (5 crisp rows replacing old multi-page prose)
    guide_rows_html: List[str] = []
    for idx_g, (g_phase, g_house, g_eff, g_rem) in enumerate(ui["guide_rows"]):
        g_cls = "ss-guide-peak" if idx_g == 1 else ("ss-guide-dhaiya" if idx_g >= 3 else "")
        guide_rows_html.append(
            f'<tr class="{g_cls}">'
            f'<td class="ss-g-phase" data-label="{_esc(ui["gcol_phase"])}">'
            f'<div class="ss-g-title">{_esc(g_phase)}</div>'
            f'<div class="ss-g-sub">{_esc(g_house)}</div>'
            f"</td>"
            f'<td class="ss-g-text" data-label="{_esc(ui["gcol_effects"])}">{_esc(g_eff)}</td>'
            f'<td class="ss-g-rem" data-label="{_esc(ui["gcol_remedy"])}">{_esc(g_rem)}</td>'
            "</tr>"
        )

    wrap_cls = "ss-v2-wrap ss-v2-pdf" if mode == "pdf" else "ss-v2-wrap ss-v2-web"
    scroll_open = '<div class="ss-v2-scroll">' if mode == "web" else ""
    scroll_close = "</div>" if mode == "web" else ""

    return f"""
    <div class="{wrap_cls}">
        <div class="ss-v2-hero">
            <div class="ss-v2-hero-title">🪐 {_esc(ui["title"])}</div>
            <div class="ss-v2-hero-sub">{_esc(ui["subtitle"])}</div>
            <div class="ss-v2-stats">
                <div class="ss-v2-stat">
                    <span class="ss-v2-stat-lbl">{_esc(ui["lbl_moon_sign"])}</span>
                    <span class="ss-v2-stat-val">{_esc(report.get("moon_rashi"))}</span>
                </div>
                <div class="ss-v2-stat {status_cls}">
                    <span class="ss-v2-stat-lbl">{_esc(ui["lbl_current_status"])}</span>
                    <span class="ss-v2-stat-val">{status_txt}</span>
                </div>
                <div class="ss-v2-stat">
                    <span class="ss-v2-stat-lbl">{_esc(ui["lbl_curr_next"])}</span>
                    <span class="ss-v2-stat-val">{curr_next_txt}</span>
                </div>
                <div class="ss-v2-stat">
                    <span class="ss-v2-stat-lbl">{_esc(ui["lbl_summary"])}</span>
                    <span class="ss-v2-stat-val">{_esc(summary_val)}</span>
                </div>
            </div>
        </div>

        {cov_html}

        {scroll_open}
        <table class="ss-v2-table">
            <thead>
                <tr>
                    <th>{_esc(ui["col_num"])}</th>
                    <th>{_esc(ui["col_type"])}</th>
                    <th>{_esc(ui["col_rashi"])}</th>
                    <th>{_esc(ui["col_phase"])}</th>
                    <th>{_esc(ui["col_start"])}</th>
                    <th>{_esc(ui["col_end"])}</th>
                    <th>{_esc(ui["col_duration"])}</th>
                    {age_th}
                    <th>{_esc(ui["col_status"])}</th>
                </tr>
            </thead>
            <tbody>
                {"".join(rows_html)}
            </tbody>
        </table>
        {scroll_close}

        <div class="ss-v2-guide-head">📋 {_esc(ui["guide_title"])}</div>
        {scroll_open}
        <table class="ss-v2-guide-table">
            <thead>
                <tr>
                    <th>{_esc(ui["gcol_phase"])}</th>
                    <th>{_esc(ui["gcol_effects"])}</th>
                    <th>{_esc(ui["gcol_remedy"])}</th>
                </tr>
            </thead>
            <tbody>
                {"".join(guide_rows_html)}
            </tbody>
        </table>
        {scroll_close}

        <div class="ss-v2-note">
            <strong>{_esc(ui["special_note_lbl"])}:</strong> {_esc(ui["special_note"])}
        </div>
    </div>
    """
