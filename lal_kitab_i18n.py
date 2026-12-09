"""
ধ্ৰুৱতৰা AI - Lal Kitab i18n Module
Multi-language support for Lal Kitab features.
Supports: Assamese (as), Bengali (bn), Hindi (hi), English (en)
"""

# ═══════════════════════════════════════════
#  PLANET NAMES - Lal Kitab style
# ═══════════════════════════════════════════

PLANET_NAMES_LK = {
    'Sun': {
        'as': 'সূৰ্য', 'bn': 'সূর্য', 'hi': 'सूर्य', 'en': 'Sun'
    },
    'Moon': {
        'as': 'চন্দ্ৰ', 'bn': 'চন্দ্র', 'hi': 'चंद्र', 'en': 'Moon'
    },
    'Mars': {
        'as': 'মংগল', 'bn': 'মঙ্গল', 'hi': 'मंगल', 'en': 'Mars'
    },
    'Mercury': {
        'as': 'বুধ', 'bn': 'বুধ', 'hi': 'बुध', 'en': 'Mercury'
    },
    'Jupiter': {
        'as': 'বৃহস্পতি', 'bn': 'বৃহস্পতি', 'hi': 'बृहस्पति', 'en': 'Jupiter'
    },
    'Venus': {
        'as': 'শুক্ৰ', 'bn': 'শুক্র', 'hi': 'शुक्र', 'en': 'Venus'
    },
    'Saturn': {
        'as': 'শনি', 'bn': 'শনি', 'hi': 'शनि', 'en': 'Saturn'
    },
    'Rahu': {
        'as': 'ৰাহু', 'bn': 'রাহু', 'hi': 'राहु', 'en': 'Rahu'
    },
    'Ketu': {
        'as': 'কেতু', 'bn': 'কেতু', 'hi': 'केतु', 'en': 'Ketu'
    },
}

# ═══════════════════════════════════════════
#  RASHI NAMES
# ═══════════════════════════════════════════

RASHI_NAMES_LK = {
    'as': ['মেষ', 'বৃষ', 'মিথুন', 'কৰ্কট', 'সিংহ', 'কন্যা', 'তুলা', 'বৃশ্চিক', 'ধনু', 'মকৰ', 'কুম্ভ', 'মীন'],
    'bn': ['মেষ', 'বৃষ', 'মিথুন', 'কর্কট', 'সিংহ', 'কন্যা', 'তুলা', 'বৃশ্চিক', 'ধনু', 'মকর', 'কুম্ভ', 'মীন'],
    'hi': ['मेष', 'वृष', 'मिथुन', 'कर्क', 'सिंह', 'कन्या', 'तुला', 'वृश्चिक', 'धनु', 'मकर', 'कुंभ', 'मीन'],
    'en': ['Aries', 'Taurus', 'Gemini', 'Cancer', 'Leo', 'Virgo', 'Libra', 'Scorpio', 'Sagittarius', 'Capricorn', 'Aquarius', 'Pisces'],
}

# ═══════════════════════════════════════════
#  LAL KITAB UI STRINGS
# ═══════════════════════════════════════════

LK_TRANSLATIONS = {
    # Page titles
    'lk_title': {
        'as': 'লাল কিতাব জ্যোতিষ',
        'bn': 'লাল কিতাব জ্যোতিষ',
        'hi': 'लाल किताब ज्योतिष',
        'en': 'Lal Kitab Astrology'
    },
    'lk_subtitle': {
        'as': 'লাল কিতাব (ৰঙা কিতাপ) পদ্ধতিৰে জ্যোতিষ গণনা',
        'bn': 'লাল কিতাব (লাল বই) পদ্ধতিতে জ্যোতিষ গণনা',
        'hi': 'लाल किताब (लाल पुस्तक) पद्धति से ज्योतिष गणना',
        'en': 'Astrology calculations using the Lal Kitab (Red Book) system'
    },
    'lk_birth_details': {
        'as': 'জন্মৰ বিৱৰণ',
        'bn': 'জন্মের বিবরণ',
        'hi': 'जन्म विवरण',
        'en': 'Birth Details'
    },
    'lk_enter_birth_details': {
        'as': 'লাল কিতাব কুণ্ডলীৰ বাবে আপোনাৰ জন্মৰ বিৱৰণ দিয়ক',
        'bn': 'লাল কিতাব কুণ্ডলীর জন্য আপনার জন্মের বিবরণ দিন',
        'hi': 'लाल किताब कुंडली के लिए अपना जन्म विवरण दें',
        'en': 'Enter your birth details for Lal Kitab Kundli'
    },
    
    # Form fields
    'lk_name': {
        'as': 'নাম',
        'bn': 'নাম',
        'hi': 'नाम',
        'en': 'Name'
    },
    'lk_dob': {
        'as': 'জন্ম তাৰিখ',
        'bn': 'জন্ম তারিখ',
        'hi': 'जन्म तिथि',
        'en': 'Date of Birth'
    },
    'lk_tob': {
        'as': 'জন্ম সময়',
        'bn': 'জন্ম সময়',
        'hi': 'जन्म समय',
        'en': 'Time of Birth'
    },
    'lk_place': {
        'as': 'জন্ম স্থান',
        'bn': 'জন্ম স্থান',
        'hi': 'जन्म स्थान',
        'en': 'Birth Place'
    },
    'lk_gender': {
        'as': 'লিংগ',
        'bn': 'লিঙ্গ',
        'hi': 'लिंग',
        'en': 'Gender'
    },
    'lk_male': {
        'as': 'পুৰুষ',
        'bn': 'পুরুষ',
        'hi': 'पुरुष',
        'en': 'Male'
    },
    'lk_female': {
        'as': 'মহিলা',
        'bn': 'মহিলা',
        'hi': 'महिला',
        'en': 'Female'
    },
    'lk_generate': {
        'as': 'লাল কিতাব কুণ্ডলী প্ৰস্তুত কৰক',
        'bn': 'লাল কিতাব কুণ্ডলী প্রস্তুত করুন',
        'hi': 'लाल किताब कुंडली तैयार करें',
        'en': 'Generate Lal Kitab Kundli'
    },
    
    # Section headers
    'lk_teewa': {
        'as': 'টীৱা (মূল কুণ্ডলী)',
        'bn': 'টীওয়া (মূল কুণ্ডলী)',
        'hi': 'टीवा (मूल कुंडली)',
        'en': 'Teewa (Base Kundli)'
    },
    'lk_teewa_desc': {
        'as': 'লাল কিতাবত প্ৰথম ঘৰ সদায় মেষ ৰাশি ধৰি কুণ্ডলী প্ৰস্তুত কৰা হয়।',
        'bn': 'লাল কিতাবে প্রথম ঘর সর্বদা মেষ রাশি ধরে কুণ্ডলী প্রস্তুত করা হয়।',
        'hi': 'लाल किताब में पहला घर हमेशा मेष राशि मानकर कुंडली तैयार की जाती है।',
        'en': 'In Lal Kitab, the 1st house is always considered Aries (Mesh) for chart preparation.'
    },
    'lk_varshphal': {
        'as': 'বৰ্ষফল (বাৰ্ষিক কুণ্ডলী)',
        'bn': 'বর্ষফল (বার্ষিক কুণ্ডলী)',
        'hi': 'वर्षफल (वार्षिक कुंडली)',
        'en': 'Varshphal (Annual Chart)'
    },
    'lk_varshphal_desc': {
        'as': 'বয়সৰ হিচাপত গ্ৰহবোৰৰ ঘৰ পৰিৱৰ্তন কৰি বছেৰেকীয়া কুণ্ডলী প্ৰস্তুত কৰা হয়।',
        'bn': 'বয়সের হিসাবে গ্রহগুলির ঘর পরিবর্তন করে বার্ষিক কুণ্ডলী প্রস্তুত করা হয়।',
        'hi': 'आयु के अनुसार ग्रहों के घर बदलकर वार्षिक कुंडली तैयार की जाती है।',
        'en': 'Annual chart is prepared by changing planetary houses based on age.'
    },
    'lk_chart_type': {
        'as': 'কুণ্ডলীৰ প্ৰকাৰ',
        'bn': 'কুণ্ডলীর প্রকার',
        'hi': 'कुंडली का प्रकार',
        'en': 'Chart Type'
    },
    'lk_grah_avastha': {
        'as': 'গ্ৰহ অৱস্থা',
        'bn': 'গ্রহ অবস্থা',
        'hi': 'ग्रह अवस्था',
        'en': 'Planet State'
    },
    'lk_grah_avastha_desc': {
        'as': 'গ্ৰহবোৰ "শোৱা হোৱা" (সুপ্ত) নে "জাগা হোৱা" (জাগ্ৰত) অৱস্থাত আছে তাৰ গণনা।',
        'bn': 'গ্রহগুলি "শোয়া হুয়া" (সুপ্ত) না "জাগা হুয়া" (জাগ্রত) অবস্থায় আছে তার গণনা।',
        'hi': 'ग्रह "सोया हुआ" (सुप्त) या "जागा हुआ" (जाग्रत) अवस्था में हैं, इसकी गणना।',
        'en': 'Calculation of whether planets are "Sleeping" or "Awakened".'
    },
    'lk_drishti': {
        'as': 'লাল কিতাব দৃষ্টি',
        'bn': 'লাল কিতাব দৃষ্টি',
        'hi': 'लाल किताब दृष्टि',
        'en': 'Lal Kitab Drishti'
    },
    'lk_drishti_desc': {
        'as': 'লাল কিতাবৰ নিজস্ব দৃষ্টি পদ্ধতি (১০০%, ৫০%, টক্কৰ, ধোখা)।',
        'bn': 'লাল কিতাবের নিজস্ব দৃষ্টি পদ্ধতি (১০০%, ৫০%, টক্কর, ধোখা)।',
        'hi': 'लाल किताब की अपनी दृष्टि प्रणाली (100%, 50%, टक्कर, धोखा)।',
        'en': "Lal Kitab's own aspect system (100%, 50%, Takkar, Dhokha)."
    },
    'lk_rin': {
        'as': 'ঋণ',
        'bn': 'ঋণ',
        'hi': 'ऋण',
        'en': 'Debts (Rin)'
    },
    'lk_rin_desc': {
        'as': 'কুণ্ডলীত পিতৃ ঋণ, মাতৃ ঋণ বা অন্যান্য ঋণ আছে নেকি তাৰ গণনা।',
        'bn': 'কুণ্ডলীতে পিতৃ ঋণ, মাতৃ ঋণ বা অন্যান্য ঋণ আছে কিনা তার গণনা।',
        'hi': 'कुंडली में पितृ ऋण, मातृ ऋण या अन्य ऋण है क्या, इसकी गणना।',
        'en': 'Calculation of whether Pitru Rin, Matru Rin, or other debts exist in the kundli.'
    },
    'lk_dasha': {
        'as': 'লাল কিতাব দশা (৩৫ বছৰীয়া)',
        'bn': 'লাল কিতাব দশা (৩৫ বছরীয়া)',
        'hi': 'लाल किताब दशा (35 वर्षीय)',
        'en': 'Lal Kitab Dasha (35-year)'
    },
    'lk_dasha_desc': {
        'as': 'লাল কিতাবৰ নিজস্ব ৩৫ বছৰীয়া দশা চক্ৰ।',
        'bn': 'লাল কিতাবের নিজস্ব ৩৫ বছরীয়া দশা চক্র।',
        'hi': 'लाल किताब का अपना 35 वर्षीय दशा चक्र।',
        'en': "Lal Kitab's own 35-year dasha cycle."
    },
    'lk_upay': {
        'as': 'লাল কিতাব উপায়',
        'bn': 'লাল কিতাব উপায়',
        'hi': 'लाल किताब उपाय',
        'en': 'Lal Kitab Remedies'
    },
    'lk_upay_desc': {
        'as': 'গ্ৰহৰ বেয়া প্ৰভাৱ কমাবলৈ সহজ আৰু সঠিক লাল কিতাব উপায়।',
        'bn': 'গ্রহের খারাপ প্রভাব কমানোর জন্য সহজ এবং সঠিক লাল কিতাব উপায়।',
        'hi': 'ग्रहों के बुरे प्रभाव को कम करने के लिए सरल और सटीक लाल किताब उपाय।',
        'en': 'Simple and accurate Lal Kitab remedies to reduce malefic planetary effects.'
    },
    
    # Planet states
    'lk_awakened': {
        'as': 'জাগা হোৱা (জাগ্ৰত)',
        'bn': 'জাগা হুয়া (জাগ্রত)',
        'hi': 'जागा हुआ (जाग्रत)',
        'en': 'Awakened (Jaga hua)'
    },
    'lk_sleeping': {
        'as': 'শোৱা হোৱা (সুপ্ত)',
        'bn': 'শোয়া হুয়া (সুপ্ত)',
        'hi': 'सोया हुआ (सुप्त)',
        'en': 'Sleeping (Soya hua)'
    },
    
    # Drishti types
    'lk_drishti_100': {
        'as': '১০০% দৃষ্টি',
        'bn': '১০০% দৃষ্টি',
        'hi': '100% दृष्टि',
        'en': '100% Drishti'
    },
    'lk_drishti_50': {
        'as': '৫০% দৃষ্টি',
        'bn': '৫০% দৃষ্টি',
        'hi': '50% दृष्टि',
        'en': '50% Drishti'
    },
    'lk_drishti_takkar': {
        'as': 'টক্কৰ দৃষ্টি',
        'bn': 'টক্কর দৃষ্টি',
        'hi': 'टक्कर दृष्टि',
        'en': 'Takkar Drishti'
    },
    'lk_drishti_dhokha': {
        'as': 'ধোখা দৃষ্টি',
        'bn': 'ধোখা দৃষ্টি',
        'hi': 'धोखा दृष्टि',
        'en': 'Dhokha Drishti'
    },
    
    # Rin types
    'lk_pitru_rin': {
        'as': 'পিতৃ ঋণ',
        'bn': 'পিতৃ ঋণ',
        'hi': 'पितृ ऋण',
        'en': 'Pitru Rin (Father Debt)'
    },
    'lk_matru_rin': {
        'as': 'মাতৃ ঋণ',
        'bn': 'মাতৃ ঋণ',
        'hi': 'मातृ ऋण',
        'en': 'Matru Rin (Mother Debt)'
    },
    'lk_bhratru_rin': {
        'as': 'ভ্ৰাতৃ ঋণ',
        'bn': 'ভ্রাতৃ ঋণ',
        'hi': 'भ्रातृ ऋण',
        'en': 'Bhratru Rin (Sibling Debt)'
    },
    'lk_santati_rin': {
        'as': 'সন্ততি ঋণ',
        'bn': 'সন্ততি ঋণ',
        'hi': 'संतति ऋण',
        'en': 'Santati Rin (Child Debt)'
    },
    'lk_dampatya_rin': {
        'as': 'দাম্পত্য ঋণ',
        'bn': 'দাম্পত্য ঋণ',
        'hi': 'दांपत्य ऋण',
        'en': 'Dampatya Rin (Spouse Debt)'
    },
    'lk_karma_rin': {
        'as': 'কৰ্ম ঋণ',
        'bn': 'কর্ম ঋণ',
        'hi': 'कर्म ऋण',
        'en': 'Karma Rin (Work Debt)'
    },
    
    # Pitri Rin (planet-wise) section
    'lk_pitri_rin_section': {
        'as': 'পিতৃ ঋণ (গ্ৰহ অনুসৰি)',
        'bn': 'পিতৃ ঋণ (গ্রহ অনুসারে)',
        'hi': 'पितृ ऋण (ग्रहानुसार)',
        'en': 'Pitri Rin (Planet-wise)'
    },
    'lk_pitri_rin_desc': {
        'as': 'লাল কিতাব অনুসৰি প্ৰতিটো গ্ৰহৰ নিৰ্দিষ্ট স্থিতিত পিতৃ ঋণ থাকে। তলত প্ৰতিটো গ্ৰহৰ পিতৃ ঋণৰ চিনাক্তকৰণ আৰু প্ৰতিকাৰ দিয়া হ\'ল।',
        'bn': 'লাল কিতাব অনুসারে প্রতিটি গ্রহের নির্দিষ্ট অবস্থানে পিতৃ ঋণ থাকে। নিচে প্রতিটি গ্রহের পিতৃ ঋণের শনাক্তকরণ ও প্রতিকার দেওয়া হল।',
        'hi': 'लाल किताब के अनुसार प्रत्येक ग्रह की विशिष्ट स्थिति में पितृ ऋण होता है। नीचे प्रत्येक ग्रह के पितृ ऋण की पहचान और प्रतिकार दिया गया है।',
        'en': 'According to Lal Kitab, each planet has specific positions indicating Pitri Rin. Below are identification symptoms and remedies for each planet\'s Pitri Rin.'
    },
    'lk_pitri_rin_symptoms': {
        'as': 'চিনাক্তকৰণ (লক্ষণ)',
        'bn': 'শনাক্তকরণ (লক্ষণ)',
        'hi': 'पहचान (लक्षण)',
        'en': 'Identification (Symptoms)'
    },
    'lk_pitri_rin_remedy': {
        'as': 'প্ৰতিকাৰ',
        'bn': 'প্রতিকার',
        'hi': 'प्रतिकार',
        'en': 'Remedy (Pratikar)'
    },
    'lk_pitri_rin_debt_planets': {
        'as': 'ঋণ গ্ৰহ',
        'bn': 'ঋণ গ্রহ',
        'hi': 'ऋण ग्रह',
        'en': 'Debt Planets'
    },
    'lk_pitri_rin_present': {
        'as': 'পিতৃ ঋণ বিদ্যমান',
        'bn': 'পিতৃ ঋণ বিদ্যমান',
        'hi': 'पितृ ऋण विद्यमान',
        'en': 'Pitri Rin Present'
    },
    'lk_pitri_rin_none': {
        'as': 'আপোনাৰ কুণ্ডলীত কোনো গ্ৰহৰ পিতৃ ঋণ নাই',
        'bn': 'আপনার কুণ্ডলীতে কোনো গ্রহের পিতৃ ঋণ নেই',
        'hi': 'आपकी कुंडली में किसी ग्रह का पितृ ऋण नहीं है',
        'en': 'No planet\'s Pitri Rin is present in your kundli'
    },
    'lk_pitri_rin_count': {
        'as': 'টা গ্ৰহৰ পিতৃ ঋণ বিদ্যমান',
        'bn': 'টি গ্রহের পিতৃ ঋণ বিদ্যমান',
        'hi': 'ग्रहों का पितृ ऋण विद्यमान',
        'en': 'planet Pitri Rin(s) present'
    },
    
    # Chart types
    'lk_dharmi_teewa': {
        'as': 'ধাৰ্মিক টীৱা',
        'bn': 'ধার্মিক টীওয়া',
        'hi': 'धार्मिक टीवा',
        'en': 'Dharmi Teewa'
    },
    'lk_andha_teewa': {
        'as': 'অন্ধ টীৱা',
        'bn': 'অন্ধ টীওয়া',
        'hi': 'अंध टीवा',
        'en': 'Andha Teewa'
    },
    'lk_nabalig_teewa': {
        'as': 'নাবালিগ টীৱা',
        'bn': 'নাবালিগ টীওয়া',
        'hi': 'नाबालिग टीवा',
        'en': 'Nabalig Teewa'
    },
    'lk_ratandh_teewa': {
        'as': 'ৰাতান্ধ টীৱা',
        'bn': 'রাতান্ধ টীওয়া',
        'hi': 'रातांध टीवा',
        'en': 'Ratandh Teewa'
    },
    'lk_samanya_teewa': {
        'as': 'সাধাৰণ টীৱা',
        'bn': 'সাধারণ টীওয়া',
        'hi': 'सामान्य टीवा',
        'en': 'Samanya Teewa'
    },
    
    # General
    'lk_house': {
        'as': 'ঘৰ', 'bn': 'ঘর', 'hi': 'घर', 'en': 'House'
    },
    'lk_rashi': {
        'as': 'ৰাশি', 'bn': 'রাশি', 'hi': 'राशि', 'en': 'Rashi'
    },
    'lk_planet': {
        'as': 'গ্ৰহ', 'bn': 'গ্রহ', 'hi': 'ग्रह', 'en': 'Planet'
    },
    'lk_present': {
        'as': 'আছে ✅', 'bn': 'আছে ✅', 'hi': 'है ✅', 'en': 'Present ✅'
    },
    'lk_not_present': {
        'as': 'নাই ❌', 'bn': 'নেই ❌', 'hi': 'नहीं ❌', 'en': 'Not Present ❌'
    },
    'lk_current_dasha': {
        'as': 'বৰ্তমান দশা', 'bn': 'বর্তমান দশা', 'hi': 'वर्तमान दशा', 'en': 'Current Dasha'
    },
    'lk_dasha_sequence': {
        'as': 'দশা ক্ৰম', 'bn': 'দশা ক্রম', 'hi': 'दशा क्रम', 'en': 'Dasha Sequence'
    },
    'lk_years': {
        'as': 'বছৰ', 'bn': 'বছর', 'hi': 'वर्ष', 'en': 'years'
    },
    'lk_elapsed': {
        'as': 'অতিবাহিত', 'bn': 'অতিবাহিত', 'hi': 'बीता हुआ', 'en': 'Elapsed'
    },
    'lk_remaining': {
        'as': 'অৱশিষ্ট', 'bn': 'অবশিষ্ট', 'hi': 'शेष', 'en': 'Remaining'
    },
    'lk_remedies_for': {
        'as': 'উপায়', 'bn': 'উপায়', 'hi': 'उपाय', 'en': 'Remedies for'
    },
    'lk_no_remedies': {
        'as': 'কোনো গ্ৰহৰ বাবে বিশেষ উপায়ৰ প্ৰয়োজন নাই। সকলো গ্ৰহ জাগ্ৰত অৱস্থাত আছে আৰু কোনো ঋণ নাই।',
        'bn': 'কোনো গ্রহের জন্য বিশেষ উপায়ের প্রয়োজন নেই। সব গ্রহ জাগ্রত অবস্থায় আছে এবং কোনো ঋণ নেই।',
        'hi': 'किसी ग्रह के लिए विशेष उपाय की आवश्यकता नहीं है। सभी ग्रह जाग्रत अवस्था में हैं और कोई ऋण नहीं है।',
        'en': 'No special remedies needed. All planets are in awakened state and no debts are present.'
    },
    'lk_from_house': {
        'as': 'ঘৰৰ পৰা', 'bn': 'ঘর থেকে', 'hi': 'घर से', 'en': 'From House'
    },
    'lk_back_to_dashboard': {
        'as': 'ডেশ্ববৰ্ডলৈ উভতি যাওক',
        'bn': 'ড্যাশবোর্ডে ফিরে যান',
        'hi': 'डैशबोर्ड पर वापस जाएं',
        'en': 'Back to Dashboard'
    },
    'lk_birth_details_required': {
        'as': 'অনুগ্ৰহ কৰি সকলো জন্ম বিৱৰণ পূৰণ কৰক।',
        'bn': 'অনুগ্রহ করে সব জন্ম বিবরণ পূরণ করুন।',
        'hi': 'कृपया सभी जन्म विवरण भरें।',
        'en': 'Please fill in all birth details.'
    },
    'lk_planet_house': {
        'as': 'গ্ৰহৰ ঘৰ', 'bn': 'গ্রহের ঘর', 'hi': 'ग्रह का घर', 'en': 'Planet House'
    },
    'lk_reason': {
        'as': 'কাৰণ', 'bn': 'কারণ', 'hi': 'कारण', 'en': 'Reason'
    },
}


def get_lk_text(key, lang='as'):
    """Get a Lal Kitab translation for the given key and language."""
    if key in LK_TRANSLATIONS:
        return LK_TRANSLATIONS[key].get(lang, LK_TRANSLATIONS[key].get('en', key))
    return key


def get_planet_name_lk(planet_en, lang='as'):
    """Get planet name in the specified language."""
    if planet_en in PLANET_NAMES_LK:
        return PLANET_NAMES_LK[planet_en].get(lang, planet_en)
    return planet_en


def get_rashi_name_lk(rashi_index, lang='as'):
    """Get rashi name for the given index (0-11) in the specified language."""
    if 0 <= rashi_index <= 11:
        return RASHI_NAMES_LK.get(lang, RASHI_NAMES_LK['en'])[rashi_index]
    return str(rashi_index)
