"""
ধ্ৰুৱতৰা AI - ৰাশিফল ইঞ্জিন (Rashifal Engine)
============================================================
Serves multilingual Daily Rashiphal from local JSON files
(daily_rashiphal_As.json, daily_rashiphal_bn.json, daily_rashiphal_hi.json, daily_rashiphal_en.json)
and supports AI-powered Rashiphal generation for subscribed users.
"""

import json
import os
from datetime import datetime
import requests

# ─── Ollama API Configuration ───────────────────────────────────
OLLAMA_API_KEY = "7c80477b1eed432db28cc89ff8c7b802.tFh71EvzfaFxZ6Lye2nMK4vp"
OLLAMA_MODEL = "gemini-3-flash-preview:cloud"
OLLAMA_URL = "https://ollama.com/v1/chat/completions"

BASE_DIR = os.path.dirname(os.path.abspath(__file__))

DAILY_RASHIPHAL_FILES = {
    "as": "daily_rashiphal_As.json",
    "bn": "daily_rashiphal_bn.json",
    "hi": "daily_rashiphal_hi.json",
    "en": "daily_rashiphal_en.json",
}

MONTHLY_RASHIPHAL_FILES = {
    "as": "monthly_rashiphal_As.json",
    "bn": "monthly_rashiphal_bn.json",
    "hi": "monthly_rashiphal_hi.json",
    "en": "monthly_rashiphal_en.json",
}

_DAILY_JSON_CACHE = {}
_MONTHLY_JSON_CACHE = {}

MONTH_NAMES_I18N = {
    1:  {"as": "জানুৱাৰী",   "bn": "জানুয়ারি",   "hi": "जनवरी",   "en": "January"},
    2:  {"as": "ফেব্ৰুৱাৰী", "bn": "ফেব্রুয়ারি",  "hi": "फ़रवरी",  "en": "February"},
    3:  {"as": "মাৰ্চ",      "bn": "মার্চ",      "hi": "मार्च",   "en": "March"},
    4:  {"as": "এপ্ৰিল",     "bn": "এপ্রিল",     "hi": "अप्रैल",  "en": "April"},
    5:  {"as": "মে'",        "bn": "মে",        "hi": "मई",      "en": "May"},
    6:  {"as": "জুন",       "bn": "জুন",       "hi": "जून",     "en": "June"},
    7:  {"as": "জুলাই",     "bn": "জুলাই",     "hi": "जुलाई",   "en": "July"},
    8:  {"as": "আগষ্ট",     "bn": "আগস্ট",     "hi": "अगस्त",   "en": "August"},
    9:  {"as": "ছেপ্টেম্বৰ", "bn": "সেপ্টেম্বর", "hi": "सितंबर", "en": "September"},
    10: {"as": "অক্টোবৰ",    "bn": "অক্টোবর",    "hi": "अक्टूबर", "en": "October"},
    11: {"as": "নৱেম্বৰ",    "bn": "নভেম্বর",    "hi": "नवंबर",   "en": "November"},
    12: {"as": "ডিচেম্বৰ",    "bn": "ডিসেম্বর",    "hi": "दिसंबर",  "en": "December"},
}

# ─── Rashi Names & Metadata ────────────────────────────────────
RASHI_NAMES = [
    "মেষ", "বৃষ", "মিথুন", "কৰ্কট", "সিংহ", "কন্যা",
    "তুলা", "বৃশ্চিক", "ধনু", "মকৰ", "কুম্ভ", "মীন"
]

RASHI_SLUGS = [
    "aries", "taurus", "gemini", "cancer", "leo", "virgo",
    "libra", "scorpio", "sagittarius", "capricorn", "aquarius", "pisces"
]

RASHI_EMOJIS = {
    "মেষ": "♈", "বৃষ": "♉", "মিথুন": "♊", "কৰ্কট": "♋",
    "সিংহ": "♌", "কন্যা": "♍", "তুলা": "♎", "বৃশ্চিক": "♏",
    "ধনু": "♐", "মকৰ": "♑", "কুম্ভ": "♒", "মীন": "♓"
}

PERIOD_LABELS = {
    "daily": "দৈনিক ৰাশিফল",
    "monthly": "মাহেকীয়া ৰাশিফল",
    "yearly": "বছেৰেকীয়া ৰাশিফল"
}

PERIOD_LABELS_I18N = {
    "as": {"daily": "দৈনিক ৰাশিফল", "monthly": "মাহেকীয়া ৰাশিফল", "yearly": "বছেৰেকীয়া ৰাশিফল"},
    "bn": {"daily": "দৈনিক রাশিফল", "monthly": "মাসিক রাশিফল", "yearly": "বার্ষিক রাশিফল"},
    "hi": {"daily": "दैनिक राशिफल", "monthly": "मासिक राशिफल", "yearly": "वार्षिक राशिफल"},
    "en": {"daily": "Daily Horoscope", "monthly": "Monthly Horoscope", "yearly": "Yearly Horoscope"},
}

DAILY_SECTION_LABELS = {
    "as": {
        "planetary_influence": "গ্ৰহ-নক্ষত্ৰৰ প্ৰভাৱ",
        "health": "স্বাস্থ্য",
        "love": "প্ৰেম আৰু সম্পৰ্ক",
        "education": "শিক্ষা",
        "career": "কৰ্ম আৰু বৃত্তি",
        "lucky_color": "শুভ ৰং",
        "remedy": "প্ৰতিকাৰ",
    },
    "bn": {
        "planetary_influence": "গ্রহ-নক্ষত্রের প্রভাব",
        "health": "স্বাস্থ্য",
        "love": "প্রেম ও সম্পর্ক",
        "education": "শিক্ষা",
        "career": "কর্ম ও পেশা",
        "lucky_color": "শুভ রঙ",
        "remedy": "প্রতিকার",
    },
    "hi": {
        "planetary_influence": "ग्रह-नक्षत्र प्रभाव",
        "health": "स्वास्थ्य",
        "love": "प्रेम और संबंध",
        "education": "शिक्षा",
        "career": "करियर और व्यवसाय",
        "lucky_color": "शुभ रंग",
        "remedy": "उपाय",
    },
    "en": {
        "planetary_influence": "Planetary Influence",
        "health": "Health",
        "love": "Love & Relationships",
        "education": "Education",
        "career": "Career & Work",
        "lucky_color": "Lucky Color",
        "remedy": "Remedy",
    },
}


def _load_cached_json(files_map: dict, cache: dict, lang: str) -> dict:
    """Load and cache a language-matched rashiphal JSON file."""
    norm_lang = lang if lang in files_map else "as"
    if norm_lang not in cache:
        file_path = os.path.join(BASE_DIR, files_map[norm_lang])
        with open(file_path, "r", encoding="utf-8") as f:
            cache[norm_lang] = json.load(f)
    return cache[norm_lang]


def _load_daily_json(lang: str) -> dict:
    """Load and cache the daily rashiphal JSON file for the requested language."""
    return _load_cached_json(DAILY_RASHIPHAL_FILES, _DAILY_JSON_CACHE, lang)


def _load_monthly_json(lang: str) -> dict:
    """Load and cache the monthly rashiphal JSON file for the requested language."""
    return _load_cached_json(MONTHLY_RASHIPHAL_FILES, _MONTHLY_JSON_CACHE, lang)


def resolve_rashi_index(identifier) -> int:
    """Resolve an Assamese rashi name, slug, English name, localized name, or 1-12 id to 0..11 index."""
    if identifier is None:
        return -1
    raw = str(identifier).strip()
    if not raw:
        return -1

    if raw.isdigit():
        num = int(raw)
        if 1 <= num <= 12:
            return num - 1

    if raw in RASHI_NAMES:
        return RASHI_NAMES.index(raw)

    lower = raw.lower()
    if lower in RASHI_SLUGS:
        return RASHI_SLUGS.index(lower)

    # Search localized names from loaded JSONs if needed
    for lc in ("as", "bn", "hi", "en"):
        data = _load_daily_json(lc)
        sunday = data.get("Sunday", {})
        for idx, item in enumerate(sunday.get("rashis", [])):
            for field in ("name_en", f"name_{lc}", "slug"):
                val = str(item.get(field, "")).strip()
                if val and (val == raw or val.lower() == lower):
                    return idx
    return -1


def _extract_weekday_label(day_block: dict, lang: str, fallback_en: str) -> str:
    if lang == "as":
        return day_block.get("day_as") or fallback_en
    if lang == "bn":
        return day_block.get("day_bn") or fallback_en
    if lang == "hi":
        return day_block.get("day_hi") or fallback_en
    return day_block.get("day_en") or fallback_en


def _extract_rashi_title(item: dict, lang: str) -> str:
    if lang == "as":
        return item.get("name_as") or item.get("name_en", "")
    if lang == "bn":
        return item.get("name_bn") or item.get("name_en", "")
    if lang == "hi":
        return item.get("name_hi") or item.get("name_en", "")
    return item.get("name_en", "")


def _normalize_rashi_items(raw_rashis: list, norm_lang: str) -> list:
    """Normalize rashi dictionaries from daily or monthly JSON into uniform items."""
    items = []
    for idx, raw_item in enumerate(raw_rashis):
        canonical = RASHI_NAMES[idx] if idx < len(RASHI_NAMES) else ""
        item = {
            "id": raw_item.get("id", idx + 1),
            "canonical_rashi": canonical,
            "slug": raw_item.get("slug", ""),
            "emoji": RASHI_EMOJIS.get(canonical, ""),
            "name": _extract_rashi_title(raw_item, norm_lang),
            "name_en": raw_item.get("name_en", ""),
            "health": raw_item.get("health", ""),
            "love": raw_item.get("love", ""),
            "education": raw_item.get("education", ""),
            "career": raw_item.get("career", ""),
            "lucky_color": raw_item.get("lucky_color", ""),
            "remedy": raw_item.get("remedy", ""),
        }
        if "planetary_influence" in raw_item:
            item["planetary_influence"] = raw_item.get("planetary_influence", "")
        items.append(item)
    return items


def get_all_daily_rashiphal(lang: str = "as", target_date: datetime = None) -> dict:
    """Return today's weekday metadata and all 12 rashis from the language-matched daily JSON."""
    norm_lang = lang if lang in DAILY_RASHIPHAL_FILES else "as"
    dt = target_date or datetime.now()
    weekday_en = dt.strftime("%A")
    data = _load_daily_json(norm_lang)
    day_block = data.get(weekday_en) or data.get("Sunday", {})
    weekday_local = _extract_weekday_label(day_block, norm_lang, weekday_en)
    labels = DAILY_SECTION_LABELS.get(norm_lang, DAILY_SECTION_LABELS["as"])
    items = _normalize_rashi_items(day_block.get("rashis", []), norm_lang)

    return {
        "lang": norm_lang,
        "date_str": dt.strftime("%Y-%m-%d"),
        "weekday_en": weekday_en,
        "weekday_local": weekday_local,
        "labels": labels,
        "rashis": items,
    }


def get_daily_rashiphal_from_json(rashi_identifier, lang: str = "as", target_date: datetime = None) -> dict:
    """Return structured daily rashiphal for a specific zodiac sign from local JSON."""
    idx = resolve_rashi_index(rashi_identifier)
    if idx < 0:
        return None
    all_daily = get_all_daily_rashiphal(lang=lang, target_date=target_date)
    rashis = all_daily.get("rashis", [])
    if idx >= len(rashis):
        return None
    entry = dict(rashis[idx])
    entry["lang"] = all_daily["lang"]
    entry["date_str"] = all_daily["date_str"]
    entry["weekday_en"] = all_daily["weekday_en"]
    entry["weekday_local"] = all_daily["weekday_local"]
    entry["labels"] = all_daily["labels"]
    entry["source"] = "json"
    return entry


def get_all_monthly_rashiphal(lang: str = "as", month_num: int = None) -> dict:
    """Return month metadata, localized month list, and all 12 rashis from monthly JSON."""
    norm_lang = lang if lang in MONTHLY_RASHIPHAL_FILES else "as"
    m = int(month_num) if month_num and 1 <= int(month_num) <= 12 else datetime.now().month
    data = _load_monthly_json(norm_lang)
    month_block = data.get(str(m)) or data.get("1", {})
    m_meta = MONTH_NAMES_I18N.get(m, MONTH_NAMES_I18N[1])
    month_local = m_meta.get(norm_lang, m_meta["en"])
    labels = DAILY_SECTION_LABELS.get(norm_lang, DAILY_SECTION_LABELS["as"])
    items = _normalize_rashi_items(month_block.get("rashis", []), norm_lang)
    months_list = [
        {"num": idx, "label": MONTH_NAMES_I18N[idx].get(norm_lang, MONTH_NAMES_I18N[idx]["en"])}
        for idx in range(1, 13)
    ]

    return {
        "lang": norm_lang,
        "month_num": m,
        "month_en": m_meta["en"],
        "month_local": month_local,
        "months": months_list,
        "labels": labels,
        "rashis": items,
    }


def get_monthly_rashiphal_from_json(rashi_identifier, lang: str = "as", month_num: int = None) -> dict:
    """Return structured monthly rashiphal for a specific zodiac sign and month from local JSON."""
    idx = resolve_rashi_index(rashi_identifier)
    if idx < 0:
        return None
    all_monthly = get_all_monthly_rashiphal(lang=lang, month_num=month_num)
    rashis = all_monthly.get("rashis", [])
    if idx >= len(rashis):
        return None
    entry = dict(rashis[idx])
    entry["lang"] = all_monthly["lang"]
    entry["month_num"] = all_monthly["month_num"]
    entry["month_en"] = all_monthly["month_en"]
    entry["month_local"] = all_monthly["month_local"]
    entry["labels"] = all_monthly["labels"]
    entry["source"] = "json"
    return entry


def generate_rashifal(rashi_name: str, period: str, lang: str = "as") -> str:
    """
    Generate horoscope for a given rashi and period using Ollama API
    in the requested language ('as', 'bn', 'hi', or 'en').
    """
    norm_lang = lang if lang in PERIOD_LABELS_I18N else "as"
    idx = resolve_rashi_index(rashi_name)
    canonical_rashi = RASHI_NAMES[idx] if idx >= 0 else rashi_name
    emoji = RASHI_EMOJIS.get(canonical_rashi, "")
    period_label = PERIOD_LABELS_I18N[norm_lang].get(period, PERIOD_LABELS_I18N[norm_lang]["daily"])

    daily_entry = get_daily_rashiphal_from_json(canonical_rashi, lang=norm_lang)
    display_name = daily_entry["name"] if daily_entry else canonical_rashi
    current_date = datetime.now().strftime("%B %Y (%d-%m-%Y)")

    lang_instructions = {
        "as": ("Assamese (অসমীয়া)", "শুদ্ধ অসমীয়া ভাষাত"),
        "bn": ("Bengali (বাংলা)", "শুদ্ধ বাংলা ভাষায়"),
        "hi": ("Hindi (हिन्दी)", "शुद्ध हिन्दी भाषा में"),
        "en": ("English", "in clear, natural English"),
    }
    lang_name, write_style = lang_instructions[norm_lang]

    system_prompt = f"""You are an experienced Vedic astrologer. Prepare the horoscope strictly in {lang_name} ({write_style}).

Important guidelines:
- Focus on current planetary transits (gochar) and Moon sign astrology.
- Do not include generic disclaimers or unnecessary filler introductions; start directly with the horoscope analysis.
- Cover these 5 sections with descriptive, well-structured paragraphs (300-400 words total):
  1. Health
  2. Wealth & Finance
  3. Family, Love & Relationships
  4. Career & Education
  5. Lucky Tips & Remedies"""

    user_prompt = f"""{emoji} {display_name} — {period_label}
Current Date: {current_date}.
Provide a complete {period_label} analysis for {display_name} covering Health, Finance, Love/Family, Career/Education, and Lucky Tips/Remedies strictly in {lang_name}."""

    try:
        headers = {
            "Authorization": f"Bearer {OLLAMA_API_KEY}",
            "Content-Type": "application/json"
        }
        payload = {
            "model": OLLAMA_MODEL,
            "messages": [
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt}
            ],
            "temperature": 0.8,
            "max_tokens": 2000
        }

        response = requests.post(OLLAMA_URL, headers=headers, json=payload, timeout=90)
        response.raise_for_status()
        result = response.json()

        if "choices" in result and len(result["choices"]) > 0:
            return result["choices"][0]["message"]["content"]
        return _fallback_rashifal(canonical_rashi, period, norm_lang)

    except Exception as e:
        print(f"Ollama API error in rashifal: {e}")
        return _fallback_rashifal(canonical_rashi, period, norm_lang)


def _fallback_rashifal(rashi_name: str, period: str, lang: str = "as") -> str:
    """Fallback using local daily JSON (when available) or localized notice if AI API is unreachable."""
    norm_lang = lang if lang in PERIOD_LABELS_I18N else "as"
    daily = get_daily_rashiphal_from_json(rashi_name, lang=norm_lang)
    period_label = PERIOD_LABELS_I18N[norm_lang].get(period, PERIOD_LABELS_I18N[norm_lang]["daily"])
    if daily:
        lbl = daily["labels"]
        note_map = {
            "as": "[বিঃদ্ৰঃ এই মুহূৰ্তত AI সেৱা উপলব্ধ নোহোৱাৰ বাবে স্থানীয় দৈনিক তথ্যৰ ভিত্তিত এই ৰাশিফল দেখুওৱা হৈছে।]",
            "bn": "[বিঃদ্রঃ এই মুহূর্তে AI পরিষেবা উপলব্ধ না থাকায় স্থানীয় দৈনিক তথ্যের ভিত্তিতে এই রাশিফল দেখানো হয়েছে।]",
            "hi": "[नोट: इस समय AI सेवा उपलब्ध न होने के कारण स्थानीय दैनिक डेटा के आधार पर यह राशिफल दिखाया गया है।]",
            "en": "[Note: AI service is temporarily unreachable; showing guidance from the curated daily horoscope dataset.]",
        }
        return (
            f"{daily['emoji']} **{daily['name']} — {period_label}**\n\n"
            f"**{lbl['health']}:** {daily['health']}\n\n"
            f"**{lbl['love']}:** {daily['love']}\n\n"
            f"**{lbl['education']}:** {daily['education']}\n\n"
            f"**{lbl['career']}:** {daily['career']}\n\n"
            f"**{lbl['lucky_color']}:** {daily['lucky_color']}\n\n"
            f"**{lbl['remedy']}:** {daily['remedy']}\n\n"
            f"{note_map[norm_lang]}"
        )

    emoji = RASHI_EMOJIS.get(rashi_name, "")
    return f"{emoji} **{rashi_name} — {period_label}**\n\nAI Rashifal service is temporarily unavailable."
