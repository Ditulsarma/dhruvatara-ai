"""
ধ্ৰুৱতৰা AI - Centralized Technical & On-Page SEO Module
Manages dynamic meta tags, Open Graph, Twitter Cards, canonical URLs,
multi-language hreflang alternates, JSON-LD structured data, robots.txt, and sitemap.xml.
"""

import sqlite3
from datetime import datetime
from urllib.parse import quote
from translations import SUPPORTED_LANGUAGES

SITE_URL = "https://dhrubataraai.com"
DEFAULT_OG_IMAGE = f"{SITE_URL}/static/icons/icon-512.png"

# Language-specific HTML locale tags for Open Graph
OG_LOCALES = {
    "as": "as_IN",
    "bn": "bn_IN",
    "hi": "hi_IN",
    "en": "en_US",
}

SITE_NAMES = {
    "as": "ধ্ৰুৱতৰা AI",
    "bn": "ধ্রুবতারা AI",
    "hi": "ध्रुवतारा AI",
    "en": "Dhrubatara AI",
}

# Routes allowed in public sitemap (HTTP 200 GET pages without auth wall)
# Only routes with substantially localized content across all 4 languages set multilang=True
PUBLIC_SITEMAP_ROUTES = [
    {"path": "/", "changefreq": "daily", "priority": "1.0", "multilang": True},
    {"path": "/rashifal", "changefreq": "daily", "priority": "0.95", "multilang": True},
    {"path": "/kundli", "changefreq": "weekly", "priority": "0.95", "multilang": True},
    {"path": "/jotok-milan", "changefreq": "weekly", "priority": "0.9", "multilang": False},
    {"path": "/numerology", "changefreq": "weekly", "priority": "0.9", "multilang": False},
    {"path": "/lal-kitab", "changefreq": "weekly", "priority": "0.9", "multilang": True},
    {"path": "/kp-astrology", "changefreq": "weekly", "priority": "0.9", "multilang": False},
    {"path": "/kp-horary", "changefreq": "weekly", "priority": "0.85", "multilang": False},
    {"path": "/kp-btr", "changefreq": "weekly", "priority": "0.85", "multilang": False},
    {"path": "/kp-event-timing", "changefreq": "weekly", "priority": "0.85", "multilang": False},
    {"path": "/marriage-timing", "changefreq": "weekly", "priority": "0.85", "multilang": False},
    {"path": "/graha-maitri", "changefreq": "weekly", "priority": "0.8", "multilang": True},
    {"path": "/ratna", "changefreq": "weekly", "priority": "0.8", "multilang": True},
    {"path": "/chat", "changefreq": "weekly", "priority": "0.8", "multilang": False},
    {"path": "/kp-chat", "changefreq": "weekly", "priority": "0.8", "multilang": False},
    {"path": "/numerology/chat", "changefreq": "weekly", "priority": "0.8", "multilang": False},
    {"path": "/blog", "changefreq": "daily", "priority": "0.9", "multilang": False},
    {"path": "/subscription", "changefreq": "monthly", "priority": "0.75", "multilang": False},
    {"path": "/privacy-policy", "changefreq": "monthly", "priority": "0.5", "multilang": False},
    {"path": "/terms-of-service", "changefreq": "monthly", "priority": "0.5", "multilang": False},
]

MULTILINGUAL_SITEMAP_PATHS = {r["path"] for r in PUBLIC_SITEMAP_ROUTES if r.get("multilang")}

# Paths that must not be indexed by search engines (private/admin/auth/dashboard only)
NOINDEX_PATHS = {
    "/login", "/register", "/verify", "/logout", "/dashboard",
    "/admin", "/admin/login", "/traceback", "/pratyantar-editor",
    "/feature-locked", "/auth/google/callback", "/login/google",
    "/kundli-view",
}

# Per-route multilingual SEO definitions
PAGE_SEO = {
    "/": {
        "title": {
            "as": "ধ্ৰুৱতৰা AI — প্ৰথম অসমীয়া বৈদিক জ্যোতিষ, কুণ্ডলী, KP আৰু অংক জ্যোতিষ ছফ্টৱেৰ",
            "bn": "ধ্রুবতারা AI — বৈদিক জ্যোতিষ, জন্মকুণ্ডলী, KP ও সংখ্যাতত্ত্ব সফটওয়্যার",
            "hi": "ध्रुवतारा AI — वैदिक ज्योतिष, जन्मकुंडली, KP और अंक ज्योतिष सॉफ्टवेयर",
            "en": "Dhrubatara AI — Assamese, Hindi, Bengali & English Vedic & KP Astrology Software",
        },
        "description": {
            "as": "ধ্ৰুৱতৰা AI — দিতুল শৰ্মাৰ দ্বাৰা নিৰ্মিত বৈদিক জ্যোতিষ, জন্মকুণ্ডলী PDF, যোটক মিলন, KP জ্যোতিষ, পঞ্চাঙ্গ, লো-চু গ্ৰীড অংক জ্যোতিষ আৰু ৰাশিফল প্লেটফৰ্ম।",
            "bn": "ধ্রুবতারা AI — বৈদিক জ্যোতিষ, জন্মকুণ্ডলী PDF, যোটক মিলন, KP জ্যোতিষ, পঞ্চাঙ্গ, লো শু গ্রিড সংখ্যাতত্ত্ব এবং রাশিফল প্ল্যাটফর্ম।",
            "hi": "ध्रुवतारा AI — वैदिक ज्योतिष, जन्मकुंडली PDF, कुंडली मिलान, KP ज्योतिष, पंचांग, लो शू ग्रिड अंक ज्योतिष और राशिफल प्लेटफॉर्म।",
            "en": "Dhrubatara AI by Ditul Sarma — Multi-language Vedic Astrology, PDF Janmakundali, KP Astrology, Lo Shu Grid Numerology, Marriage Matching, and daily Panchanga platform.",
        },
        "keywords": "ধ্ৰুৱতৰা AI, Dhrubatara AI, Assamese Astrology Software, Vedic Astrology PDF, Janmakundali, KP Astrology, Lo Shu Grid Numerology, Jotok Milan, Marriage Matching, Panchanga, dhrubataraai.com",
        "breadcrumb_name": {"as": "মূল পৃষ্ঠা", "bn": "হোম", "hi": "होम", "en": "Home"},
        "faqs": [
            {
                "q": "Which languages does Dhrubatara AI support?",
                "a": "Dhrubatara AI supports Assamese, Bengali, Hindi, and English across Vedic Kundli, Panchanga, KP Astrology, Lo Shu Grid Numerology, Marriage Matching, and PDF reports.",
            },
            {
                "q": "What astrology features are included in Dhrubatara AI?",
                "a": "The platform provides Vedic Birth Chart (D1–D60 Vargas), Panchanga with global sunrise/sunset and exact Tithi/Nakshatra/Yoga/Karana timings, Vimshottari Dasha, Ashtakavarga, Kartari Yoga, KP Horary & BTR, Marriage Matching, Lal Kitab, and Lo Shu Grid Numerology PDFs.",
            },
        ],
    },
    "/jotok-milan": {
        "title": {
            "as": "যোটক মিলন (Ashtakoot Marriage Matching) — ধ্ৰুৱতৰা AI",
            "bn": "যোটক মিলন (বিবাহ গুণ মিলন) — ধ্রুবতারা AI",
            "hi": "कुंडली मिलान (अष्टकूट गुण मिलान) — ध्रुवतारा AI",
            "en": "Jotok Milan & Ashtakoot Marriage Matching Calculator — Dhrubatara AI",
        },
        "description": {
            "as": "অষ্টকূট গুণ মিলন (৩৬ গুণ), মাংগলিক দোষ বিচাৰ, নাড়ী-ভকূট দোষ আৰু বিবাহ যোটক মিলন PDF ৰিপৰ্ট প্ৰস্তুত কৰক।",
            "bn": "অষ্টকূট গুণ মিলন (৩৬ গুণ), মাঙ্গলিক দোষ বিচার ও সম্পূর্ণ বিবাহ যোটক মিলন PDF রিপোর্ট তৈরি করুন।",
            "hi": "अष्टकूट गुण मिलान (36 गुण), मांगलिक दोष विश्लेषण और विवाह मिलान PDF रिपोर्ट प्राप्त करें।",
            "en": "Calculate 36-point Ashtakoot Guna Milan, Mangalik Dosha compatibility, and download detailed marriage matching PDF reports in 4 languages.",
        },
        "keywords": "যোটক মিলন, Jotok Milan, Marriage Matching, Ashtakoot Guna Milan, Mangalik Dosha, Kundli Milan, dhrubataraai.com",
        "breadcrumb_name": {"as": "যোটক মিলন", "bn": "যোটক মিলন", "hi": "कुंडली मिलान", "en": "Marriage Matching"},
        "faqs": [
            {
                "q": "How is Ashtakoot Guna Milan scored in Jotok Milan?",
                "a": "Ashtakoot Milan evaluates 8 compatibility factors (Varna, Vashya, Tara, Yoni, Graha Maitri, Gana, Bhakoot, and Nadi) out of 36 maximum points alongside Mangalik Dosha checks.",
            },
        ],
    },
    "/kp-astrology": {
        "title": {
            "as": "KP জ্যোতিষ (Krishnamurti Paddhati) — ধ্ৰুৱতৰা AI",
            "bn": "KP জ্যোতিষ (কৃষ্ণমূর্তি পদ্ধতি) — ধ্রুবতারা AI",
            "hi": "KP ज्योतिष (कृष्णमूर्ति पद्धति) — ध्रुवतारा AI",
            "en": "KP Astrology Calculator & 4-Level Dasha PDF — Dhrubatara AI",
        },
        "description": {
            "as": "কৃষ্ণমূৰ্তি পদ্ধতি (KP Astrology) অনুসৰি ৪-স্তৰীয় সূচক, কাস্পাল উপ-অধিপতি (CSL), গ্ৰহ অৱস্থান, শাসক গ্ৰহ আৰু PDF জন্মকুণ্ডলী পাওক।",
            "bn": "কৃষ্ণমূর্তি পদ্ধতি (KP Astrology) অনুযায়ী কাস্পাল সাব-লর্ড (CSL), ৪-স্তরের সূচক, রুলিং প্ল্যানেটস এবং PDF রিপোর্ট পান।",
            "hi": "कृष्णमूर्ति पद्धति (KP Astrology) के अनुसार कस्पल सब-लॉर्ड (CSL), 4-स्तरीय दशा और PDF रिपोर्ट प्राप्त करें।",
            "en": "Accurate Krishnamurti Paddhati (KP Astrology) calculator with Cuspal Sub-Lords, 4-level Significators, Ruling Planets, and downloadable PDF reports.",
        },
        "keywords": "KP Astrology, Krishnamurti Paddhati, Cuspal Sub Lord, 4-Step KP, KP Dasha PDF, dhrubataraai.com",
        "breadcrumb_name": {"as": "KP জ্যোতিষ", "bn": "KP জ্যোতিষ", "hi": "KP ज्योतिष", "en": "KP Astrology"},
    },
    "/kp-horary": {
        "title": {
            "as": "KP হৰাৰী (প্ৰশ্ন কুণ্ডলী) — ধ্ৰুৱতৰা AI",
            "bn": "KP হোরারি (প্রশ্ন কুণ্ডলী) — ধ্রুবতারা AI",
            "hi": "KP होरारी (प्रश्न कुंडली) — ध्रुवतारा AI",
            "en": "KP Horary (Prashna Kundali 1–249) Calculator — Dhrubatara AI",
        },
        "description": {
            "as": "১-ৰ পৰা ২৪৯ নম্বৰৰ জৰিয়তে KP হৰাৰী প্ৰশ্ন কুণ্ডলী গণনা, শাসক গ্ৰহ আৰু প্ৰশ্নৰ ফলাফল বিচাৰ কৰক।",
            "bn": "১ থেকে ২৪৯ নম্বরের মাধ্যমে KP হোরারি প্রশ্ন কুণ্ডলী গণনা ও ফলাফল বিশ্লেষণ করুন।",
            "hi": "1 से 249 अंकों के द्वारा KP होरारी प्रश्न कुंडली गणना और सटीक फल विश्लेषण प्राप्त करें।",
            "en": "Instant KP Horary (Prashna Kundali) calculator using 1–249 seed numbers, horary cuspal sub-lords, and ruling planets.",
        },
        "keywords": "KP Horary, Prashna Kundali, 1 to 249 Horary Number, KP Astrology Horary, dhrubataraai.com",
        "breadcrumb_name": {"as": "KP হৰাৰী", "bn": "KP হোরারি", "hi": "KP होरारी", "en": "KP Horary"},
    },
    "/kp-btr": {
        "title": {
            "as": "KP জন্ম সময় সংশোধন (Birth Time Rectification) — ধ্ৰুৱতৰা AI",
            "bn": "KP জন্ম সময় সংশোধন (Birth Time Rectification) — ধ্রুবতারা AI",
            "hi": "KP जन्म समय सुधार (Birth Time Rectification) — ध्रुवतारा AI",
            "en": "KP Birth Time Rectification (BTR) Tool — Dhrubatara AI",
        },
        "description": {
            "as": "শাসক গ্ৰহ (Ruling Planets) ব্যৱহাৰ কৰি ১০ চেকেণ্ডৰ সূক্ষ্মতাৰে সঠিক জন্ম সময় নিৰ্ণয় (Birth Time Rectification) কৰক।",
            "bn": "রুলিং প্ল্যানেটস ব্যবহার করে সূক্ষ্মভাবে সঠিক জন্ম সময় নির্ণয় (BTR) করুন।",
            "hi": "रूलिंग प्लैनेट्स की सहायता से सटीक जन्म समय सुधार (BTR) की गणना करें।",
            "en": "Refine approximate birth times using KP Ruling Planets and high-precision Swiss Ephemeris scanning.",
        },
        "keywords": "Birth Time Rectification, KP BTR, Ruling Planets BTR, Accurate Birth Time, dhrubataraai.com",
        "breadcrumb_name": {"as": "KP BTR", "bn": "KP BTR", "hi": "KP BTR", "en": "KP BTR"},
    },
    "/kp-event-timing": {
        "title": {
            "as": "KP ঘটনা সময় নিৰ্ণয় (Event Timing Engine) — ধ্ৰুৱতৰা AI",
            "bn": "KP ঘটনা সময় নির্ণয় (Event Timing Engine) — ধ্রুবতারা AI",
            "hi": "KP घटना समय निर्धारण (Event Timing Engine) — ध्रुवतारा AI",
            "en": "KP Event Timing Engine (DBAS & Transit) — Dhrubatara AI",
        },
        "description": {
            "as": "দশা-ভুক্তি-অন্তৰ্দশা-সূক্ষ্ম আৰু গোচৰ (Transit) সমন্বয়ৰে জীৱনৰ গুৰুত্বপূৰ্ণ ঘটনাৰ সময় নিৰ্ণয় কৰক।",
            "bn": "দশা-ভুক্তি-অন্তরা-সূক্ষ্ম এবং গোচর (Transit) সমন্বয়ে জীবনের গুরুত্বপূর্ণ ঘটনার সময় নির্ণয় করুন।",
            "hi": "दशा-भुक्ति-अंतरा-सूक्ष्म और गोचर के समन्वय से महत्वपूर्ण घटनाओं का सटीक समय जानें।",
            "en": "Predict event timing windows using KP DBAS (Dasha-Bhukti-Antara-Sookshma) synchronized with live planetary transits.",
        },
        "keywords": "KP Event Timing, DBAS Timing, KP Transit Timing, Astrology Prediction Dates, dhrubataraai.com",
        "breadcrumb_name": {"as": "ঘটনা সময়", "bn": "ঘটনা সময়", "hi": "घटना समय", "en": "KP Event Timing"},
    },
    "/marriage-timing": {
        "title": {
            "as": "বিবাহৰ সময় নিৰ্ণয় (Marriage Timing Calculator) — ধ্ৰুৱতৰা AI",
            "bn": "বিবাহের সময় নির্ণয় (Marriage Timing) — ধ্রুবতারা AI",
            "hi": "विवाह समय निर्धारण (Marriage Timing) — ध्रुवतारा AI",
            "en": "KP Marriage Timing Calculator — Dhrubatara AI",
        },
        "description": {
            "as": "৭ম ঘৰৰ কাস্পাল উপ-অধিপতি (CSL) আৰু KP দশাৰ ভিত্তিত বিবাহৰ সৰ্বোত্তম সময়চোৱা নিৰ্ণয় কৰক।",
            "bn": "৭ম ঘরের কাস্পাল সাব-লর্ড (CSL) ও KP দশার ভিত্তিতে বিবাহের সম্ভাব্য সময় নির্ণয় করুন।",
            "hi": "7वें भाव के कस्पल सब-लॉर्ड (CSL) और KP दशा के आधार पर विवाह के शुभ योग और समय जानें।",
            "en": "Calculate probable marriage timing windows using KP 7th Cuspal Sub-Lord rules and Dasha analysis.",
        },
        "keywords": "Marriage Timing, When Will I Get Married Astrology, KP 7th Cusp Sub Lord, Vivah Yog, dhrubataraai.com",
        "breadcrumb_name": {"as": "বিবাহৰ সময়", "bn": "বিবাহের সময়", "hi": "विवाह समय", "en": "Marriage Timing"},
    },
    "/kundli": {
        "title": {
            "as": "বৈদিক জন্মকুণ্ডলী প্ৰস্তুত কৰক (Kundli Calculator) — ধ্ৰুৱতৰা AI",
            "bn": "বৈদিক জন্মকুণ্ডলী তৈরি করুন — ধ্রুবতারা AI",
            "hi": "वैदिक जन्मकुंडली बनाएं — ध्रुवतारा AI",
            "en": "Vedic Kundli & Janmapatrika PDF Generator — Dhrubatara AI",
        },
        "description": {
            "as": "বৈদিক জন্মকুণ্ডলী, ষোড়শবৰ্গ চাৰ্ট, পঞ্চাঙ্গ, দোষ-যোগ, ত্ৰিপাপ ৰিষ্ট, শনি সাৰেসাতী আৰু ৰঙীন PDF কুণ্ডলী বনাওক।",
            "bn": "বৈদিক জন্মকুণ্ডলী, ষোড়শবর্গ চার্ট, পঞ্চাঙ্গ, দোষ-যোগ এবং সম্পূর্ণ PDF কুণ্ডলী তৈরি করুন।",
            "hi": "वैदिक जन्मकुंडली, षोडशवर्ग चार्ट, पंचांग, दोष-योग और संपूर्ण PDF कुंडली बनाएं।",
            "en": "Generate complete Vedic Janmakundali charts (D1–D60), Panchanga, Dosha/Yoga analysis, Vimshottari Dasha, and dark-bold PDF reports.",
        },
        "keywords": "Vedic Kundli, Janmapatrika PDF, Assamese Kundli, Lagna Chart, Navamsa, Dasha, Panchanga, dhrubataraai.com",
        "breadcrumb_name": {"as": "জন্মকুণ্ডলী", "bn": "জন্মকুণ্ডলী", "hi": "जन्मकुंडली", "en": "Kundli"},
    },
    "/numerology": {
        "title": {
            "as": "লো-চু গ্ৰীড অংক জ্যোতিষ (Lo Shu Grid Numerology) — ধ্ৰুৱতৰা AI",
            "bn": "লো শু গ্রিড সংখ্যাতত্ত্ব (Numerology) — ধ্রুবতারা AI",
            "hi": "लो शू ग्रिड अंक ज्योतिष (Numerology) — ध्रुवतारा AI",
            "en": "Lo Shu Grid Numerology & Name Number Calculator — Dhrubatara AI",
        },
        "description": {
            "as": "জন্ম তাৰিখ আৰু নামৰ পৰা লো-চু গ্ৰীড, মূলাংক, ভাগ্যাংক, কুৱা নম্বৰ, ৮ যোগ, বৰ্ষফল আৰু অংক জ্যোতিষ PDF পাওক।",
            "bn": "জন্ম তারিখ ও নাম থেকে লো শু গ্রিড, মূলাঙ্ক, ভাগ্যাঙ্ক, কুয়া নম্বর ও সংখ্যাতত্ত্ব PDF রিপোর্ট পান।",
            "hi": "जन्म तिथि और नाम से लो शू ग्रिड, मूलांक, भाग्यांक, कुआ नंबर और अंक ज्योतिष PDF प्राप्त करें।",
            "en": "Calculate Lo Shu Grid planes, Moolank (Psychic Number), Bhagyank (Destiny Number), Kua Number, Chaldean Name Score, and download Numerology PDFs.",
        },
        "keywords": "Lo Shu Grid Numerology, Moolank, Bhagyank, Kua Number, Chaldean Numerology, অংক জ্যোতিষ, dhrubataraai.com",
        "breadcrumb_name": {"as": "অংক জ্যোতিষ", "bn": "সংখ্যাতত্ত্ব", "hi": "अंक ज्योतिष", "en": "Numerology"},
    },
    "/rashifal": {
        "title": {
            "as": "দৈনিক, মাহেকীয়া আৰু বছেৰেকীয়া ৰাশিফল — ধ্ৰুৱতৰা AI",
            "bn": "দৈনিক, মাসিক ও বার্ষিক রাশিফল — ধ্রুবতারা AI",
            "hi": "दैनिक, मासिक और वार्षिक राशिफल — ध्रुवतारा AI",
            "en": "Daily, Monthly & Yearly Rashifal Horoscope — Dhrubatara AI",
        },
        "description": {
            "as": "মেষৰ পৰা মীনলৈ ১২টা ৰাশিৰ দৈনিক, মাহেকীয়া আৰু বাৰ্ষিক ৰাশিফল অসমীয়া, বাংলা, হিন্দী আৰু ইংৰাজীত পঢ়ক।",
            "bn": "মেষ থেকে মীন ১২টি রাশির দৈনিক, মাসিক এবং বার্ষিক রাশিফল পড়ুন।",
            "hi": "मेष से मीन तक 12 राशियों का दैनिक, मासिक और वार्षिक राशिफल पढ़ें।",
            "en": "Read Daily, Monthly, and Yearly Rashifal horoscope predictions for all 12 zodiac signs in Assamese, Bengali, Hindi, and English.",
        },
        "keywords": "Rashifal, Daily Horoscope, Rashi Phal, Assamese Horoscope, 12 Zodiac Signs, dhrubataraai.com",
        "breadcrumb_name": {"as": "ৰাশিফল", "bn": "রাশিফল", "hi": "राशिफल", "en": "Rashifal"},
    },
    "/lal-kitab": {
        "title": {
            "as": "লাল কিতাব জ্যোতিষ, বৰ্ষফল আৰু প্ৰতিকাৰ — ধ্ৰুৱতৰা AI",
            "bn": "লাল কিতাব জ্যোতিষ ও প্রতিকার — ধ্রুবতারা AI",
            "hi": "लाल किताब ज्योतिष, वर्षफल और उपाय — ध्रुवतारा AI",
            "en": "Lal Kitab Kundli, Varshphal & Remedies — Dhrubatara AI",
        },
        "description": {
            "as": "লাল কিতাব টেৱা, বৰ্ষফল, ঋণ বিচাৰ, গ্ৰহ অৱস্থা আৰু সহজ ঘৰুৱা প্ৰতিকাৰ (Upay) গণনা কৰক।",
            "bn": "লাল কিতাব টেওয়া, বর্ষফল, ঋণ বিচার এবং সহজ ঘরোয়া প্রতিকার গণনা করুন।",
            "hi": "लाल किताब टेवा, वर्षफल, ऋण विश्लेषण और सरल घरेलू उपाय जानें।",
            "en": "Generate Lal Kitab Teewa charts, annual Varshphal, Karmic Rins, Planetary Avastha, and practical remedies.",
        },
        "keywords": "Lal Kitab, Lal Kitab Varshphal, Teewa, Lal Kitab Remedies, dhrubataraai.com",
        "breadcrumb_name": {"as": "লাল কিতাব", "bn": "লাল কিতাব", "hi": "लाल किताब", "en": "Lal Kitab"},
    },
    "/chat": {
        "title": {
            "as": "বৈদিক জ্যোতিষ AI চেট — ধ্ৰুৱতৰা AI",
            "bn": "বৈদিক জ্যোতিষ AI চ্যাট — ধ্রুবতারা AI",
            "hi": "वैदिक ज्योतिष AI चैट — ध्रुवतारा AI",
            "en": "Vedic Astrology AI Chat Assistant — Dhrubatara AI",
        },
        "description": {
            "as": "আপোনাৰ জন্মকুণ্ডলী, কেৰিয়াৰ, বিবাহ, স্বাস্থ্য আৰু দশা সম্পৰ্কীয় প্ৰশ্নৰ উত্তৰ বৈদিক জ্যোতিষ AI চেটত পাওক।",
            "bn": "আপনার জন্মকুণ্ডলী, ক্যারিয়ার, বিবাহ ও দশা সম্পর্কিত প্রশ্নের উত্তর বৈদিক জ্যোতিষ AI চ্যাটে পান।",
            "hi": "अपनी जन्मकुंडली, करियर, विवाह और दशा से जुड़े प्रश्नों के उत्तर वैदिक ज्योतिष AI चैट में प्राप्त करें।",
            "en": "Ask personalized astrology questions about career, marriage, health, and Dasha based on your Vedic birth chart.",
        },
        "keywords": "Astrology Chat, AI Astrologer, Vedic Kundli Chat, Assamese Astrology AI, dhrubataraai.com",
        "breadcrumb_name": {"as": "জ্যোতিষ চেট", "bn": "জ্যোতিষ চ্যাট", "hi": "ज्योतिष चैट", "en": "Vedic AI Chat"},
    },
    "/kp-chat": {
        "title": {
            "as": "KP জ্যোতিষ AI চেট (৬-স্তৰীয় প্ৰট'কল) — ধ্ৰুৱতৰা AI",
            "bn": "KP জ্যোতিষ AI চ্যাট — ধ্রুবতারা AI",
            "hi": "KP ज्योतिष AI चैट — ध्रुवतारा AI",
            "en": "KP Astrology AI Chat (6-Step Protocol) — Dhrubatara AI",
        },
        "description": {
            "as": "KP প্ৰট'কল অনুসৰি ৬-স্তৰীয় কুণ্ডলী বিশ্লেষণ, দশা-অন্তৰ্দশা আৰু গোচৰ ভিত্তিক উত্তৰ লাভ কৰক।",
            "bn": "KP প্রোটোকল অনুযায়ী ৬-স্তরীয় কুণ্ডলী বিশ্লেষণ ও দশা-গোচর ভিত্তিক উত্তর পান।",
            "hi": "KP प्रोटोकॉल के अनुसार 6-स्तरीय कुंडली विश्लेषण और दशा-गोचर आधारित उत्तर प्राप्त करें।",
            "en": "Interactive 6-step KP Astrology AI Chat analyzing Promise, Significators, Dasha Timing, and Jupiter Transits.",
        },
        "keywords": "KP AI Chat, 6 Step KP Protocol, KP Sub Lord Prediction, dhrubataraai.com",
        "breadcrumb_name": {"as": "KP চেট", "bn": "KP চ্যাট", "hi": "KP चैट", "en": "KP AI Chat"},
    },
    "/subscription": {
        "title": {
            "as": "চাবস্ক্ৰিপশ্যন প্লেনসমূহ — ধ্ৰুৱতৰা AI",
            "bn": "সাবস্ক্রিপশন প্ল্যান — ধ্রুবতারা AI",
            "hi": "सब्सक्रिप्शन प्लान — ध्रुवतारा AI",
            "en": "Subscription Plans & Pricing — Dhrubatara AI",
        },
        "description": {
            "as": "ধ্ৰুৱতৰা AI ৰ Free, 1-Day, Monthly আৰু Yearly চাবস্ক্ৰিপশ্যন প্লেনসমূহ চাওক আৰু সীমাহীন PDF কুণ্ডলী ডাউনলোড সুবিধা লওক।",
            "bn": "ধ্রুবতারা AI-এর Free, 1-Day, Monthly ও Yearly সাবস্ক্রিপশন প্ল্যান দেখুন।",
            "hi": "ध्रुवतारा AI के Free, 1-Day, Monthly और Yearly सब्सक्रिप्शन प्लान देखें।",
            "en": "Compare Free, 1-Day, Monthly, and Yearly subscription plans for unlimited Vedic, KP, Jotok Milan, and Numerology PDF downloads.",
        },
        "keywords": "Dhrubatara AI Plans, Astrology Software Pricing, Pro Kundli PDF Plan, dhrubataraai.com",
        "breadcrumb_name": {"as": "প্লেনসমূহ", "bn": "প্ল্যানসমূহ", "hi": "प्लान्स", "en": "Subscription Plans"},
    },
    "/graha-maitri": {
        "title": {
            "as": "গ্ৰহ মৈত্ৰী বিচাৰ (Planetary Friendship) — ধ্ৰুৱতৰা AI",
            "bn": "গ্রহ মৈত্রী বিচার — ধ্রুবতারা AI",
            "hi": "ग्रह मैत्री विचार — ध्रुवतारा AI",
            "en": "Graha Maitri (5-Fold Planetary Friendship) — Dhrubatara AI",
        },
        "description": {
            "as": "নৈসৰ্গিক, তৎকালীন আৰু পঞ্চধা গ্ৰহ মৈত্ৰী চক্ৰ গণনা আৰু বিশ্লেষণ।",
            "bn": "নৈসর্গিক, তাৎক্ষণিক এবং পঞ্চধা গ্রহ মৈত্রী বিশ্লেষণ।",
            "hi": "नैसर्गिक, तात्कालिक और पंचधा ग्रह मैत्री विश्लेषण।",
            "en": "Compute Naisargik (Natural), Tatkalik (Temporary), and Panchadha (5-Fold) Planetary Friendship.",
        },
        "keywords": "Graha Maitri, Panchadha Maitri, Planetary Friendship Vedic Astrology, dhrubataraai.com",
        "breadcrumb_name": {"as": "গ্ৰহ মৈত্ৰী", "bn": "গ্রহ মৈত্রী", "hi": "ग्रह मैत्री", "en": "Graha Maitri"},
    },
    "/ratna": {
        "title": {
            "as": "ৰত্ন পৰামৰ্শ (Gemstone Recommendations) — ধ্ৰুৱতৰা AI",
            "bn": "রত্ন পরামর্শ — ধ্রুবতারা AI",
            "hi": "रत्न सुझाव — ध्रुवतारा AI",
            "en": "Vedic Gemstone Recommendation (Life & Lucky Stone) — Dhrubatara AI",
        },
        "description": {
            "as": "জন্মলগ্ন অনুসৰি জীৱন ৰত্ন, পুণ্য ৰত্ন, ভাগ্য ৰত্ন আৰু ধাৰণ পদ্ধতি জানক।",
            "bn": "লগ্ন অনুযায়ী জীবন রত্ন, পুণ্য রত্ন ও ভাগ্য রত্ন সম্পর্কে জানুন।",
            "hi": "लग्न के अनुसार जीवन रत्न, पुण्य रत्न और भाग्य रत्न की जानकारी प्राप्त करें।",
            "en": "Find personalized Vedic gemstones (Life Stone, Benefic Stone, Lucky Stone), metals, fingers, and mantras based on Lagna.",
        },
        "keywords": "Vedic Gemstones, Ratna Recommendation, Life Stone, Lucky Stone, Jyotish Ratna, dhrubataraai.com",
        "breadcrumb_name": {"as": "ৰত্ন পৰামৰ্শ", "bn": "রত্ন পরামর্শ", "hi": "रत्न सुझाव", "en": "Gemstones"},
    },
    "/numerology/chat": {
        "title": {
            "as": "অংক জ্যোতিষ AI চেট — ধ্ৰুৱতৰা AI",
            "bn": "সংখ্যাতত্ত্ব AI চ্যাট — ধ্রুবতারা AI",
            "hi": "अंक ज्योतिष AI चैट — ध्रुवतारा AI",
            "en": "Numerology AI Chat — Dhrubatara AI",
        },
        "description": {
            "as": "মূলাংক, ভাগ্যাংক, লো-চু গ্ৰীড আৰু শুভ সংখ্যা সম্পৰ্কীয় প্ৰশ্নৰ উত্তৰ অংক জ্যোতিষ AI চেটত পাওক।",
            "bn": "মূলাঙ্ক, ভাগ্যাঙ্ক এবং লো শু গ্রিড সম্পর্কিত প্রশ্নের উত্তর সংখ্যাতত্ত্ব AI চ্যাটে পান।",
            "hi": "मूलांक, भाग्यांक और लो शू ग्रिड से जुड़े प्रश्नों के उत्तर अंक ज्योतिष AI चैट में पाएं।",
            "en": "Ask personalized Lo Shu Grid, Moolank, Bhagyank, and lucky date questions in Numerology AI Chat.",
        },
        "keywords": "Numerology AI Chat, Lo Shu Grid Chat, Moolank Questions, dhrubataraai.com",
        "breadcrumb_name": {"as": "অংক জ্যোতিষ চেট", "bn": "সংখ্যাতত্ত্ব চ্যাট", "hi": "अंक ज्योतिष चैट", "en": "Numerology Chat"},
    },
    "/privacy-policy": {
        "title": {
            "as": "Privacy Policy — ধ্ৰুৱতৰা AI (dhrubataraai.com)",
            "bn": "Privacy Policy — ধ্রুবতারা AI (dhrubataraai.com)",
            "hi": "Privacy Policy — ध्रुवतारा AI (dhrubataraai.com)",
            "en": "Privacy Policy — Dhrubatara AI (dhrubataraai.com)",
        },
        "description": {
            "as": "ধ্ৰুৱতৰা AI (dhrubataraai.com)-ৰ গোপনীয়তা নীতি — একাউণ্ট, Google OAuth, জন্মৰ তথ্য আৰু সুৰক্ষাৰ বিৱৰণ।",
            "bn": "ধ্রুবতারা AI (dhrubataraai.com)-এর গোপনীয়তা নীতি — অ্যাকাউন্ট, Google OAuth, জন্ম তথ্য এবং ডেটা সুরক্ষা।",
            "hi": "ध्रुवतारा AI (dhrubataraai.com) की गोपनीयता नीति — खाता, Google OAuth, जन्म विवरण और डेटा सुरक्षा।",
            "en": "Privacy Policy for Dhrubatara AI (dhrubataraai.com): how we collect, use, and protect your account, Google OAuth, and birth chart data.",
        },
        "keywords": "Dhrubatara AI Privacy Policy, dhrubataraai.com privacy, Vedic Astrology app privacy",
        "breadcrumb_name": {"as": "Privacy Policy", "bn": "Privacy Policy", "hi": "Privacy Policy", "en": "Privacy Policy"},
    },
    "/terms-of-service": {
        "title": {
            "as": "Terms of Service — ধ্ৰুৱতৰা AI (dhrubataraai.com)",
            "bn": "Terms of Service — ধ্রুবতারা AI (dhrubataraai.com)",
            "hi": "Terms of Service — ध्रुवतारा AI (dhrubataraai.com)",
            "en": "Terms of Service — Dhrubatara AI (dhrubataraai.com)",
        },
        "description": {
            "as": "ধ্ৰুৱতৰা AI (dhrubataraai.com) ব্যৱহাৰৰ নিয়ম, চাবস্ক্ৰিপচন, আৰু জ্যোতিষ সেৱাৰ চৰ্তাৱলী।",
            "bn": "ধ্রুবতারা AI (dhrubataraai.com) ব্যবহারের শর্তাবলী, সাবস্ক্রিপশন ও জ্যোতিষ সেবার নিয়মাবলী।",
            "hi": "ध्रुवतारा AI (dhrubataraai.com) की सेवा शर्तें, सब्सक्रिप्शन और ज्योतिष सेवाओं के नियम।",
            "en": "Terms of Service for Dhrubatara AI (dhrubataraai.com): user responsibilities, subscriptions, astrology disclaimer, and intellectual property.",
        },
        "keywords": "Dhrubatara AI Terms of Service, dhrubataraai.com terms, Astrology platform terms",
        "breadcrumb_name": {"as": "Terms of Service", "bn": "Terms of Service", "hi": "Terms of Service", "en": "Terms of Service"},
    },
    "/blog": {
        "title": {
            "as": "ধ্ৰুৱতৰা AI ব্লগ (Dhrubatara Ai Blog) — জ্যোতিষ, কুণ্ডলী আৰু ৰাশিফল প্ৰবন্ধ",
            "bn": "ধ্রুবতারা AI ব্লগ (Dhrubatara Ai Blog) — জ্যোতিষ, কুণ্ডলী ও রাশিফল প্রবন্ধ",
            "hi": "ध्रुवतारा AI ब्लॉग (Dhrubatara Ai Blog) — ज्योतिष, कुंडली और राशिफल लेख",
            "en": "Dhrubatara Ai Blog — Vedic Astrology, Kundali, KP & Numerology Articles",
        },
        "description": {
            "as": "বৈদিক জ্যোতিষ, কেপি জ্যোতিষ, জন্ম কুণ্ডলী, ৰাশিফল, গ্ৰহ দোষ আৰু লু চু গ্ৰীড সংখ্যাতত্ত্বৰ গভীৰ বিশ্লেষণাত্মক প্ৰবন্ধ পঢ়ক ধ্ৰুৱতৰা AI ব্লগত।",
            "bn": "বৈদিক জ্যোতিষ, কেপি জ্যোতিষ, জন্ম কুণ্ডলী, রাশিফল, গ্রহ দোষ ও লো শু গ্রিড সংখ্যাতত্ত্বের গভীর বিশ্লেষণাত্মক প্রবন্ধ পড়ুন ধ্রুবতারা AI ব্লগে।",
            "hi": "वैदिक ज्योतिष, केपी ज्योतिष, जन्म कुंडली, राशिफल, ग्रह दोष और लो शू ग्रिड अंकशास्त्र के गहन विश्लेषणात्मक लेख पढ़ें ध्रुवतारा AI ब्लॉग पर।",
            "en": "Explore expert articles on Vedic Astrology, KP Astrology, Janma Kundali, Planetary Yogas & Doshas, Rashifal, and Lo Shu Grid Numerology on Dhrubatara Ai Blog.",
        },
        "keywords": {
            "as": "Dhrubatara Ai Blog, ধ্ৰুৱতৰা AI ব্লগ, Assamese Astrology Blog, Vedic Astrology Articles, Kundali Guide",
            "bn": "Dhrubatara Ai Blog, ধ্রুবতারা AI ব্লগ, Bengali Astrology Blog, Vedic Astrology Articles, Kundali Guide",
            "hi": "Dhrubatara Ai Blog, ध्रुवतारा AI ब्लॉग, Hindi Astrology Blog, Vedic Astrology Articles, Kundali Guide",
            "en": "Dhrubatara Ai Blog, Vedic Astrology Blog, KP Astrology Articles, Kundali Blog, Rashifal Articles",
        },
        "breadcrumb_name": {
            "as": "Dhrubatara Ai Blog",
            "bn": "Dhrubatara Ai Blog",
            "hi": "Dhrubatara Ai Blog",
            "en": "Dhrubatara Ai Blog",
        },
    },
}


def _pick_lang(val, lang: str, fallback: str = "") -> str:
    if isinstance(val, dict):
        return val.get(lang) or val.get("en") or val.get("as") or fallback
    return str(val or fallback)


def build_seo_context(path: str, lang: str = "as", query_lang: str = None, overrides: dict = None) -> dict:
    """
    Build normalized SEO context (title, description, keywords, canonical_url,
    og_image, robots, hreflang_links, and JSON-LD structured data payloads).
    """
    clean_path = "/" if not path or path == "/index" else path.rstrip("/") or "/"
    meta_def = PAGE_SEO.get(clean_path, PAGE_SEO["/"])
    site_name = SITE_NAMES.get(lang, SITE_NAMES["as"])

    title = _pick_lang(meta_def.get("title"), lang, f"{site_name}")
    description = _pick_lang(meta_def.get("description"), lang)
    keywords = meta_def.get("keywords", "Dhrubatara AI, Vedic Astrology, KP Astrology")
    og_image = DEFAULT_OG_IMAGE
    og_type = "website"

    is_private = (
        clean_path in NOINDEX_PATHS
        or clean_path.startswith("/admin")
        or clean_path.startswith("/api/")
    )
    robots = "noindex, nofollow" if is_private else "index, follow"

    # Every route must self-canonicalize to its clean URL (never canonicalize /login to /
    # and never treat ?lang=as or untranslated ?lang= parameters as separate canonical URLs).
    canonical_path = clean_path
    is_multilang = (
        clean_path in MULTILINGUAL_SITEMAP_PATHS
        and not is_private
        and not (overrides and overrides.get("article"))
    )
    if is_multilang and query_lang and query_lang in SUPPORTED_LANGUAGES and query_lang != "as":
        canonical_url = f"{SITE_URL}{canonical_path}?lang={query_lang}"
    else:
        canonical_url = f"{SITE_URL}{canonical_path}"

    # Apply explicit template overrides if provided
    if overrides:
        if overrides.get("title"):
            title = str(overrides["title"])
        if overrides.get("description"):
            description = str(overrides["description"])
        if overrides.get("keywords"):
            keywords = str(overrides["keywords"])
        if overrides.get("canonical_url"):
            canonical_url = str(overrides["canonical_url"])
        if overrides.get("og_image"):
            og_image = str(overrides["og_image"])
        if overrides.get("og_type"):
            og_type = str(overrides["og_type"])
        if overrides.get("robots"):
            robots = str(overrides["robots"])

    # Bi-directional hreflang alternates ONLY for truly multi-language public pages.
    # Default language (Assamese 'as') and x-default point directly to the clean root URL
    # so ?lang=as never duplicates the bare URL.
    hreflang_links = []
    if is_multilang:
        base_href = f"{SITE_URL}{canonical_path}"
        hreflang_links.append({"hreflang": "x-default", "href": base_href})
        hreflang_links.append({"hreflang": "as", "href": base_href})
        for code in SUPPORTED_LANGUAGES:
            if code != "as":
                hreflang_links.append({"hreflang": code, "href": f"{base_href}?lang={code}"})

    # JSON-LD Structured Data
    jsonld_schemas = []
    if canonical_path == "/" and clean_path != "/login":
        jsonld_schemas.append({
            "@context": "https://schema.org",
            "@type": "WebSite",
            "@id": f"{SITE_URL}/#website",
            "name": site_name,
            "alternateName": ["ধ্ৰুৱতৰা AI", "ধ্রুবতারা AI", "ध्रुवतारा AI", "Dhrubatara AI"],
            "url": f"{SITE_URL}/",
            "inLanguage": list(SUPPORTED_LANGUAGES),
            "publisher": {
                "@type": "Person",
                "name": "Ditul Sarma",
            },
        })
        jsonld_schemas.append({
            "@context": "https://schema.org",
            "@type": "SoftwareApplication",
            "name": "Dhrubatara AI — Vedic & KP Astrology Platform",
            "operatingSystem": "Web, Android, iOS, Windows",
            "applicationCategory": "LifestyleApplication",
            "url": f"{SITE_URL}/",
            "image": DEFAULT_OG_IMAGE,
            "description": description,
            "inLanguage": list(SUPPORTED_LANGUAGES),
            "author": {
                "@type": "Person",
                "name": "Ditul Sarma",
            },
            "offers": {
                "@type": "Offer",
                "price": "0",
                "priceCurrency": "INR",
            },
        })
    elif not is_private:
        home_bc = _pick_lang(PAGE_SEO["/"]["breadcrumb_name"], lang, "Home")
        art = (overrides or {}).get("article")
        if art:
            blog_bc = _pick_lang(PAGE_SEO["/blog"]["breadcrumb_name"], lang, "Dhrubatara Ai Blog")
            jsonld_schemas.append({
                "@context": "https://schema.org",
                "@type": "BreadcrumbList",
                "itemListElement": [
                    {
                        "@type": "ListItem",
                        "position": 1,
                        "name": home_bc,
                        "item": f"{SITE_URL}/",
                    },
                    {
                        "@type": "ListItem",
                        "position": 2,
                        "name": blog_bc,
                        "item": f"{SITE_URL}/blog",
                    },
                    {
                        "@type": "ListItem",
                        "position": 3,
                        "name": art.get("headline", title),
                        "item": canonical_url,
                    },
                ],
            })
            jsonld_schemas.append({
                "@context": "https://schema.org",
                "@type": "BlogPosting",
                "headline": art.get("headline", title),
                "description": art.get("description", description),
                "keywords": art.get("keywords", keywords),
                "image": art.get("image", og_image),
                "datePublished": art.get("date_published", datetime.utcnow().strftime("%Y-%m-%d")),
                "dateModified": art.get("date_modified", datetime.utcnow().strftime("%Y-%m-%d")),
                "inLanguage": art.get("language", lang),
                "author": {"@type": "Person", "name": art.get("author", "Ditul Sarma")},
                "publisher": {
                    "@type": "Organization",
                    "name": "Dhrubatara AI",
                    "url": f"{SITE_URL}/",
                    "logo": {"@type": "ImageObject", "url": DEFAULT_OG_IMAGE},
                },
                "mainEntityOfPage": {"@type": "WebPage", "@id": canonical_url},
            })
        elif clean_path == "/blog":
            bc_name = _pick_lang(meta_def.get("breadcrumb_name"), lang, "Dhrubatara Ai Blog")
            jsonld_schemas.append({
                "@context": "https://schema.org",
                "@type": "BreadcrumbList",
                "itemListElement": [
                    {
                        "@type": "ListItem",
                        "position": 1,
                        "name": home_bc,
                        "item": f"{SITE_URL}/",
                    },
                    {
                        "@type": "ListItem",
                        "position": 2,
                        "name": bc_name,
                        "item": canonical_url,
                    },
                ],
            })
            jsonld_schemas.append({
                "@context": "https://schema.org",
                "@type": "Blog",
                "name": "Dhrubatara Ai Blog",
                "url": canonical_url,
                "description": description,
                "inLanguage": list(SUPPORTED_LANGUAGES),
                "publisher": {
                    "@type": "Organization",
                    "name": "Dhrubatara AI",
                    "url": f"{SITE_URL}/",
                },
            })
        else:
            bc_name = _pick_lang(meta_def.get("breadcrumb_name"), lang, title)
            jsonld_schemas.append({
                "@context": "https://schema.org",
                "@type": "BreadcrumbList",
                "itemListElement": [
                    {
                        "@type": "ListItem",
                        "position": 1,
                        "name": home_bc,
                        "item": f"{SITE_URL}/",
                    },
                    {
                        "@type": "ListItem",
                        "position": 2,
                        "name": bc_name,
                        "item": canonical_url,
                    },
                ],
            })
            jsonld_schemas.append({
                "@context": "https://schema.org",
                "@type": "WebApplication",
                "name": title,
                "url": canonical_url,
                "applicationCategory": "LifestyleApplication",
                "operatingSystem": "All",
                "description": description,
                "inLanguage": lang,
            })

    # FAQPage schema for routes with structured FAQs
    faqs = (overrides or {}).get("faqs") or (meta_def.get("faqs") if (clean_path in PAGE_SEO and not (overrides or {}).get("article")) else None)
    if faqs and clean_path != "/login" and not is_private:
        jsonld_schemas.append({
            "@context": "https://schema.org",
            "@type": "FAQPage",
            "mainEntity": [
                {
                    "@type": "Question",
                    "name": item["q"],
                    "acceptedAnswer": {"@type": "Answer", "text": item["a"]},
                }
                for item in faqs
            ],
        })

    return {
        "title": title,
        "description": description,
        "keywords": keywords,
        "robots": robots,
        "canonical_url": canonical_url,
        "og_image": og_image,
        "og_type": og_type,
        "og_locale": OG_LOCALES.get(lang, "en_US"),
        "site_name": site_name,
        "hreflang_links": hreflang_links,
        "jsonld_schemas": jsonld_schemas,
    }


def _fetch_dynamic_blog_entries(db_path: str) -> list:
    """Safely check SQLite for any blog/post table and return sitemap items if present."""
    entries = []
    if not db_path:
        return entries
    conn = None
    try:
        conn = sqlite3.connect(db_path)
        conn.row_factory = sqlite3.Row
        tables = {
            row["name"].lower(): row["name"]
            for row in conn.execute("SELECT name FROM sqlite_master WHERE type='table'").fetchall()
        }
        for candidate in ("blog_posts", "blogs", "posts", "articles"):
            if candidate in tables:
                tname = tables[candidate]
                cols = {
                    r["name"].lower()
                    for r in conn.execute(f"PRAGMA table_info({tname})").fetchall()
                }
                slug_col = "slug" if "slug" in cols else ("id" if "id" in cols else None)
                if not slug_col:
                    continue
                where_sql = "WHERE is_published = 1" if "is_published" in cols else ("WHERE published = 1" if "published" in cols else "")
                date_col = "updated_at" if "updated_at" in cols else ("created_at" if "created_at" in cols else None)
                sel = f"{slug_col}" + (f", {date_col}" if date_col else "")
                rows = conn.execute(f"SELECT {sel} FROM {tname} {where_sql}").fetchall()
                for row in rows:
                    slug = quote(str(row[0]).strip())
                    if not slug:
                        continue
                    lastmod = str(row[1])[:10] if (date_col and row[1]) else datetime.utcnow().strftime("%Y-%m-%d")
                    entries.append({
                        "loc": f"{SITE_URL}/blog/{slug}",
                        "lastmod": lastmod,
                        "changefreq": "weekly",
                        "priority": "0.7",
                        "multilang": False,
                    })
                break
    except Exception:
        return []
    finally:
        if conn:
            conn.close()
    return entries


def generate_sitemap_xml(db_path: str = None) -> str:
    """Generate dynamic XML sitemap with hreflang alternates for public routes and blogs."""
    today = datetime.utcnow().strftime("%Y-%m-%d")
    lines = [
        '<?xml version="1.0" encoding="UTF-8"?>',
        '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9" xmlns:xhtml="http://www.w3.org/1999/xhtml">',
    ]

    url_items = []
    for route in PUBLIC_SITEMAP_ROUTES:
        path = route["path"]
        url_items.append({
            "loc": f"{SITE_URL}{path}",
            "lastmod": today,
            "changefreq": route["changefreq"],
            "priority": route["priority"],
            "multilang": route.get("multilang", True),
            "base_url": f"{SITE_URL}{path}",
        })

    for blog in _fetch_dynamic_blog_entries(db_path):
        blog["base_url"] = blog["loc"]
        url_items.append(blog)

    for item in url_items:
        lines.append("  <url>")
        lines.append(f"    <loc>{item['loc']}</loc>")
        lines.append(f"    <lastmod>{item['lastmod']}</lastmod>")
        lines.append(f"    <changefreq>{item['changefreq']}</changefreq>")
        lines.append(f"    <priority>{item['priority']}</priority>")
        if item.get("multilang"):
            base_u = item["base_url"]
            lines.append(f'    <xhtml:link rel="alternate" hreflang="x-default" href="{base_u}"/>')
            lines.append(f'    <xhtml:link rel="alternate" hreflang="as" href="{base_u}"/>')
            for code in SUPPORTED_LANGUAGES:
                if code != "as":
                    sep = "&amp;" if "?" in base_u else "?"
                    lines.append(f'    <xhtml:link rel="alternate" hreflang="{code}" href="{base_u}{sep}lang={code}"/>')
        lines.append("  </url>")

    lines.append("</urlset>")
    return "\n".join(lines)


def generate_robots_txt() -> str:
    """Generate robots.txt allowing public pages and disallowing private/admin/API routes."""
    return "\n".join([
        "User-agent: *",
        "Allow: /",
        "Disallow: /admin",
        "Disallow: /admin/",
        "Disallow: /api/",
        "Disallow: /login",
        "Disallow: /auth/",
        "Disallow: /register",
        "Disallow: /verify",
        "Disallow: /logout",
        "Disallow: /dashboard",
        "Disallow: /forgot-password",
        "Disallow: /traceback",
        "Disallow: /set-language/",
        "Disallow: /download-",
        "Disallow: /custom-pdf",
        "Disallow: /kp-download-",
        "Disallow: /kp-predict-query",
        "Disallow: /jotok-milan/download-pdf",
        "Disallow: /numerology/download-pdf",
        "Disallow: /lal-kitab/chart",
        "Disallow: /generate-patrika",
        "Disallow: /pratyantar-editor",
        "Disallow: /feature-locked",
        "Disallow: /kundli-view",
        "Disallow: /private_data/",
        "",
        f"Sitemap: {SITE_URL}/sitemap.xml",
    ]) + "\n"
