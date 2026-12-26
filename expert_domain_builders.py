"""
Deep Vedic Domain Calculation & Narrative Builders
==================================================
Provides rich, topic-specific calculations across all 4 languages (as, bn, hi, en)
for Health, Wealth (Dhan), Child, Father, Love, Marriage (including Navamsa D9),
Career, and Accident — ensuring each domain reads deeply on its own subject
rather than falling back to generic boilerplate.
"""

from typing import Any, Dict, List, Tuple

SIGN_ELEMENTS = (
    "fire", "earth", "air", "water",
    "fire", "earth", "air", "water",
    "fire", "earth", "air", "water",
)

# Fruitfulness of zodiac signs for Putra (Progeny) calculation
FRUITFUL_SIGNS = {1, 3, 6, 7, 11}     # Taurus, Cancer, Libra, Scorpio, Pisces
BARREN_SIGNS = {0, 4, 5}              # Aries, Leo, Virgo
MODERATE_SIGNS = {2, 8, 9, 10}        # Gemini, Sagittarius, Capricorn, Aquarius

NATURAL_BENEFICS = {"Moon", "Mercury", "Jupiter", "Venus"}
NATURAL_MALEFICS = {"Sun", "Mars", "Saturn", "Rahu", "Ketu"}
DUSTHANA = {6, 8, 12}

GOOD_DIGNITY = {"EXALTED", "MOOLATRIKONA", "OWN_SIGN", "FRIEND_SIGN"}
WEAK_DIGNITY = {"DEBILITATED", "ENEMY_SIGN"}

CAREER_SIGNIFICANCE = {
    "as": {
        "Sun": "চৰকাৰী সেৱা, প্ৰশাসন, চিকিৎসা, নেতৃত্ব বা ব্যৱস্থাপনা",
        "Moon": "জনসংযোগ, আতিথ্য, তৰল/খাদ্য বাণিজ্য, নাৰ্ছিং, কলা বা ভ্ৰমণ খণ্ড",
        "Mars": "অভিযান্ত্ৰিক (Engineering), আৰক্ষী/প্ৰতিৰক্ষা, ৰিয়েল ইষ্টেট, অস্ত্ৰোপচাৰ বা কাৰিকৰী উদ্যোগ",
        "Mercury": "ব্যৱসায়, হিচাপ-নিকাচ, তথ্য-প্ৰযুক্তি (IT), শিক্ষণ, লেখনি, জ্যোতিষ বা সংবাদ মাধ্যম",
        "Jupiter": "শিক্ষা, আইন, বিত্তীয় পৰামৰ্শ, বেংকিং, ধৰ্ম-দৰ্শন বা উচ্চ পদবী",
        "Venus": "কলা, ফেশ্বন, সংবাদ মাধ্যম, বিলাসী সামগ্ৰী, বাহন, হোটেল বা সৌন্দৰ্য খণ্ড",
        "Saturn": "উৎপাদন, নিৰ্মাণ, আইনী সেৱা, কয়লা/লোহা/খনিজ, অপাৰেচন বা গৱেষণা",
        "Rahu": "তথ্য-প্ৰযুক্তি, বিদেশী সংযোগ, ডিজিটেল মেডিয়া, উৰণ, ৰসায়ন বা অগতানুগতিক উদ্যোগ",
        "Ketu": "গৱেষণা, চিকিৎসা, ফাৰ্মাচী, আধ্যাত্মিক শিক্ষা, ছফ্টৱেৰ আৰ্কিটেকচাৰ বা গূঢ় বিজ্ঞান",
    },
    "bn": {
        "Sun": "সরকারি চাকরি, প্রশাসন, চিকিৎসা, নেতৃত্ব বা ব্যবস্থাপনা",
        "Moon": "জনসংযোগ, আতিথেয়তা, খাদ্য/তরল বাণিজ্য, নার্সিং, শিল্পকলা বা ভ্রমণ খাত",
        "Mars": "ইঞ্জিনিয়ারিং, পুলিশ/প্রতিরক্ষা, রিয়েল এস্টেট, শল্যচিকিৎসা বা কারিগরি শিল্প",
        "Mercury": "ব্যবসা, হিসাবরক্ষণ, তথ্যপ্রযুক্তি (IT), শিক্ষকতা, লেখালেখি, জ্যোতিষ বা মিডিয়া",
        "Jupiter": "শিক্ষা, আইন, আর্থিক পরামর্শ, ব্যাংকিং, দর্শন বা উচ্চ প্রশাসনিক পদ",
        "Venus": "শিল্পকলা, ফ্যাশন, মিডিয়া, বিলাসবহুল পণ্য, যানবাহন, হোটেল বা সৌন্দর্য খাত",
        "Saturn": "উৎপাদন, নির্মাণ, আইন সেবা, লোহা/খনিজ, অপারেশন বা গভীর গবেষণা",
        "Rahu": "তথ্যপ্রযুক্তি, বিদেশি সংযোগ, ডিজিটাল মিডিয়া, বিমান বা আধুনিক অপ্রচলিত উদ্যোগ",
        "Ketu": "গবেষণা, চিকিৎসা, ফার্মাসি, আধ্যাত্মিক শিক্ষা, সফটওয়্যার বিশ্লেষণ বা গূঢ় বিজ্ঞান",
    },
    "hi": {
        "Sun": "सरकारी सेवा, प्रशासन, चिकित्सा, नेतृत्व अथवा प्रबंधन",
        "Moon": "जनसंपर्क, आतिथ्य, जल/खाद्य व्यापार, नर्सिंग, कला या पर्यटन क्षेत्र",
        "Mars": "इंजीनियरिंग, पुलिस/रक्षा, रियल एस्टेट, शल्य-चिकित्सा या तकनीकी उद्योग",
        "Mercury": "व्यापार, लेखांकन, आईटी (IT), शिक्षण, लेखन, ज्योतिष या मीडिया",
        "Jupiter": "शिक्षा, कानून, वित्तीय सलाह, बैंकिंग, शिक्षण या उच्च परामर्श पद",
        "Venus": "कला, फैशन, मीडिया, विलासिता व्यवसाय, वाहन, होटल या सौंदर्य क्षेत्र",
        "Saturn": "विनिर्माण, निर्माण, विधिक सेवा, लौह/खनिज, संचालन या अनुसंधान",
        "Rahu": "सूचना प्रौद्योगिकी, विदेशी व्यापार, डिजिटल मीडिया, उड्डयन या आधुनिक उद्योग",
        "Ketu": "अनुसंधान, चिकित्सा, फार्मेसी, आध्यात्मिक मार्गदर्शन, विश्लेषण या गूढ़ विज्ञान",
    },
    "en": {
        "Sun": "government administration, leadership roles, medicine, or executive authority",
        "Moon": "public relations, hospitality, food/beverage trade, healthcare, arts, or travel",
        "Mars": "engineering, defense/police, real estate, surgery, or technical manufacturing",
        "Mercury": "commerce, finance/accounting, IT, teaching, writing, astrology, or communication",
        "Jupiter": "education, law, banking, advisory roles, mentoring, or institutional leadership",
        "Venus": "creative arts, media, design, hospitality, automobiles, luxury goods, or aesthetics",
        "Saturn": "heavy industry, construction, legal compliance, long-term administration, or operations",
        "Rahu": "software/AI technology, foreign enterprises, digital media, aviation, or unconventional trade",
        "Ketu": "research, medicine, pharmaceuticals, deep analytics, spiritual sciences, or architecture",
    },
}


def _d9_sign(lon: float) -> int:
    return int((lon % 360.0) * 0.3) % 12


def _house_list_text(engine: Any, codes: List[str]) -> str:
    if not codes:
        return engine.ui["none"]
    return ", ".join(engine.p_name(c) for c in codes)


def _house_malefic_aspects(ctx: Dict[str, Any], house_num: int) -> List[str]:
    return sorted({
        a["aspecting"] for a in ctx["aspects"]
        if a["target_house"] == house_num and a["aspecting"] in NATURAL_MALEFICS
    })


def _house_benefic_aspects(ctx: Dict[str, Any], house_num: int) -> List[str]:
    return sorted({
        a["aspecting"] for a in ctx["aspects"]
        if a["target_house"] == house_num and a["aspecting"] in NATURAL_BENEFICS
    })


def _dosha_label(engine: Any, ctx: Dict[str, Any]) -> Tuple[str, str]:
    """Compute dominant Ayurvedic Tridosha constitution (Vata / Pitta / Kapha) from Lagna, Moon, and Sun/Mars/Saturn."""
    counts = {"pitta": 0, "kapha": 0, "vata": 0}
    l_elem = SIGN_ELEMENTS[ctx["lagna_sign"]]
    m_elem = SIGN_ELEMENTS[ctx["moon_sign"]]
    for elem, wt in ((l_elem, 2), (m_elem, 2)):
        if elem == "fire":
            counts["pitta"] += wt
        elif elem in ("water", "earth"):
            counts["kapha"] += wt
        else:
            counts["vata"] += wt

    planets = ctx["planets"]
    for code, dtype in (("Sun", "pitta"), ("Mars", "pitta"), ("Moon", "kapha"), ("Venus", "kapha"), ("Jupiter", "kapha"), ("Saturn", "vata"), ("Rahu", "vata"), ("Mercury", "vata")):
        pl = planets[code]
        if pl["house"] in (1, 6, 8) or pl["dignity"] in WEAK_DIGNITY:
            counts[dtype] += 1

    top = max(counts, key=lambda k: counts[k])
    names = {
        "as": {"pitta": "পিত্ত প্ৰধান", "kapha": "কফ প্ৰধান", "vata": "বাত প্ৰধান"},
        "bn": {"pitta": "পিত্ত প্রধান", "kapha": "কফ প্রধান", "vata": "বাত প্রধান"},
        "hi": {"pitta": "पित्त प्रधान", "kapha": "कफ प्रधान", "vata": "वात प्रधान"},
        "en": {"pitta": "Pitta-dominant", "kapha": "Kapha-dominant", "vata": "Vata-dominant"},
    }[engine.lang]
    advice = {
        "as": {
            "pitta": "অতি টেঙা, মচলাযুক্ত বা জ্বলা-পোৰা বঢ়োৱা আহাৰ, ৰ'দ আৰু অত্যধিক খং পৰিহাৰ কৰি শীতল ফল-মূল ও প্ৰচুৰ পানী গ্ৰহণ কৰিব।",
            "kapha": "ঠাণ্ডা, অধিক মিঠা বা চৰ্বিযুক্ত আহাৰ কমাই পুৱা খোজকঢ়া, প্ৰাণায়াম আৰু হালধী-আদা আদি গৰম মসলা সীমিত পৰিমাণে ল'ব।",
            "vata": "বাহি বা অতি শুকান খাদ্য এৰি নিয়মিত সময়মতে আহাৰ গ্ৰহণ, গৰম তেল মালিচ, গধুৰ চিন্তামুক্ত জিৰণি আৰু যোগাভ্যাস কৰিব।",
        },
        "bn": {
            "pitta": "অতিরিক্ত ঝাল, মসলা বা অ্যাসিডিটি বাড়ানো খাবার এবং প্রখর রোদ এড়িয়ে শীতল ফল ও পর্যাপ্ত জল পান করুন।",
            "kapha": "ঠান্ডা, অতিরিক্ত মিষ্টি বা চর্বিযুক্ত খাবার কমিয়ে সকালে হাঁটা, প্রাণায়াম ও সুষম হালকা আহার গ্রহণ করুন।",
            "vata": "বাসি বা শুকনো খাবার এড়িয়ে নিয়মিত সময়ে পুষ্টিকর আহার, হালকা তেল মালিশ, পর্যাপ্ত ঘুম ও যোগব্যায়াম করুন।",
        },
        "hi": {
            "pitta": "अत्यधिक तीखा, मसालेदार या अम्ल बढ़ाने वाला भोजन तथा क्रोध से बचें; शीतल फल और पर्याप्त जल लें।",
            "kapha": "ठंडा, अधिक मीठा या वसायुक्त आहार कम करें तथा प्रातः भ्रमण, प्राणायाम और हल्का सुपाच्य भोजन अपनाएँ।",
            "vata": "बासी या रूखा भोजन त्यागें, समय पर गुनगुना पौष्टिक आहार, हल्की तेल मालिश और नियमित नींद रखें।",
        },
        "en": {
            "pitta": "Favor cooling foods, hydration, calm routines, and limit excess spice, late nights, or anger.",
            "kapha": "Prioritize brisk morning exercise, pranayama, warm digestive spices, and moderate sweets or heavy dairy.",
            "vata": "Maintain regular meal and sleep timings, warm nourishing meals, oil massage, and grounding relaxation.",
        },
    }[engine.lang]
    return names[top], advice[top]


def build_health_enrichment(engine: Any, ctx: Dict[str, Any]) -> Tuple[int, List[str], List[str]]:
    """Return medical-astrology deep paragraphs BEFORE DB bodyparts details."""
    lang = engine.lang
    planets = ctx["planets"]
    occ = ctx["house_occupants"]
    hl = ctx["house_lords"]
    l1, l6, l8, l12 = hl[1], hl[6], hl[8], hl[12]
    p_l1, p_l6, p_l8, p_l12 = planets[l1], planets[l6], planets[l8], planets[l12]
    sun, moon = planets["Sun"], planets["Moon"]
    dosha_name, dosha_tip = _dosha_label(engine, ctx)

    paras: List[str] = []
    rems: List[str] = [dosha_tip]
    delta = 0

    if p_l1["dignity"] in GOOD_DIGNITY and p_l1["house"] not in DUSTHANA:
        delta += 4
    elif p_l1["house"] in DUSTHANA or p_l1["dignity"] == "DEBILITATED":
        delta -= 4

    h1_occ = _house_list_text(engine, occ[1])
    h6_occ = _house_list_text(engine, occ[6])
    h8_occ = _house_list_text(engine, occ[8])
    h12_occ = _house_list_text(engine, occ[12])
    hb1 = engine.health_bodyparts.get(1, {})
    hb6 = engine.health_bodyparts.get(6, {})
    hb8 = engine.health_bodyparts.get(8, {})
    hb12 = engine.health_bodyparts.get(12, {})

    if lang == "as":
        paras.append(
            f"শাৰীৰিক গঠন ও ত্ৰিদোষ প্ৰকৃতি: আপোনাৰ {ctx['lagna_rashi']} লগ্ন আৰু {ctx['moon_rashi']} চন্দ্ৰ ৰাশি অনুসৰি শৰীৰটো {dosha_name}। "
            f"লগ্নপতি {p_l1['name']} বৰ্তমান {engine.h_ord(p_l1['house'])} ভাবত ({p_l1['rashi']}, {engine._dignity_label(p_l1['dignity'])}, {p_l1['nak_name']} নক্ষত্ৰত) অৱস্থিত আৰু লগ্ন ভাবত স্থিত গ্ৰহ: {h1_occ}। "
            f"ইয়াৰ দ্বাৰা মূলতঃ {hb1.get('body_parts', 'মূৰ, মগজু আৰু সামগ্ৰিক জীৱনীশক্তি')}-ৰ ওপৰত স্বাস্থ্যৰ ভেটি নিৰ্ভৰ কৰে।"
        )
        paras.append(
            f"আত্মবল (সূৰ্য) ও মানসিক-শৰীৰ সুৰক্ষা (চন্দ্ৰ): জীৱনীশক্তিৰ কাৰক ৰবি {engine.h_ord(sun['house'])} ভাবত ({sun['rashi']}, {engine._dignity_label(sun['dignity'])}) থকাত হৃদযন্ত্ৰ, হাড়, সোঁ চকু আৰু ৰোগ প্ৰতিৰোধ ক্ষমতাত ইয়াৰ পোনে পোনে প্ৰভাৱ পৰে। "
            f"মন ও জল-ধাতুৰ কাৰক চন্দ্ৰ {engine.h_ord(moon['house'])} ভাবত ({moon['rashi']}, {moon['nak_name']} নক্ষত্ৰ) থকাত শ্বাস-প্ৰশ্বাস, কফ, তেজ ও মানসিক শান্তিৰ বাবে নিয়মিত টোপনি ও জলপান জৰুৰী।"
        )
        paras.append(
            f"৬ষ্ঠ ৰোগ স্থান ({h6_occ}) ও ষষ্ঠপতি {p_l6['name']}: ৰোগ, হজম ও দৈনন্দিন অসুস্থতাৰ অধিপতি {p_l6['name']} {engine.h_ord(p_l6['house'])} ভাবত ({engine._dignity_label(p_l6['dignity'])}) অৱস্থান কৰিছে। "
            f"এই অৱস্থানে {hb6.get('health_problems', 'পেট, অন্ত্ৰ, কিডনী বা বিপাকীয় অসুবিধা')}-ৰ ক্ষেত্ৰত সজাগ হ'বলৈ সূচায়।"
        )
        paras.append(
            f"৮ম আয়ুস-জটিলতা ও ১২শ চিকিৎসালয় বিচাৰ: অষ্টমপতি {p_l8['name']} {engine.h_ord(p_l8['house'])} ভাবত (৮মত স্থিত গ্ৰহ: {h8_occ}) আৰু দ্বাদশপতি {p_l12['name']} {engine.h_ord(p_l12['house'])} ভাবত (১২শত স্থিত গ্ৰহ: {h12_occ}) অৱস্থিত। "
            f"গতিকে দীৰ্ঘম্যাদী ৰোগ, অস্ত্ৰোপচাৰ ({hb8.get('body_parts', 'গুপ্ত অঙ্গ')}) অথবা নিদ্ৰাহীনতা ও চিকিৎসালয় ব্যয় ({hb12.get('health_problems', 'টোপনি ও ভৰি-চকুৰ যত্ন')}) ৰোধ কৰিবলৈ আগতীয়া স্বাস্থ্য পৰীক্ষা উপকাৰী।"
        )
    elif lang == "bn":
        paras.append(
            f"শারীরিক গঠন ও ত্রিদোষ প্রকৃতি: আপনার {ctx['lagna_rashi']} লগ্ন এবং {ctx['moon_rashi']} চন্দ্র রাশি অনুযায়ী দেহ প্রকৃতি {dosha_name}। "
            f"লগ্নপতি {p_l1['name']} বর্তমানে {engine.h_ord(p_l1['house'])} ভাবে ({p_l1['rashi']}, {engine._dignity_label(p_l1['dignity'])}, {p_l1['nak_name']} নক্ষত্রে) অবস্থান করছেন এবং লগ্নে স্থিত গ্রহ: {h1_occ}।"
        )
        paras.append(
            f"প্রাণশক্তি (সূর্য) ও মানসিক-শারীরিক ভারসাম্য (চন্দ্র): সূর্য {engine.h_ord(sun['house'])} ভাবে ({sun['rashi']}, {engine._dignity_label(sun['dignity'])}) অবস্থান করে হৃদযন্ত্র, হাড় ও দৃষ্টিশক্তি নিয়ন্ত্রণ করে। "
            f"চন্দ্র {engine.h_ord(moon['house'])} ভাবে ({moon['rashi']}, {moon['nak_name']} নক্ষত্রে) থাকায় ফুসফুস, স্নায়ু ও মানসিক প্রশান্তির জন্য পর্যাপ্ত ঘুম প্রয়োজন।"
        )
        paras.append(
            f"৬ষ্ঠ রোগ ভাব ({h6_occ}) ও ষষ্ঠপতি {p_l6['name']}: রোগ ও হজমশক্তির কারক {p_l6['name']} {engine.h_ord(p_l6['house'])} ভাবে ({engine._dignity_label(p_l6['dignity'])}) থাকায় "
            f"{hb6.get('health_problems', 'হজম, কিডনি বা বিপাকজনিত সমস্যা')}-র বিষয়ে খাদ্যাভ্যাসে সতর্কতা জরুরি।"
        )
        paras.append(
            f"৮ম আয়ু-জটিলতা ও ১২শ হাসপাতাল বিশ্লেষণ: অষ্টমপতি {p_l8['name']} {engine.h_ord(p_l8['house'])} ভাবে (৮মে: {h8_occ}) এবং দ্বাদশপতি {p_l12['name']} {engine.h_ord(p_l12['house'])} ভাবে (১২শে: {h12_occ}) থাকায় "
            f"দীর্ঘস্থায়ী রোগ, {hb8.get('health_problems', 'অস্ত্রোপচার সতর্কতা')} বা {hb12.get('health_problems', 'অনিদ্রা ও চিকিৎসা ব্যয়')} এড়াতে নিয়মিত রুটিন পরীক্ষা বজায় রাখুন।"
        )
    elif lang == "hi":
        paras.append(
            f"शारीरिक प्रकृति एवं त्रिदोष संतुलन: आपकी {ctx['lagna_rashi']} लग्न तथा {ctx['moon_rashi']} चंद्र राशि के अनुसार शरीर की प्रकृति {dosha_name} है। "
            f"लग्नेश {p_l1['name']} {engine.h_ord(p_l1['house'])} भाव में ({p_l1['rashi']}, {engine._dignity_label(p_l1['dignity'])}, {p_l1['nak_name']} नक्षत्र) स्थित हैं और लग्न में स्थित ग्रह: {h1_occ}।"
        )
        paras.append(
            f"जीवनी शक्ति (सूर्य) एवं मन-कफ बल (चंद्र): सूर्य {engine.h_ord(sun['house'])} भाव में ({sun['rashi']}, {engine._dignity_label(sun['dignity'])}) होकर हृदय, अस्थि व नेत्र स्वास्थ्य को प्रभावित करते हैं। "
            f"चंद्रमा {engine.h_ord(moon['house'])} भाव में होने से श्वसन, रक्त एवं मानसिक शांति हेतु नियमित विश्राम आवश्यक है।"
        )
        paras.append(
            f"षष्ठ रोग भाव ({h6_occ}) व षष्ठेश {p_l6['name']}: रोग व पाचन भाव के स्वामी {p_l6['name']} {engine.h_ord(p_l6['house'])} भाव में ({engine._dignity_label(p_l6['dignity'])}) होने से "
            f"{hb6.get('health_problems', 'पाचन, गुर्दे या चयापचय संबंधी विकार')} के प्रति सतर्कता अपेक्षित है।"
        )
        paras.append(
            f"अष्टम दीर्घ रोग व द्वादश व्यय विश्लेषण: अष्टमेश {p_l8['name']} {engine.h_ord(p_l8['house'])} भाव में (अष्टम ग्रह: {h8_occ}) तथा द्वादशेश {p_l12['name']} {engine.h_ord(p_l12['house'])} भाव में (द्वादश ग्रह: {h12_occ}) स्थित हैं; "
            f"अतः {hb8.get('health_problems', 'गुप्त या पुराने रोग')} एवं {hb12.get('health_problems', 'अनिद्रा व औषधि व्यय')} से बचाव हेतु समय-समय पर स्वास्थ्य जांच करवाएँ।"
        )
    else:
        paras.append(
            f"Constitutional Health & Tridosha Balance: Based on {ctx['lagna_rashi']} Lagna and {ctx['moon_rashi']} Moon sign, your physiology leans {dosha_name}. "
            f"Your Lagna Lord {p_l1['name']} sits in the {engine.h_ord(p_l1['house'])} house ({p_l1['rashi']}, {engine._dignity_label(p_l1['dignity'])}, {p_l1['nak_name']} Nakshatra) with Lagna occupants: {h1_occ}."
        )
        paras.append(
            f"Vitality (Sun) & Mind-Fluid Immunity (Moon): Sun in the {engine.h_ord(sun['house'])} house ({sun['rashi']}, {engine._dignity_label(sun['dignity'])}) directly governs heart strength, bone stamina, and eye resilience, "
            f"while Moon in the {engine.h_ord(moon['house'])} house ({moon['rashi']}, {moon['nak_name']}) shapes respiratory balance, bodily fluids, stress recovery, and sleep rhythm."
        )
        paras.append(
            f"6th House of Acute Ailments ({h6_occ}) & 6th Lord {p_l6['name']}: With your 6th lord {p_l6['name']} placed in the {engine.h_ord(p_l6['house'])} house ({engine._dignity_label(p_l6['dignity'])}), "
            f"preventive attention should focus on {hb6.get('health_problems', 'digestive, metabolic, or urinary sensitivity')}."
        )
        paras.append(
            f"8th House Chronic/Longevity & 12th Hospitalization Axis: Your 8th lord {p_l8['name']} sits in the {engine.h_ord(p_l8['house'])} house (8th occupants: {h8_occ}) and your 12th lord {p_l12['name']} sits in the {engine.h_ord(p_l12['house'])} house (12th occupants: {h12_occ}). "
            f"Routine checkups and disciplined rest safeguard against {hb8.get('health_problems', 'chronic strain')} and {hb12.get('health_problems', 'sleep disruption or medical expense')}."
        )

    return delta, paras, rems


def build_wealth_enrichment(engine: Any, ctx: Dict[str, Any]) -> Tuple[int, List[str], List[str]]:
    """Deep Dhan / Wealth, Income, Savings & Assets analysis across 4 languages."""
    lang = engine.lang
    planets = ctx["planets"]
    occ = ctx["house_occupants"]
    hl = ctx["house_lords"]
    l1, l2, l4, l5, l9, l11, l12 = hl[1], hl[2], hl[4], hl[5], hl[9], hl[11], hl[12]
    p_l2, p_l4, p_l9, p_l11, p_l12 = planets[l2], planets[l4], planets[l9], planets[l11], planets[l12]
    jup, ven = planets["Jupiter"], planets["Venus"]

    delta = 0
    if p_l2["house"] in (1, 2, 5, 9, 10, 11) and p_l2["dignity"] in GOOD_DIGNITY:
        delta += 5
    elif p_l2["house"] in DUSTHANA or p_l2["dignity"] == "DEBILITATED":
        delta -= 4
    if p_l11["house"] in (1, 2, 5, 9, 10, 11):
        delta += 4
    elif p_l11["house"] in DUSTHANA:
        delta -= 3

    dhana_links = []
    for wl in {l2, l11}:
        for tl in {l1, l5, l9, hl[10]}:
            if wl != tl and (planets[wl]["house"] == planets[tl]["house"] or any(a["aspecting"] == wl and tl in a["target_planets"] for a in ctx["aspects"])):
                dhana_links.append(f"{engine.p_name(wl)}–{engine.p_name(tl)}")
    dhana_links = list(dict.fromkeys(dhana_links))[:3]

    h2_occ = _house_list_text(engine, occ[2])
    h11_occ = _house_list_text(engine, occ[11])
    h4_occ = _house_list_text(engine, occ[4])
    paras: List[str] = []
    rems: List[str] = []

    if lang == "as":
        paras.append(
            f"২য় ধন স্থান ও সঞ্চয় ({h2_occ}): সঞ্চিত ধন ও পাৰিবাৰিক সম্পত্তিৰ অধিপতি ধনেশ {p_l2['name']} বৰ্তমান {engine.h_ord(p_l2['house'])} ভাবত ({p_l2['rashi']}, {engine._dignity_label(p_l2['dignity'])}) অৱস্থিত। "
            + ("২য় পতিৰ এই শুভ অৱস্থানে স্থায়ী বেংক সঞ্চয়, কথা-বাৰ্তা বা বুদ্ধিৰ দ্বাৰা আয় আৰু পাৰিবাৰিক আৰ্থিক সমৃদ্ধি সূচায়।"
               if p_l2["house"] in (1, 2, 4, 5, 7, 9, 10, 11) else
               "২য় পতি দুস্থানত থকাত হাতত ধন জমা ৰাখিবলৈ বিশেষ আৰ্থিক শৃংখলা, অযথা খৰচ নিয়ন্ত্ৰণ আৰু সুৰক্ষিত বিনিয়োগৰ প্ৰয়োজন হ'ব।")
        )
        paras.append(
            f"১১শ লাভ স্থান ({h11_occ}) ও নিয়মিত উপাৰ্জন: লাভাধিপতি {p_l11['name']} {engine.h_ord(p_l11['house'])} ভাবত ({engine._dignity_label(p_l11['dignity'])}, {p_l11['nak_name']} নক্ষত্ৰত) থকাৰ লগতে বৃহস্পতি {engine.h_ord(jup['house'])} ভাবত আৰু শুক্ৰ {engine.h_ord(ven['house'])} ভাবত অৱস্থিত। "
            f"এই সমন্বয়ে একাধিক উৎসৰ পৰা উপাৰ্জন, ব্যৱসায়িক লাভ আৰু মধ্যবয়সৰ লগে লগে আৰ্থিক ভঁৰাল শক্তিশালী হোৱাৰ সংকেত দিয়ে।"
        )
        paras.append(
            f"ভূমি-বাহন (৪ৰ্থ ভাব: {h4_occ}), ভাগ্য ও ব্যয় বিশ্লেষণ: চতুৰ্থপতি {p_l4['name']} {engine.h_ord(p_l4['house'])} ভাবত আৰু ভাগ্যপতি {p_l9['name']} {engine.h_ord(p_l9['house'])} ভাবত থকাত "
            f"গৃহ, মাটি-বাৰী ও বাহন লাভৰ সম্ভাৱনা স্পষ্ট; আনহাতে দ্বাদশপতি {p_l12['name']} {engine.h_ord(p_l12['house'])} ভাবত থাকি খৰচৰ দিশটো নিয়ন্ত্ৰণ কৰে।"
        )
        if dhana_links:
            paras.append(f"বিশেষ ধন-যোগ সমন্বয়: কুণ্ডলীত ধন/লাভ অধিপতি আৰু কেন্দ্ৰ-ত্ৰিকোণ পতিৰ ({', '.join(dhana_links)}) মাজত শুভ সংযোগ থকাত নিজৰ যোগ্যতা ও সঠিক সময়ত ডাঙৰ আৰ্থিক উন্নতি সম্ভৱ।")
        rems.append("বৃহস্পতিবাৰে হালধী-বুট দান বা বিষ্ণু-লক্ষ্মী স্মৰণ কৰক; ২য়/১১শ ভাবৰ উপাৰ্জন স্থায়ী কৰিবলৈ ঋণ ও হঠকাৰী ব্যয়ৰ পৰা আঁতৰি থাকক।")
    elif lang == "bn":
        paras.append(
            f"২য় ধন ভাব ও সঞ্চয় ({h2_occ}): ধনেশ {p_l2['name']} বর্তমানে {engine.h_ord(p_l2['house'])} ভাবে ({p_l2['rashi']}, {engine._dignity_label(p_l2['dignity'])}) অবস্থান করছেন। "
            + ("ধনপতির এই অনুকূল অবস্থান ব্যাংক সঞ্চয়, পারিবারিক সম্পদ ও বুদ্ধিবৃত্তিক আয়ের স্থায়িত্ব নির্দেশ করে।"
               if p_l2["house"] in (1, 2, 4, 5, 7, 9, 10, 11) else
               "ধনপতি দুঃস্থানে থাকায় অর্থ সঞ্চয়ের ক্ষেত্রে অপ্রয়োজনীয় ব্যয় নিয়ন্ত্রণ ও পরিকল্পিত বিনিয়োগ জরুরি।")
        )
        paras.append(
            f"১১শ লাভ ভাব ({h11_occ}) ও নিয়মিত আয়: লাভপতি {p_l11['name']} {engine.h_ord(p_l11['house'])} ভাবে ({engine._dignity_label(p_l11['dignity'])}) এবং ধনকারক বৃহস্পতি {engine.h_ord(jup['house'])} ও শুক্র {engine.h_ord(ven['house'])} ভাবে থাকায় "
            f"নিয়মিত উপার্জন, পদোন্নতি বা ব্যবসা থেকে একাধিক আয়ের পথ তৈরি হবে।"
        )
        paras.append(
            f"স্থাবর সম্পত্তি ও ব্যয় বিশ্লেষণ: ৪র্থ ভাব ({h4_occ}) ও চতুর্থপতি {p_l4['name']} ({engine.h_ord(p_l4['house'])}) বাড়ি-জমি ও যানবাহন যোগ গঠন করছে, আর ভাগ্যপতি {p_l9['name']} ({engine.h_ord(p_l9['house'])}) ও দ্বাদশপতি {p_l12['name']} ({engine.h_ord(p_l12['house'])}) অর্থের ভারসাম্য নির্ধারণ করছে।"
        )
        if dhana_links:
            paras.append(f"বিশেষ ধন-যোগ সংযোগ: ধন/লাভ ও কেন্দ্র-ত্রিকোণ পতির ({', '.join(dhana_links)}) শুভ সংযোগ জীবনে বড় আর্থিক উন্নতির সুযোগ এনে দেবে।")
        rems.append("প্রতি বৃহস্পতিবার শ্রীহরি ও মহালক্ষ্মীর আরাধনা এবং আয়ের একটি অংশ নিরাপদ স্থায়ী সঞ্চয়ে রাখার অভ্যাস করুন।")
    elif lang == "hi":
        paras.append(
            f"द्वितीय धन भाव एवं संचय ({h2_occ}): धनेश {p_l2['name']} वर्तमान में {engine.h_ord(p_l2['house'])} भाव में ({p_l2['rashi']}, {engine._dignity_label(p_l2['dignity'])}) विराजमान हैं। "
            + ("धनेश की यह स्थिति स्थायी बचत, वाणी-कौशल से धनार्जन और पारिवारिक समृद्धि को पुष्ट करती है।"
               if p_l2["house"] in (1, 2, 4, 5, 7, 9, 10, 11) else
               "धनेश के दुःखस्थान में होने से बचत बनाए रखने हेतु अनावश्यक खर्च पर अंकुश व सुरक्षित निवेश आवश्यक रहेगा।")
        )
        paras.append(
            f"एकादश लाभ भाव ({h11_occ}) एवं आय प्रवाह: लाभेश {p_l11['name']} {engine.h_ord(p_l11['house'])} भाव में ({engine._dignity_label(p_l11['dignity'])}) तथा धनकारक गुरु {engine.h_ord(jup['house'])} व शुक्र {engine.h_ord(ven['house'])} भाव में हैं, जो निरंतर आय व व्यापारिक लाभ का संकेत देते हैं।"
        )
        paras.append(
            f"संपत्ति, भाग्य एवं व्यय संतुलन: चतुर्थ भाव ({h4_occ}) के स्वामी {p_l4['name']} ({engine.h_ord(p_l4['house'])}), भाग्येश {p_l9['name']} ({engine.h_ord(p_l9['house'])}) और व्ययेश {p_l12['name']} ({engine.h_ord(p_l12['house'])}) भूमि-वाहन सुख व खर्च की दिशा तय करते हैं।"
        )
        if dhana_links:
            paras.append(f"विशेष धन-योग: धन/लाभ भाव और केंद्र-त्रिकोण स्वामियों ({', '.join(dhana_links)}) का शुभ संबंध महत्वपूर्ण आर्थिक उन्नति दिलाता है।")
        rems.append("गुरुवार को विष्णु-लक्ष्मी पूजन व केसर-हल्दी तिलक करें तथा आकस्मिक जोखिम भरे निवेश से बचें।")
    else:
        paras.append(
            f"2nd House of Accumulated Wealth ({h2_occ}) & 2nd Lord {p_l2['name']}: Your 2nd lord {p_l2['name']} occupies the {engine.h_ord(p_l2['house'])} house ({p_l2['rashi']}, {engine._dignity_label(p_l2['dignity'])}). "
            + ("This supports durable bank savings, family asset backing, and advisory or speech-led income."
               if p_l2["house"] in (1, 2, 4, 5, 7, 9, 10, 11) else
               "Dusthana placement requires disciplined budgeting to prevent earnings from draining rapidly.")
        )
        paras.append(
            f"11th House of Gains ({h11_occ}) & Income Significators: With 11th lord {p_l11['name']} in the {engine.h_ord(p_l11['house'])} house ({engine._dignity_label(p_l11['dignity'])}), Jupiter in the {engine.h_ord(jup['house'])}, and Venus in the {engine.h_ord(ven['house'])}, steady cash flow and multi-stream gains build progressively."
        )
        paras.append(
            f"Property (4th House: {h4_occ}), Fortune (9th) & Outflow (12th): Your 4th lord {p_l4['name']} in the {engine.h_ord(p_l4['house'])} and 9th lord {p_l9['name']} in the {engine.h_ord(p_l9['house'])} govern real estate and vehicles, balanced against 12th lord {p_l12['name']} in the {engine.h_ord(p_l12['house'])}."
        )
        if dhana_links:
            paras.append(f"Active Wealth Combinations: Supportive linkages between wealth and trine/angular lords ({', '.join(dhana_links)}) unlock milestone prosperity during favorable Dashas.")
        rems.append("Set aside automated long-term savings first, avoid speculative debt, and honor Jupiter/Lakshmi discipline on Thursdays and Fridays.")

    return delta, paras, rems


def build_child_enrichment(engine: Any, ctx: Dict[str, Any]) -> Tuple[int, List[str], List[str]]:
    """Deep 5th House, Putra Karaka Jupiter, Fertility Sign & Progeny analysis."""
    lang = engine.lang
    planets = ctx["planets"]
    occ = ctx["house_occupants"]
    hl = ctx["house_lords"]
    l5, l9 = hl[5], hl[9]
    p_l5, p_l9 = planets[l5], planets[l9]
    jup, moon, rahu, ketu, sat, mars = (
        planets["Jupiter"], planets["Moon"], planets["Rahu"],
        planets["Ketu"], planets["Saturn"], planets["Mars"],
    )

    fifth_sign = (ctx["lagna_sign"] + 4) % 12
    h5_occ = occ[5]
    h5_mal_occ = [c for c in h5_occ if c in NATURAL_MALEFICS]
    h5_ben_occ = [c for c in h5_occ if c in NATURAL_BENEFICS]
    jup_aspects_5 = any(a["aspecting"] == "Jupiter" and a["target_house"] == 5 for a in ctx["aspects"]) or jup["house"] == 5
    ben_aspects_5 = _house_benefic_aspects(ctx, 5)
    mal_aspects_5 = _house_malefic_aspects(ctx, 5)

    delta = 0
    if p_l5["house"] in (1, 4, 5, 7, 9, 10, 11) and p_l5["dignity"] in GOOD_DIGNITY:
        delta += 6
    elif p_l5["house"] in DUSTHANA or p_l5["dignity"] == "DEBILITATED":
        delta -= 6
    if jup["house"] in DUSTHANA or jup["house"] in (rahu["house"], ketu["house"]):
        delta -= 4
    elif jup_aspects_5 or ben_aspects_5:
        delta += 4
    if rahu["house"] == 5 or ketu["house"] == 5 or sat["house"] == 5:
        delta -= 4

    fertility_tag = {
        "as": "ফলপ্ৰসূ (জল/উৰ্বৰ) ৰাশি" if fifth_sign in FRUITFUL_SIGNS else ("অগ্নিতত্ত্ব/মিশ্ৰ ৰাশি" if fifth_sign in BARREN_SIGNS else "মধ্যম-ফলপ্ৰসূ ৰাশি"),
        "bn": "ফলপ্রসূ (উর্বর) রাশি" if fifth_sign in FRUITFUL_SIGNS else ("অগ্নিতত্ত্ব/মিশ্র রাশি" if fifth_sign in BARREN_SIGNS else "মধ্যম-ফলপ্রসূ রাশি"),
        "hi": "फलप्रद (उर्वर) राशि" if fifth_sign in FRUITFUL_SIGNS else ("अग्नि/मिश्रित राशि" if fifth_sign in BARREN_SIGNS else "मध्यम-फलप्रद राशि"),
        "en": "fruitful/watery sign" if fifth_sign in FRUITFUL_SIGNS else ("fiery/moderate-fertility sign" if fifth_sign in BARREN_SIGNS else "balanced-fertility sign"),
    }[lang]

    h5_occ_txt = _house_list_text(engine, h5_occ)
    paras: List[str] = []
    rems: List[str] = []

    if lang == "as":
        paras.append(
            f"৫ম পুত্ৰ/সন্তান স্থান ({engine.r_name(fifth_sign)} — {fertility_tag}): পঞ্চম ভাবত স্থিত গ্ৰহ: {h5_occ_txt}। "
            f"পঞ্চমপতি {p_l5['name']} {engine.h_ord(p_l5['house'])} ভাবত ({p_l5['rashi']}, {engine._dignity_label(p_l5['dignity'])}, {p_l5['nak_name']} নক্ষত্ৰত) অৱস্থিত।"
        )
        paras.append(
            f"সন্তানকাৰক বৃহস্পতি বিচাৰ: পুত্ৰকাৰক গুৰু (বৃহস্পতি) {engine.h_ord(jup['house'])} ভাবত ({jup['rashi']}, {engine._dignity_label(jup['dignity'])}) অৱস্থান কৰিছে। "
            + ("বৃহস্পতি-ৰাহু বা বৃহস্পতি-কেতুৰ সংযোগ থকাত সন্তানৰ ক্ষেত্ৰত কিছু উদ্বেগ বা পলম হ'লেও নৱগ্ৰহ শান্তিৰে শুভ ফল আহে।"
               if jup["house"] in (rahu["house"], ketu["house"]) else
               "৫ম ভাবত বৃহস্পতিৰ শুভ দৃষ্টি বা গুৰু-বল থকাত সন্তান সুখ ও সন্তানৰ বুদ্ধিমত্তা ৰক্ষা হয়।" if jup_aspects_5 else
               "পঞ্চম ভাব আৰু চন্দ্ৰ/নৱমপতিৰ শক্তিয়ে সন্তানৰ শিক্ষা ও ভৱিষ্যত সুন্দৰভাৱে আগবঢ়াই নিব।")
        )
        delay_note = (
            "পঞ্চম ভাব বা পঞ্চমপতিৰ ওপৰত পাপগ্ৰহ (শনি/ৰাহু/কেতু/মংগল) বা দুস্থানৰ প্ৰভাৱ থকাত গৰ্ভধাৰণ বা সন্তান প্ৰাপ্তিত কিছু বিলম্ব, চিকিৎসকৰ পৰামৰ্শ বা অতিৰিক্ত মানসিক যত্নৰ আৱশ্যক হ'ব পাৰে।"
            if (p_l5["house"] in DUSTHANA or h5_mal_occ or mal_aspects_5)
            else "পঞ্চম স্থান তুলনামূলকভাৱে সুৰক্ষিত থকাত সঠিক সময়ত সুস্থ, শিক্ষিত আৰু আজ্ঞাকাৰী সন্তান লাভৰ স্পষ্ট যোগ আছে।"
        )
        paras.append(f"সন্তান প্ৰাপ্তি, স্বভাৱ ও শিক্ষা বিচাৰ: {delay_note} লগতে নৱমপতি {p_l9['name']} ({engine.h_ord(p_l9['house'])}) আৰু চন্দ্ৰ ({engine.h_ord(moon['house'])}) সন্তানৰ সৌভাগ্য ও বংশ-গৌৰৱৰ সহায়ক হ'ব।")
        rems.append("সন্তান-সুখ ও সন্তানৰ উন্নতিৰ বাবে বৃহস্পতিবাৰে হালধীয়া বস্তু দান, সস্তানগোপাল মন্ত্ৰ স্মৰণ আৰু ঘৰুৱা শান্তিপূৰ্ণ পৰিৱেশ বজাই ৰাখক।")
    elif lang == "bn":
        paras.append(
            f"৫ম পুত্র/সন্তান ভাব ({engine.r_name(fifth_sign)} — {fertility_tag}): পঞ্চম ভাবে স্থিত গ্রহ: {h5_occ_txt}। "
            f"পঞ্চমপতি {p_l5['name']} {engine.h_ord(p_l5['house'])} ভাবে ({p_l5['rashi']}, {engine._dignity_label(p_l5['dignity'])}, {p_l5['nak_name']} নক্ষত্রে) অবস্থান করছেন।"
        )
        paras.append(
            f"সন্তানকারক বৃহস্পতি বিশ্লেষণ: পুত্রকারক বৃহস্পতি {engine.h_ord(jup['house'])} ভাবে ({jup['rashi']}, {engine._dignity_label(jup['dignity'])}) আছেন। "
            + ("বৃহস্পতি রাহু/কেতুর সাথে যুক্ত থাকায় সন্তানের ক্ষেত্রে কিছুটা বিলম্ব বা বাড়তি যত্ন প্রয়োজন হতে পারে।"
               if jup["house"] in (rahu["house"], ketu["house"]) else
               "৫ম ভাবে বৃহস্পতির শুভ দৃষ্টি বা সমর্থন সন্তানসুখ ও সন্তানের মেধা সুরক্ষিত রাখে।" if jup_aspects_5 else
               "পঞ্চম ভাব, বৃহস্পতি এবং নবমপতির সমন্বয় সন্তানের সুশিক্ষা ও সাফল্য নির্দেশ করে।")
        )
        delay_note = (
            "৫ম ভাব বা পঞ্চমপতিতে শনি/রাহু/কেতু/মঙ্গল বা দুঃস্থানের প্রভাব থাকায় সন্তান লাভে কিছুটা বিলম্ব বা চিকিৎসা পরামর্শের প্রয়োজন হতে পারে।"
            if (p_l5["house"] in DUSTHANA or h5_mal_occ or mal_aspects_5)
            else "পঞ্চম ভাব অনুকূল থাকায় সময়মতো সুস্থ, বুদ্ধিমান ও সুশিক্ষিত সন্তান লাভের জোরালো যোগ রয়েছে।"
        )
        paras.append(f"সন্তান যোগ ও সন্তানের ভবিষ্যৎ: {delay_note} নবমপতি {p_l9['name']} ({engine.h_ord(p_l9['house'])}) ও চন্দ্র ({engine.h_ord(moon['house'])}) সন্তানের ভাগ্যোদয়ে সহায়ক।")
        rems.append("সন্তানসুখের জন্য বৃহস্পতিবার বিষ্ণু সহস্রনাম বা সন্তানগোপাল স্তোত্র পাঠ ও হলুদ ফল-বস্ত্র দান করুন।")
    elif lang == "hi":
        paras.append(
            f"पंचम संतान भाव ({engine.r_name(fifth_sign)} — {fertility_tag}): पंचम भाव में स्थित ग्रह: {h5_occ_txt}। "
            f"पंचमेश {p_l5['name']} {engine.h_ord(p_l5['house'])} भाव में ({p_l5['rashi']}, {engine._dignity_label(p_l5['dignity'])}, {p_l5['nak_name']} नक्षत्र) स्थित हैं।"
        )
        paras.append(
            f"संतान कारक बृहस्पति विचार: पुत्रकारक गुरु {engine.h_ord(jup['house'])} भाव में ({jup['rashi']}, {engine._dignity_label(jup['dignity'])}) विराजमान हैं। "
            + ("गुरु के साथ राहु/केतु युति होने से संतान सुख में कुछ विलंब या विशेष सावधानी अपेक्षित है।"
               if jup["house"] in (rahu["house"], ketu["house"]) else
               "पंचम भाव पर गुरु की शुभ दृष्टि या बल संतान सुख और संतान की मेधा की रक्षा करता है।" if jup_aspects_5 else
               "पंचम भाव एवं नवमेश का संबंध संतान की उत्तम शिक्षा व संस्कार दर्शाता है।")
        )
        delay_note = (
            "पंचम भाव या पंचमेश पर पापी ग्रहों (शनि/राहु/केतु/मंगल) या दुःखस्थान के प्रभाव से संतान प्राप्ति में कुछ विलंब अथवा चिकित्सकीय परामर्श की आवश्यकता हो सकती है।"
            if (p_l5["house"] in DUSTHANA or h5_mal_occ or mal_aspects_5)
            else "पंचम भाव शुभ प्रभाव में होने से समय पर स्वस्थ, मेधावी एवं आज्ञाकारी संतान सुख की प्रबल संभावना है।"
        )
        paras.append(f"संतान प्राप्ति व शिक्षा फल: {delay_note} नवमेश {p_l9['name']} ({engine.h_ord(p_l9['house'])}) तथा चंद्रमा ({engine.h_ord(moon['house'])}) संतान के भाग्योदय में सहायक हैं।")
        rems.append("गुरुवार को भगवान विष्णु व संतानगोपाल मंत्र का जप तथा पीले वस्त्र/चने की दाल का दान शुभ रहेगा।")
    else:
        paras.append(
            f"5th House of Progeny ({engine.r_name(fifth_sign)} — {fertility_tag}): 5th-house occupants: {h5_occ_txt}. "
            f"Your 5th lord {p_l5['name']} resides in the {engine.h_ord(p_l5['house'])} house ({p_l5['rashi']}, {engine._dignity_label(p_l5['dignity'])}, {p_l5['nak_name']} Nakshatra)."
        )
        paras.append(
            f"Putra Karaka Jupiter Assessment: Jupiter occupies the {engine.h_ord(jup['house'])} house ({jup['rashi']}, {engine._dignity_label(jup['dignity'])}). "
            + ("Conjunction with Rahu or Ketu adds sensitivity around progeny timing or child health, benefiting from classical pacification."
               if jup["house"] in (rahu["house"], ketu["house"]) else
               "Jupiter's blessing on the 5th house strongly shields childbirth, wisdom, and parent-child bonding." if jup_aspects_5 else
               "Together with the 5th lord, Jupiter guides your child's intellect, morals, and academic progress.")
        )
        delay_note = (
            "Malefic or Dusthana pressure on the 5th house/lord can cause initial delay, extra medical care, or emotional anxiety before fulfillment."
            if (p_l5["house"] in DUSTHANA or h5_mal_occ or mal_aspects_5)
            else "With the 5th house relatively shielded from severe affliction, timely childbirth and supportive relationship with intelligent children are favored."
        )
        paras.append(f"Timing, Temperament & Blessings: {delay_note} 9th lord {p_l9['name']} ({engine.h_ord(p_l9['house'])}) and Moon ({engine.h_ord(moon['house'])}) support your children's long-term fortune.")
        rems.append("Offer yellow flowers or chana dal on Thursdays, recite Santana Gopala or Vishnu prayers, and cultivate calm household harmony.")

    return delta, paras, rems


def build_father_enrichment(engine: Any, ctx: Dict[str, Any]) -> Tuple[int, List[str], List[str]]:
    """Deep 9th House, Sun (Pitru Karaka), 10th House & Pitru Dosha calculation."""
    lang = engine.lang
    planets = ctx["planets"]
    occ = ctx["house_occupants"]
    hl = ctx["house_lords"]
    l1, l9, l10 = hl[1], hl[9], hl[10]
    p_l1, p_l9, p_l10 = planets[l1], planets[l9], planets[l10]
    sun, sat, rahu, ketu = planets["Sun"], planets["Saturn"], planets["Rahu"], planets["Ketu"]

    h9_occ = _house_list_text(engine, occ[9])
    pitru_tags = {
        "as": {"rc": "ৰবি+ৰাহু/কেতু", "rs": "ৰবি+শনি", "h9": "৯ম ভাবত ৰাহু/কেতু"},
        "bn": {"rc": "সূর্য+রাহু/কেতু", "rs": "সূর্য+শনি", "h9": "৯ম ভাবে রাহু/কেতু"},
        "hi": {"rc": "सूर्य+राहु/केतु", "rs": "सूर्य+शनि", "h9": "नवम में राहु/केतु"},
        "en": {"rc": "Sun+Rahu/Ketu", "rs": "Sun+Saturn", "h9": "Rahu/Ketu in 9th"},
    }[lang]
    pitru_reasons = []
    if sun["house"] == rahu["house"] or sun["house"] == ketu["house"]:
        pitru_reasons.append(pitru_tags["rc"])
    if sun["house"] == sat["house"]:
        pitru_reasons.append(pitru_tags["rs"])
    if rahu["house"] == 9 or ketu["house"] == 9:
        pitru_reasons.append(pitru_tags["h9"])

    rel_1_9 = ((p_l9["sign"] - p_l1["sign"] + 12) % 12) + 1
    harmonious_bond = rel_1_9 in (1, 3, 4, 5, 7, 9, 10, 11) and not pitru_reasons

    delta = 0
    if sun["dignity"] in GOOD_DIGNITY and sun["house"] not in DUSTHANA:
        delta += 4
    elif sun["house"] in DUSTHANA or sun["dignity"] == "DEBILITATED":
        delta -= 4
    if p_l9["house"] in DUSTHANA or p_l9["dignity"] == "DEBILITATED":
        delta -= 5
    if pitru_reasons:
        delta -= 6

    paras: List[str] = []
    rems: List[str] = []

    if lang == "as":
        paras.append(
            f"৯ম পিতৃ ও ভাগ্য স্থান ({h9_occ}): নৱম ভাবৰ অধিপতি {p_l9['name']} বৰ্তমান {engine.h_ord(p_l9['house'])} ভাবত ({p_l9['rashi']}, {engine._dignity_label(p_l9['dignity'])}, {p_l9['nak_name']} নক্ষত্ৰত) অৱস্থিত। "
            + ("পিতৃপতি শক্তিশালী হোৱাত পিতাৰ দীৰ্ঘায়ু, নৈতিক মাৰ্গদৰ্শন, সন্মান আৰু পৈতৃক সহায়ৰ সুন্দৰ যোগ আছে।"
               if p_l9["house"] not in DUSTHANA and p_l9["dignity"] != "DEBILITATED" else
               "পিতৃপতি দুৰ্বল বা দুস্থানত থকাত পিতাৰ স্বাস্থ্য, কৰ্মচাপ বা পাৰস্পৰিক মতভেদৰ ক্ষেত্ৰত অতিৰিক্ত ধৈৰ্য ও সেৱাৰ আৱশ্যক হ'ব।")
        )
        paras.append(
            f"পিতৃকাৰক সূৰ্য (ৰবি) ও দশম ভাব: পিতাৰ মূল কাৰক ৰবি {engine.h_ord(sun['house'])} ভাবত ({sun['rashi']}, {engine._dignity_label(sun['dignity'])}) আৰু পিতাৰ কৰ্ম-প্ৰতিষ্ঠাৰ লগত জড়িত দশমপতি {p_l10['name']} {engine.h_ord(p_l10['house'])} ভাবত আছে। "
            f"ৰবিৰ অবস্থানে পিতাৰ আত্মসন্মান, চৰকাৰী/সামাজিক প্ৰতিপত্তি আৰু চকু-হৃদযন্ত্ৰৰ স্বাস্থ্যক সূচায়।"
        )
        if pitru_reasons:
            paras.append(
                f"পিতৃ দোষ ও সম্পৰ্ক বিচাৰ ({', '.join(pitru_reasons)}): জন্মকুণ্ডলীত পিতৃকাৰক সূৰ্য বা নৱম স্থানত ছায়া/শনি গ্ৰহৰ প্ৰভাৱ পৰাত পিতাৰ সৈতে মতানৈক্য, পিতাৰ জীৱনত সংগ্ৰাম বা কৰ্তব্যবোধৰ বোজা থাকিব পাৰে। তথাপি বিনয়ী আচৰণ ও শ্ৰদ্ধাৰে সম্পৰ্ক সুস্থিৰ থাকে।"
            )
            rems.append("প্ৰতিদিনে পুৱা তামৰ পাত্ৰৰে সূৰ্যক অৰ্ঘ্য দিয়ক, পিতৃপক্ষত তৰ্পণ ও জ্যেষ্ঠসকলৰ আশীৰ্বাদ গ্ৰহণ কৰক।")
        else:
            paras.append(
                "পিতৃ-সন্তানৰ সম্পৰ্ক ও পৈতৃক আশীৰ্বাদ: "
                + ("লগ্নপতি ও নৱমপতিৰ শুভ সংযোগ থকাত পিতাৰ পৰা আজীৱন নৈতিক সাহস, সুনাম আৰু পৈতৃক সহায় লাভ হ'ব।"
                   if harmonious_bond else
                   "কৰ্মব্যস্ততা বা দূৰৈত থকাৰ বাবে কেতিয়াবা মতপাৰ্থক্য হ'লেও পিতাৰ শুভকামনা ও পৈতৃক সমৰ্থন জীৱনত কামত আহিব।")
            )
            rems.append("দেওবাৰে সূৰ্য-নমস্কাৰ, পিতা-মাতাৰ সেৱা আৰু গুৰুজনৰ প্ৰতি শ্ৰদ্ধা অটুট ৰাখক।")
    elif lang == "bn":
        paras.append(
            f"৯ম পিতৃ ও ভাগ্য ভাব ({h9_occ}): নবমপতি {p_l9['name']} বর্তমানে {engine.h_ord(p_l9['house'])} ভাবে ({p_l9['rashi']}, {engine._dignity_label(p_l9['dignity'])}) অবস্থান করছেন। "
            + ("নবমপতির অনুকূল অবস্থান পিতার দীর্ঘায়ু, স্নেহ, পরামর্শ ও পৈতৃক সহায়তার প্রবল ইঙ্গিত দেয়।"
               if p_l9["house"] not in DUSTHANA and p_l9["dignity"] != "DEBILITATED" else
               "নবমপতি দুঃস্থানে বা দুর্বল থাকায় পিতার স্বাস্থ্য, কর্মসংগ্রাম বা মতভেদের বিষয়ে ধৈর্য ও যত্ন প্রয়োজন।")
        )
        paras.append(
            f"পিতৃকারক সূর্য ও ১০ম ভাব: সূর্য {engine.h_ord(sun['house'])} ভাবে ({sun['rashi']}, {engine._dignity_label(sun['dignity'])}) এবং দশমপতি {p_l10['name']} {engine.h_ord(p_l10['house'])} ভাবে থাকায় পিতার সামাজিক মর্যাদা, দৃঢ় চরিত্র ও স্বাস্থ্য অবস্থা নির্ধারিত হয়।"
        )
        if pitru_reasons:
            paras.append(f"পিতৃ দোষ ও সম্পর্কের বিশ্লেষণ ({', '.join(pitru_reasons)}): সূর্য বা ৯ম ভাবে রাহু/কেতু/শনির প্রভাব থাকায় পিতার সাথে আদর্শগত মতভেদ বা পিতার জীবনে পরিশ্রমের আধিক্য দেখা দিতে পারে।")
            rems.append("প্রতিদিন সকালে সূর্যকে তামার পাত্রে জল অর্পণ করুন এবং পিতৃপুরুষের শ্রাদ্ধ ও বয়োজ্যেষ্ঠদের সেবা করুন।")
        else:
            paras.append("পিতা-সন্তান বন্ধন: " + ("লগ্নপতি ও নবমপতির শুভ অবস্থানে পিতার আশীর্বাদ, নৈতিক শিক্ষা ও পারিবারিক সমর্থন লাভ হবে।" if harmonious_bond else "মাঝে মাঝে মতানৈক্য বা দূরত্ব থাকলেও পিতার স্নেহ ও পৈতৃক সহায়তায় উপকার পাবেন।"))
            rems.append("রবিবার সূর্য প্রণাম ও পিতার প্রতি বিনয়ী সম্মান বজায় রাখুন।")
    elif lang == "hi":
        paras.append(
            f"नवम पितृ एवं भाग्य भाव ({h9_occ}): नवमेश {p_l9['name']} {engine.h_ord(p_l9['house'])} भाव में ({p_l9['rashi']}, {engine._dignity_label(p_l9['dignity'])}) स्थित हैं। "
            + ("नवमेश के मजबूत होने से पिता का सहयोग, संस्कार, दीर्घायु और पैतृक आशीर्वाद प्राप्त होता है।"
               if p_l9["house"] not in DUSTHANA and p_l9["dignity"] != "DEBILITATED" else
               "नवमेश के कमजोर होने से पिता के स्वास्थ्य अथवा वैचारिक मतभेद में अतिरिक्त संयम और सेवा की आवश्यकता रहेगी।")
        )
        paras.append(
            f"पितृ कारक सूर्य एवं कर्म स्थिति: सूर्य {engine.h_ord(sun['house'])} भाव में ({sun['rashi']}, {engine._dignity_label(sun['dignity'])}) तथा दशमेश {p_l10['name']} {engine.h_ord(p_l10['house'])} भाव में हैं, जो पिता के सम्मान, स्वास्थ्य व कार्यक्षेत्र को दर्शाते हैं।"
        )
        if pitru_reasons:
            paras.append(f"पितृ दोष एवं संबंध विश्लेषण ({', '.join(pitru_reasons)}): सूर्य या नवम भाव पर राहु/केतु/शनि का प्रभाव होने से पिता के साथ संवाद में संयम रखने तथा पिता के स्वास्थ्य की देखभाल करने की सलाह दी जाती है।")
            rems.append("प्रातःकाल ताम्र पात्र से सूर्य अर्घ्य दें, पितृपक्ष में तर्पण व बुजुर्गों का सम्मान करें।")
        else:
            paras.append("पिता से संबंध व पैतृक कृपा: " + ("लग्नेश व नवमेश के अनुकूल संबंध से पिता का गहरा सहयोग व पैतृक लाभ मिलता है।" if harmonious_bond else "कार्य या दूरी के कारण कभी-कभी मतभेद होने पर भी पिता का मार्गदर्शन कल्याणकारी रहेगा।"))
            rems.append("रविवार को सूर्य उपासना व पिता की सेवा को प्राथमिकता दें।")
    else:
        paras.append(
            f"9th House of Father & Fortune ({h9_occ}): Your 9th lord {p_l9['name']} occupies the {engine.h_ord(p_l9['house'])} house ({p_l9['rashi']}, {engine._dignity_label(p_l9['dignity'])}). "
            + ("A well-placed 9th lord strengthens paternal support, moral guidance, ancestral blessings, and father's longevity."
               if p_l9["house"] not in DUSTHANA and p_l9["dignity"] != "DEBILITATED" else
               "A challenged 9th lord suggests paying extra care to father's health and practicing patience around differing viewpoints.")
        )
        paras.append(
            f"Pitru Karaka Sun & Paternal Standing: Sun in the {engine.h_ord(sun['house'])} house ({sun['rashi']}, {engine._dignity_label(sun['dignity'])}) alongside 10th lord {p_l10['name']} in the {engine.h_ord(p_l10['house'])} governs your father's authority, willpower, heart/eye vitality, and reputation."
        )
        if pitru_reasons:
            paras.append(f"Pitru Dosha Assessment ({', '.join(pitru_reasons)}): Shadow or Saturnine influence involving Sun or the 9th house points to generational friction, paternal struggle, or physical distance; respectful service brings harmony.")
            rems.append("Offer morning water to the Sun in a copper vessel, honor ancestors respectfully, and speak gently during disagreements.")
        else:
            paras.append("Father-Child Harmony: " + ("Supportive alignment between Lagna lord and 9th lord reinforces mutual respect and ancestral legacy." if harmonious_bond else "Even with occasional ideological contrast, father's silent goodwill and wisdom anchor your progress."))
            rems.append("Recite Aditya Hridaya or Surya mantra on Sundays and prioritize respectful communication with elders.")

    return delta, paras, rems


def build_career_enrichment(engine: Any, ctx: Dict[str, Any]) -> Tuple[int, List[str], List[str]]:
    """Deep 10th House (Karma), 6th (Service) vs 7th/11th (Business), and Field Selection."""
    lang = engine.lang
    planets = ctx["planets"]
    occ = ctx["house_occupants"]
    hl = ctx["house_lords"]
    l6, l7, l10, l11 = hl[6], hl[7], hl[10], hl[11]
    p_l6, p_l7, p_l10, p_l11 = planets[l6], planets[l7], planets[l10], planets[l11]
    sun, sat, merc = planets["Sun"], planets["Saturn"], planets["Mercury"]

    delta = 0
    if p_l10["house"] in (1, 4, 5, 7, 9, 10, 11) and p_l10["dignity"] in GOOD_DIGNITY:
        delta += 5
    elif p_l10["house"] in DUSTHANA:
        delta -= 4

    dom_planet = occ[10][0] if occ[10] else l10
    field_text = CAREER_SIGNIFICANCE[lang].get(dom_planet, CAREER_SIGNIFICANCE[lang][l10])
    h10_occ = _house_list_text(engine, occ[10])

    # Determine job vs business tilt
    job_score = (2 if sun["dignity"] in GOOD_DIGNITY else 0) + (2 if p_l6["house"] in (1, 6, 10, 11) else 0) + (1 if sat["dignity"] in GOOD_DIGNITY else 0)
    biz_score = (2 if p_l7["house"] in (1, 7, 10, 11) else 0) + (2 if merc["dignity"] in GOOD_DIGNITY else 0) + (1 if p_l11["house"] in (1, 2, 10, 11) else 0)

    paras: List[str] = []
    rems: List[str] = []

    if lang == "as":
        mode_note = (
            "চাকৰি (বিশেষকৈ চৰকাৰী/প্ৰশাসনিক বা সংগঠিত প্ৰতিষ্ঠান) অধিক ফলদায়ক; সমান্তৰালকৈ মধ্যবয়সত নিজা উদ্যোগো সম্ভৱ।"
            if job_score > biz_score + 1 else
            "স্বতন্ত্ৰ ব্যৱসায়, পৰামৰ্শ বা নিজৰ দক্ষতা-ভিত্তিক উদ্যোগত অধিক ডাঙৰ সাফল্য ও আৰ্থিক স্বাধীনতা লাভ হ'ব।"
            if biz_score > job_score + 1 else
            "চাকৰি আৰু ব্যৱসায় দুয়োটাতে সম্ভাৱনা আছে — চাকৰিৰে অভিজ্ঞতা ও মূলধন গোটাই লাহে লাহে নিজা ব্যৱসায় বা অংশীদাৰীত্ব কৰাটো সৰ্বোত্তম।"
        )
        paras.append(
            f"১০ম কৰ্ম স্থান ({h10_occ}) ও কৰ্মাধিপতি {p_l10['name']}: দশমপতি {p_l10['name']} {engine.h_ord(p_l10['house'])} ভাবত ({p_l10['rashi']}, {engine._dignity_label(p_l10['dignity'])}, {p_l10['nak_name']} নক্ষত্ৰত) অৱস্থিত। "
            f"আপোনাৰ কৰ্মক্ষেত্ৰৰ মুখ্য দিশ: {field_text}।"
        )
        paras.append(f"চাকৰি বনাম ব্যৱসায় বিচাৰ (৬ষ্ঠ পতি {p_l6['name']}, ৭ম পতি {p_l7['name']} ও শনি/ৰবি): {mode_note}")
        paras.append(
            f"কৰ্মস্থিৰতা ও উন্নতি: কৰ্মকাৰক শনি {engine.h_ord(sat['house'])} ভাবত আৰু বুদ্ধি-বাণিজ্য কাৰক বুধ {engine.h_ord(merc['house'])} ভাবত থকাত ধৈৰ্য, সুনাম আৰু নিয়মীয়া দক্ষতা বৃদ্ধিয়ে উচ্চ পদমৰ্যাদা নিশ্চিত কৰিব।"
        )
        rems.append("শনিবাৰে শ্ৰমজীৱী লোকক সহায় কৰক, কৰ্মস্থলীত সময়ানুৱৰ্তিতা মানি চলক আৰু নিজৰ ক্ষেত্ৰৰ দক্ষতা নিৰন্তৰ আপডেট ৰাখক।")
    elif lang == "bn":
        mode_note = (
            "চাকরি (বিশেষত সরকারি, প্রশাসনিক বা কর্পোরেট সংস্থা) বেশি স্থায়ী সাফল্য দেবে।"
            if job_score > biz_score + 1 else
            "স্বাধীন ব্যবসা, পরামর্শ বা নিজস্ব উদ্যোগ আপনাকে অধিক উন্নতি ও আয় এনে দেবে।"
            if biz_score > job_score + 1 else
            "চাকরি ও ব্যবসা উভয় দিকেই সুযোগ রয়েছে — প্রথমে চাকরির অভিজ্ঞতা নিয়ে ধীরে ধীরে নিজস্ব ব্যবসা শুরু করা শ্রেয়।"
        )
        paras.append(
            f"১০ম কর্ম ভাব ({h10_occ}) ও দশমপতি {p_l10['name']}: কর্মপতি {p_l10['name']} {engine.h_ord(p_l10['house'])} ভাবে ({p_l10['rashi']}, {engine._dignity_label(p_l10['dignity'])}) আছেন। "
            f"উপযুক্ত পেশার ক্ষেত্র: {field_text}।"
        )
        paras.append(f"চাকরি বনাম ব্যবসা বিশ্লেষণ: {mode_note}")
        paras.append(f"পেশাগত স্থায়িত্ব: কর্মকারক শনি {engine.h_ord(sat['house'])} ও বুধ {engine.h_ord(merc['house'])} ভাবে থাকায় ধারাবাহিক পরিশ্রম ও শৃঙ্খলাই মধ্যবয়সে উচ্চ সাফল্য নিশ্চিত করবে।")
        rems.append("প্রতি শনিবার অসহায় পরিশ্রমী মানুষকে সাহায্য করুন এবং কর্মক্ষেত্রে স্পষ্ট পেশাদারি বজায় রাখুন।")
    elif lang == "hi":
        mode_note = (
            "नौकरी (विशेषकर प्रशासनिक, सरकारी या बड़े संस्थानों में) अधिक स्थिर व लाभकारी सिद्ध होगी।"
            if job_score > biz_score + 1 else
            "स्वतंत्र व्यापार, परामर्श या स्वयं का उद्यम आपको अधिक उन्नति और आर्थिक स्वतंत्रता देगा।"
            if biz_score > job_score + 1 else
            "नौकरी और व्यवसाय दोनों के योग हैं — प्रारंभिक अनुभव के बाद अपना कार्य शुरू करना श्रेष्ठ रहेगा।"
        )
        paras.append(
            f"दशम कर्म भाव ({h10_occ}) एवं दशमेश {p_l10['name']}: कर्मेश {p_l10['name']} {engine.h_ord(p_l10['house'])} भाव में ({p_l10['rashi']}, {engine._dignity_label(p_l10['dignity'])}) स्थित हैं। "
            f"अनुकूल कार्यक्षेत्र: {field_text}।"
        )
        paras.append(f"नौकरी बनाम व्यापार विश्लेषण: {mode_note}")
        paras.append(f"प्रगति व प्रतिष्ठा: कर्म कारक शनि {engine.h_ord(sat['house'])} तथा बुध {engine.h_ord(merc['house'])} भाव में होने से धैर्य, परिश्रम और कौशल विकास द्वारा उच्च पद प्राप्त होता है।")
        rems.append("शनिवार को श्रमजीवियों का सम्मान व सहायता करें और कार्यक्षेत्र में अनुशासन बनाए रखें।")
    else:
        mode_note = (
            "Structured employment, government service, or institutional leadership fits strongest."
            if job_score > biz_score + 1 else
            "Independent business, entrepreneurship, or specialist consultancy offers superior upside."
            if biz_score > job_score + 1 else
            "Both career service and independent business are viable — building expertise in a role before scaling your own venture works best."
        )
        paras.append(
            f"10th House of Career ({h10_occ}) & 10th Lord {p_l10['name']}: Located in the {engine.h_ord(p_l10['house'])} house ({p_l10['rashi']}, {engine._dignity_label(p_l10['dignity'])}), your strongest professional alignment lies in {field_text}."
        )
        paras.append(f"Service vs Business Profile (6th Lord {p_l6['name']}, 7th Lord {p_l7['name']}, Sun & Mercury): {mode_note}")
        paras.append(f"Promotion & Longevity: With Karma Karaka Saturn in the {engine.h_ord(sat['house'])} house and Mercury in the {engine.h_ord(merc['house'])}, disciplined skill mastery brings durable recognition.")
        rems.append("Maintain strict punctuality, assist working-class teams humbly on Saturdays, and keep upgrading domain credentials.")

    return delta, paras, rems


def build_accident_enrichment(engine: Any, ctx: Dict[str, Any]) -> Tuple[int, List[str], List[str]]:
    """Deep 8th House, 4th/Vehicle, Mars/Rahu/Saturn Injury & Safety calculation."""
    lang = engine.lang
    planets = ctx["planets"]
    occ = ctx["house_occupants"]
    hl = ctx["house_lords"]
    l1, l4, l8 = hl[1], hl[4], hl[8]
    p_l1, p_l4, p_l8 = planets[l1], planets[l4], planets[l8]
    mars, sat, rahu, ketu, jup = planets["Mars"], planets["Saturn"], planets["Rahu"], planets["Ketu"], planets["Jupiter"]

    risk_tags = {
        "as": {
            "mars": "সংবেদনশীল স্থানত মংগল",
            "ang": "মংগল+ৰাহু/কেতু (অংগাৰক যোগ)",
            "ms": "মংগল+শনি আঘাত-যোগ",
            "h48": "৪ৰ্থ/৮ম ভাবত পাপগ্ৰহৰ চাপ",
            "tik": "তীক্ষ্ণ নক্ষত্ৰজনিত খৰখেদা",
        },
        "bn": {
            "mars": "সংবেদনশীল স্থানে মঙ্গল",
            "ang": "মঙ্গল+রাহু/কেতু (অঙ্গারক যোগ)",
            "ms": "মঙ্গল+শনি আঘাত-যোগ",
            "h48": "৪র্থ/৮ম ভাবে পাপগ্রহের চাপ",
            "tik": "তীক্ষ্ণ নক্ষত্রজনিত তাড়াহুড়ো",
        },
        "hi": {
            "mars": "संवेदनशील भाव में मंगल",
            "ang": "मंगल+राहु/केतु (अंगारक योग)",
            "ms": "मंगल+शनि चोट-योग",
            "h48": "चतुर्थ/अष्टम में पापी ग्रह प्रभाव",
            "tik": "तीक्ष्ण नक्षत्रजनित जल्दबाजी",
        },
        "en": {
            "mars": "Mars in sensitive house",
            "ang": "Mars+Rahu/Ketu (Angaraka)",
            "ms": "Mars+Saturn fracture/impact yoga",
            "h48": "4th/8th malefic vehicle/sudden alert",
            "tik": "Tikshna mental haste",
        },
    }[lang]
    risk_factors = []
    delta = 0
    if mars["house"] in (1, 4, 8, 12):
        risk_factors.append(risk_tags["mars"])
        delta -= 4
    if mars["house"] in (rahu["house"], ketu["house"]):
        risk_factors.append(risk_tags["ang"])
        delta -= 5
    if mars["house"] == sat["house"]:
        risk_factors.append(risk_tags["ms"])
        delta -= 5
    if rahu["house"] in (4, 8) or sat["house"] in (4, 8):
        risk_factors.append(risk_tags["h48"])
        delta -= 3
    if p_l1["is_tikshna"] or planets["Moon"]["is_tikshna"]:
        risk_factors.append(risk_tags["tik"])
        delta -= 3

    jup_shield = jup["dignity"] in GOOD_DIGNITY and (
        any(a["aspecting"] == "Jupiter" and a["target_house"] in (1, 4, 8) for a in ctx["aspects"]) or jup["house"] in (1, 5, 9)
    )
    if jup_shield:
        delta += 5

    h8_occ = _house_list_text(engine, occ[8])
    h4_occ = _house_list_text(engine, occ[4])
    paras: List[str] = []
    rems: List[str] = []

    if lang == "as":
        paras.append(
            f"৮ম আয়ুস-দুৰ্ঘটনা স্থান ({h8_occ}) ও অষ্টমপতি {p_l8['name']}: আকস্মিক সংকট, আঘাত ও অস্ত্ৰোপচাৰৰ বিচাৰ অষ্টমপতি {p_l8['name']} ({engine.h_ord(p_l8['house'])}, {engine._dignity_label(p_l8['dignity'])}) আৰু মংগল ({engine.h_ord(mars['house'])})ৰ পৰা কৰা হয়। "
            + (f"কুণ্ডলীত {', '.join(risk_factors)} থকাৰ বাবে দ্ৰুত গতিত বাহন চলোৱা, জুই-বিদ্যুৎ, ধাৰাল অস্ত্ৰ আৰু উচ্চ স্থানৰ পৰা সজাগ থকাটো অতি প্ৰয়োজনীয়।"
               if risk_factors else
               "ডাঙৰ আকস্মিক দুৰ্ঘটনাৰ তীব্ৰ দোষ নাথাকিলেও খৰখেদা আৰু মনৰ অস্থিৰতা এৰাই চলাটো সদায় শ্ৰেয়।")
        )
        paras.append(
            f"৪ৰ্থ বাহন-যাত্ৰা সুৰক্ষা ({h4_occ}, চতুৰ্থপতি {p_l4['name']} — {engine.h_ord(p_l4['house'])} ভাবত) ও দৈৱিক সুৰক্ষা: "
            + ("লগ্ন/কেন্দ্ৰ/ত্ৰিকোণত বৃহস্পতিৰ শুভ প্ৰভাৱ থকাত বিপদত দৈৱিক সুৰক্ষা কৱচ পোৱা যায়।" if jup_shield else "মংগল, শনি বা ৰাহুৰ দশা-অন্তৰ্দশাত ৰাস্তাত সাৱধানতা, চিট-বেল্ট/হেলমেট আৰু শান্ত মেজাজ বজাই ৰাখিব।")
        )
        rems.append("মঙলবাৰে হনুমান চালিচা পাঠ, মহামৃত্যুঞ্জয় মন্ত্ৰ জপ আৰু যাত্ৰাৰ সময়ত খৰখেদা পৰিহাৰ কৰক।")
    elif lang == "bn":
        paras.append(
            f"৮ম আয়ু-দুর্ঘটনা ভাব ({h8_occ}) ও অষ্টমপতি {p_l8['name']}: আকস্মিক আঘাত, অস্ত্রোপচার ও যানবাহন সুরক্ষা অষ্টমপতি {p_l8['name']} ({engine.h_ord(p_l8['house'])}, {engine._dignity_label(p_l8['dignity'])}) ও মঙ্গল ({engine.h_ord(mars['house'])}) থেকে বিচার করা হয়। "
            + (f"কুণ্ডলীতে {', '.join(risk_factors)} থাকায় দ্রুতগতিতে গাড়ি চালানো, আগুন, বিদ্যুৎ ও অসাবধানতা এড়িয়ে চলুন।"
               if risk_factors else
               "তীব্র দুর্ঘটনার প্রবল যোগ না থাকলেও অস্থিরতা ও তাড়াহুড়ো নিয়ন্ত্রণ করা সর্বদা মঙ্গলজনক।")
        )
        paras.append(
            f"যানবাহন নিরাপত্তা (৪র্থ ভাব: {h4_occ}, চতুর্থপতি {p_l4['name']} — {engine.h_ord(p_l4['house'])} ভাবে) ও রক্ষাকবচ: "
            + ("বৃহস্পতির শুভ দৃষ্টি বা অবস্থান বিপদকালে দৈব সুরক্ষা প্রদান করে।" if jup_shield else "মঙ্গল, রাহু ও শনির দশায় ভ্রমণে সতর্কতা ও হেলমেট/সিটবেল্ট অবশ্যই ব্যবহার করুন।")
        )
        rems.append("মঙ্গলবার হনুমান চালিশা পাঠ, মহামৃত্যুঞ্জয় জপ এবং ভ্রমণের পূর্বে শান্ত মনে বের হন।")
    elif lang == "hi":
        paras.append(
            f"अष्टम आकस्मिक संकट भाव ({h8_occ}) व अष्टमेश {p_l8['name']}: चोट, शल्यक्रिया एवं वाहन सुरक्षा अष्टमेश {p_l8['name']} ({engine.h_ord(p_l8['house'])}) व मंगल ({engine.h_ord(mars['house'])}) पर निर्भर है। "
            + (f"कुण्डली में {', '.join(risk_factors)} होने के कारण तेज़ वाहन चलाने, अग्नि-विद्युत तथा जल्दबाजी से विशेष सावधानी रखें।"
               if risk_factors else
               "गंभीर दुर्घटना के तीव्र दोष नहीं हैं, फिर भी वाहन चलाते समय धैर्य एवं सतर्कता रखना सदैव हितकारी है।")
        )
        paras.append(
            f"वाहन एवं यात्रा सुरक्षा (चतुर्थ भाव: {h4_occ}, चतुर्थेश {p_l4['name']} — {engine.h_ord(p_l4['house'])} भाव में): "
            + ("बृहस्पति का शुभ प्रभाव संकट के समय दैवीय रक्षा कवच प्रदान करता है।" if jup_shield else "मंगल, राहु या शनि की दशा में सड़क सुरक्षा व क्रोध नियंत्रण का विशेष ध्यान रखें।")
        )
        rems.append("मंगलवार को हनुमान चालीसा व महामृत्युंजय मंत्र का जप करें तथा वाहन गति संयमित रखें।")
    else:
        paras.append(
            f"8th House Risk Assessment ({h8_occ}) & 8th Lord {p_l8['name']}: Sudden injuries, falls, or surgical precautions stem from 8th lord {p_l8['name']} ({engine.h_ord(p_l8['house'])}, {engine._dignity_label(p_l8['dignity'])}) and Mars ({engine.h_ord(mars['house'])}). "
            + (f"Active triggers ({', '.join(risk_factors)}) advise extra caution around high-speed driving, fire, sharp tools, and impulsive heat."
               if risk_factors else
               "No severe structural accident yoga dominates, though avoiding haste during heated periods remains essential.")
        )
        paras.append(
            f"Vehicle & Travel Safety (4th House: {h4_occ}, 4th Lord {p_l4['name']} in {engine.h_ord(p_l4['house'])}): "
            + ("Benefic Jupiter alignment provides strong divine protection during crises." if jup_shield else "Observe strict seat-belt/helmet discipline during Mars, Rahu, or Saturn sub-periods.")
        )
        rems.append("Recite Hanuman Chalisa or Maha Mrityunjaya mantra regularly and never drive in anger or fatigue.")

    return delta, paras, rems


def build_love_preamble(engine: Any, ctx: Dict[str, Any]) -> List[str]:
    """Focus Love domain FIRST on 5th, 7th, 11th, Venus & Moon love chemistry (never career filler)."""
    lang = engine.lang
    planets = ctx["planets"]
    l5, l7 = ctx["l5_lord"], ctx["l7_lord"]
    p_l5, p_l7 = planets[l5], planets[l7]
    ven, moon, mars = planets["Venus"], planets["Moon"], planets["Mars"]
    occ5 = _house_list_text(engine, ctx["house_occupants"][5])

    if lang == "as":
        return [
            f"প্ৰেম, আকৰ্ষণ ও মানসিক বান্ধোন বিচাৰ (৫ম পতি {p_l5['name']}, শুক্ৰ ও চন্দ্ৰ): ৰোমাঞ্চৰ কাৰক ৫ম ভাবত স্থিত গ্ৰহ: {occ5} আৰু পঞ্চমপতি {p_l5['name']} {engine.h_ord(p_l5['house'])} ভাবত ({engine._dignity_label(p_l5['dignity'])}) অৱস্থিত। "
            f"প্ৰেম-সৌন্দৰ্যৰ কাৰক শুক্ৰ {engine.h_ord(ven['house'])} ভাবত ({ven['rashi']}, {engine._dignity_label(ven['dignity'])}) আৰু হৃদয়-মনৰ কাৰক চন্দ্ৰ {engine.h_ord(moon['house'])} ভাবত থকাত আৱেগিক গভীৰতা ও আকৰ্ষণৰ স্বভাৱ গঢ় লয়; ৭ম পতি {p_l7['name']} ({engine.h_ord(p_l7['house'])}) লগত সংযোগ হ'লে প্ৰেম বিবাহলৈ পৰিণত হয়।"
        ]
    if lang == "bn":
        return [
            f"প্রেম ও মানসিক আকর্ষণ বিশ্লেষণ (৫ম পতি {p_l5['name']}, শুক্র ও চন্দ্র): প্রণয়ের ৫ম ভাবে স্থিত গ্রহ: {occ5} এবং পঞ্চমপতি {p_l5['name']} {engine.h_ord(p_l5['house'])} ভাবে ({engine._dignity_label(p_l5['dignity'])}) অবস্থান করছেন। "
            f"প্রেমকারক শুক্র {engine.h_ord(ven['house'])} ভাবে ({ven['rashi']}, {engine._dignity_label(ven['dignity'])}) ও চন্দ্র {engine.h_ord(moon['house'])} ভাবে থেকে ভালোবাসার গভীরতা এবং ৭ম পতি {p_l7['name']} ({engine.h_ord(p_l7['house'])})-এর সংযোগে প্রেম-বিবাহের সম্ভাবনা নির্ধারণ করে।"
        ]
    if lang == "hi":
        return [
            f"प्रेम एवं भावनात्मक आकर्षण विश्लेषण (पंचमेश {p_l5['name']}, शुक्र एवं चंद्र): प्रेम के पंचम भाव में ग्रह: {occ5} तथा पंचमेश {p_l5['name']} {engine.h_ord(p_l5['house'])} भाव में ({engine._dignity_label(p_l5['dignity'])}) स्थित हैं। "
            f"प्रेम कारक शुक्र {engine.h_ord(ven['house'])} भाव में ({ven['rashi']}, {engine._dignity_label(ven['dignity'])}) व चंद्रमा {engine.h_ord(moon['house'])} भाव में प्रेम की गहराई और सप्तमेश {p_l7['name']} से संबंध होने पर प्रेम-विवाह की संभावना को तय करते हैं।"
        ]
    return [
        f"Romance & Emotional Chemistry Overview (5th Lord {p_l5['name']}, Venus & Moon): Your 5th house of romance hosts {occ5} while 5th lord {p_l5['name']} sits in the {engine.h_ord(p_l5['house'])} house ({engine._dignity_label(p_l5['dignity'])}). "
        f"Love karaka Venus in the {engine.h_ord(ven['house'])} house ({ven['rashi']}, {engine._dignity_label(ven['dignity'])}) and Moon in the {engine.h_ord(moon['house'])} house define romantic expression, while links with 7th lord {p_l7['name']} ({engine.h_ord(p_l7['house'])}) determine love-marriage conversion."
    ]


def build_marriage_d9_enrichment(engine: Any, ctx: Dict[str, Any]) -> List[str]:
    """Add Navamsa (D9), 2nd (Family) & 4th (Domestic Peace) synthesis to Marriage domain."""
    lang = engine.lang
    planets = ctx["planets"]
    l7 = ctx["l7_lord"]
    p_l7, ven, jup = planets[l7], planets["Venus"], planets["Jupiter"]

    # Exact Navamsa (D9) signs
    asc_abs = ctx["lagna_sign"] * 30.0 + ctx["lagna_deg"]
    d9_lagna_sign = _d9_sign(asc_abs)
    d9_l7_sign = _d9_sign(p_l7["lon"])
    d9_ven_sign = _d9_sign(ven["lon"])
    d9_jup_sign = _d9_sign(jup["lon"])

    if lang == "as":
        return [
            f"নৱাংশ (D9) কুণ্ডলী ও বিবাহৰ স্থায়িত্ব বিচাৰ: নৱাংশ লগ্ন {engine.r_name(d9_lagna_sign)}, নৱাংশত সপ্তমপতি {p_l7['name']} ({engine.r_name(d9_l7_sign)}), শুক্ৰ ({engine.r_name(d9_ven_sign)}) আৰু বৃহস্পতি ({engine.r_name(d9_jup_sign)}) ৰাশিত অৱস্থিত। "
            f"২য় কুটুম্ব স্থান ({_house_list_text(engine, ctx['house_occupants'][2])}) আৰু ৪ৰ্থ গৃহসুখ স্থান ({_house_list_text(engine, ctx['house_occupants'][4])}) সমন্বয়ে পাৰিবাৰিক সামঞ্জস্য ও দাম্পত্য জীৱনৰ দীৰ্ঘস্থায়িত্ব নিৰ্ণয় কৰে।"
        ]
    if lang == "bn":
        return [
            f"নবাংশ (D9) কুণ্ডলী ও দাম্পত্য স্থায়িত্ব: আপনার নবাংশ লগ্ন {engine.r_name(d9_lagna_sign)}, এবং নবাংশে সপ্তমপতি {p_l7['name']} ({engine.r_name(d9_l7_sign)}), শুক্র ({engine.r_name(d9_ven_sign)}) ও বৃহস্পতি ({engine.r_name(d9_jup_sign)}) রাশিতে অবস্থান করছে। "
            f"২য় কুটুম্ব ভাব ({_house_list_text(engine, ctx['house_occupants'][2])}) ও ৪র্থ গৃহসুখ ভাব ({_house_list_text(engine, ctx['house_occupants'][4])}) বিবাহ-পরবর্তী পারিবারিক সুখ নির্ধারণ করে।"
        ]
    if lang == "hi":
        return [
            f"नवांश (D9) कुण्डली एवं विवाह स्थायित्व: आपका नवांश लग्न {engine.r_name(d9_lagna_sign)} है तथा नवांश में सप्तमेश {p_l7['name']} ({engine.r_name(d9_l7_sign)}), शुक्र ({engine.r_name(d9_ven_sign)}) व गुरु ({engine.r_name(d9_jup_sign)}) राशि में हैं। "
            f"द्वितीय कुटुम्ब भाव ({_house_list_text(engine, ctx['house_occupants'][2])}) व चतुर्थ गृहसुख भाव ({_house_list_text(engine, ctx['house_occupants'][4])}) वैवाहिक सामंजस्य को दर्शाते हैं।"
        ]
    return [
        f"Navamsa (D9) Marriage Strength & Family Harmony: Your D9 Navamsa ascendant falls in {engine.r_name(d9_lagna_sign)}, with 7th lord {p_l7['name']} in {engine.r_name(d9_l7_sign)}, Venus in {engine.r_name(d9_ven_sign)}, and Jupiter in {engine.r_name(d9_jup_sign)} in D9. "
        f"Combined with the 2nd house of family ({_house_list_text(engine, ctx['house_occupants'][2])}) and 4th house of domestic peace ({_house_list_text(engine, ctx['house_occupants'][4])}), this defines post-marriage stability."
    ]
