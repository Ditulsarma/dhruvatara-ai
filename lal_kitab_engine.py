"""
ধ্ৰুৱতৰা AI - Lal Kitab Engine
Implements Lal Kitab (Red Book) astrology calculations:
- Teewa (Base Kundli with 1st House = Aries always)
- Varshphal (Annual chart)
- Chart Types (Dharmi, Andha, Nabalig, Ratandh)
- Grah Avastha (Sleeping/Awakened planets)
- Lal Kitab Drishti (100%, 50%, Takkar, Dhokha)
- Rin (Debts) calculation
- 35-year Dasha system
- Upay (Remedies)
"""

import math
from datetime import datetime, timedelta

# ═══════════════════════════════════════════
#  CONSTANTS
# ═══════════════════════════════════════════

# Rashi names (index 0-11 = Aries to Pisces)
RASHI_NAMES = [
    "Mesh (Aries)", "Vrish (Taurus)", "Mithun (Gemini)",
    "Karkat (Cancer)", "Simha (Leo)", "Kanya (Virgo)",
    "Tula (Libra)", "Vrishchik (Scorpio)", "Dhanu (Sagittarius)",
    "Makar (Capricorn)", "Kumbh (Aquarius)", "Meen (Pisces)"
]

# Planet indices (as used in Swiss Ephemeris)
PLANET_INDICES = {
    'Sun': 0, 'Moon': 1, 'Mars': 2, 'Mercury': 3,
    'Jupiter': 4, 'Venus': 5, 'Saturn': 6, 'Rahu': 7, 'Ketu': 8
}

PLANET_NAMES_EN = ['Sun', 'Moon', 'Mars', 'Mercury', 'Jupiter', 'Venus', 'Saturn', 'Rahu', 'Ketu']

# Lal Kitab Drishti (aspect) system
# Each planet has specific houses it aspects with different strengths
LAL_KITAB_DRISHTI = {
    'Sun': {
        '100%': [7],      # Full aspect on 7th
        '50%': [3, 10],   # Half aspect
        'Takkar': [4],    # Conflict aspect
        'Dhokha': [5],    # Deception aspect
    },
    'Moon': {
        '100%': [7],
        '50%': [2, 11],
        'Takkar': [8],
        'Dhokha': [6],
    },
    'Mars': {
        '100%': [7],
        '50%': [4, 8],
        'Takkar': [2],
        'Dhokha': [12],
    },
    'Mercury': {
        '100%': [7],
        '50%': [5, 9],
        'Takkar': [11],
        'Dhokha': [3],
    },
    'Jupiter': {
        '100%': [7],
        '50%': [5, 9],
        'Takkar': [3],
        'Dhokha': [11],
    },
    'Venus': {
        '100%': [7],
        '50%': [1, 10],
        'Takkar': [6],
        'Dhokha': [8],
    },
    'Saturn': {
        '100%': [7],
        '50%': [3, 10],
        'Takkar': [5],
        'Dhokha': [9],
    },
    'Rahu': {
        '100%': [7],
        '50%': [5, 9],
        'Takkar': [2],
        'Dhokha': [12],
    },
    'Ketu': {
        '100%': [7],
        '50%': [5, 9],
        'Takkar': [12],
        'Dhokha': [2],
    },
}

# Lal Kitab 35-year Dasha system
# Each planet rules for a specific number of years in a fixed sequence
LAL_KITAB_DASHA = [
    ('Sun', 3),
    ('Moon', 4),
    ('Mars', 3),
    ('Mercury', 4),
    ('Jupiter', 5),
    ('Venus', 4),
    ('Saturn', 5),
    ('Rahu', 4),
    ('Ketu', 3),
]
# Total: 35 years

# Grah Avastha (Planet states) - conditions for sleeping/awakened
# A planet is "Soya hua" (sleeping) if in certain houses, else "Jaga hua" (awakened)
GRAH_AVASTHA_SLEEPING_HOUSES = {
    'Sun': [6, 8, 12],
    'Moon': [6, 8, 12],
    'Mars': [3, 6, 11],
    'Mercury': [2, 5, 9],
    'Jupiter': [3, 6, 11],
    'Venus': [6, 8, 12],
    'Saturn': [1, 4, 7],
    'Rahu': [3, 6, 11],
    'Ketu': [3, 6, 11],
}

# Chart Type conditions
# Dharmi Teewa: Jupiter in 1,5,9 or aspecting lagna
# Andha Teewa: Sun in lagna (1st) or aspecting lagna
# Nabalig Teewa: Mercury in lagna (1st)
# Ratandh Teewa: Saturn or Rahu/Ketu in lagna (1st)

# Rin (Debt) indicators with detailed predictions in 4 languages
RIN_INDICATORS = {
    'Pitru Rin (Father Debt)': {
        'planet': 'Sun',
        'houses': [6, 8, 12],
        'description': 'Sun in 6th, 8th, or 12th house indicates Pitru Rin',
        'predictions': {
            'present': {
                'as': 'আপোনাৰ কুণ্ডলীত **পিতৃ ঋণ** বিদ্যমান। সূৰ্য {house} নং ঘৰত অৱস্থান কৰাৰ বাবে পিতৃৰ প্ৰতি কিবা দায়িত্ব বা ঋণ থাকিব পাৰে। পিতৃৰ স্বাস্থ্যৰ প্ৰতি যত্নশীল হওক। পিতৃক সন্মান কৰক আৰু তেওঁৰ সেৱা কৰক। প্ৰতিদিনে ৰাতিপুৱা সূৰ্যক জল অৰ্পণ কৰক। দেওবাৰে ব্ৰত ৰখা উচিত। পিতৃৰ আশীৰ্বাদ লাভ কৰিলে জীৱনৰ বহু বাধা দূৰ হ\'ব। চৰকাৰী কাম-কাজত সাৱধানতা অৱলম্বন কৰক।',
                'bn': 'আপনার কুণ্ডলীতে **পিতৃ ঋণ** বিদ্যমান। সূর্য {house} নং ঘরে অবস্থানের কারণে পিতার প্রতি কিছু দায়িত্ব বা ঋণ থাকতে পারে। পিতার স্বাস্থ্যের প্রতি যত্নশীল হোন। পিতাকে সম্মান করুন এবং তার সেবা করুন। প্রতিদিন সকালে সূর্যকে জল অর্পণ করুন। রবিবারে উপবাস রাখা উচিত। পিতার আশীর্বাদ পেলে জীবনের অনেক বাধা দূর হবে। সরকারি কাজে সতর্কতা অবলম্বন করুন।',
                'hi': 'आपकी कुंडली में **पितृ ऋण** विद्यमान है। सूर्य {house} नंबर घर में स्थित होने के कारण पिता के प्रति कोई जिम्मेदारी या ऋण हो सकता है। पिता के स्वास्थ्य के प्रति सावधान रहें। पिता का सम्मान करें और उनकी सेवा करें। प्रतिदिन सुबह सूर्य को जल अर्पित करें। रविवार का व्रत रखें। पिता का आशीर्वाद मिलने पर जीवन की कई बाधाएं दूर होंगी। सरकारी कार्यों में सावधानी बरतें।',
                'en': '**Pitru Rin (Father Debt)** is present in your kundli. Sun in the {house}th house indicates some responsibility or debt towards your father. Take care of your father\'s health. Respect and serve your father. Offer water to the rising Sun every morning. Observe fast on Sundays. Receiving father\'s blessings will remove many obstacles in life. Be cautious in government-related matters.'
            },
            'not_present': {
                'as': 'আপোনাৰ কুণ্ডলীত **পিতৃ ঋণ** নাই। সূৰ্য {house} নং ঘৰত অৱস্থান কৰি আছে, যি পিতৃ ঋণৰ ঘৰ নহয়। ইয়াৰ অৰ্থ হ\'ল পিতৃৰ প্ৰতি আপোনাৰ কোনো জন্মগত ঋণ নাই। পিতৃৰ সৈতে সম্পৰ্ক স্বাভাৱিক আৰু সুস্থ হ\'ব। তথাপিও পিতৃক সন্মান কৰা আৰু তেওঁৰ সেৱা কৰা উচিত।',
                'bn': 'আপনার কুণ্ডলীতে **পিতৃ ঋণ** নেই। সূর্য {house} নং ঘরে অবস্থান করছে, যা পিতৃ ঋণের ঘর নয়। এর অর্থ হল পিতার প্রতি আপনার কোনো জন্মগত ঋণ নেই। পিতার সাথে সম্পর্ক স্বাভাবিক এবং সুস্থ থাকবে। তবুও পিতাকে সম্মান করা এবং তার সেবা করা উচিত।',
                'hi': 'आपकी कुंडली में **पितृ ऋण** नहीं है। सूर्य {house} नंबर घर में स्थित है, जो पितृ ऋण का घर नहीं है। इसका अर्थ है कि पिता के प्रति आपका कोई जन्मगत ऋण नहीं है। पिता के साथ संबंध सामान्य और स्वस्थ रहेंगे। फिर भी पिता का सम्मान करें और उनकी सेवा करें।',
                'en': '**Pitru Rin (Father Debt)** is NOT present in your kundli. Sun is in the {house}th house, which is not a debt house. This means you have no inherent debt towards your father. Relationship with father will be normal and healthy. Still, respect and serve your father.'
            }
        }
    },
    'Matru Rin (Mother Debt)': {
        'planet': 'Moon',
        'houses': [6, 8, 12],
        'description': 'Moon in 6th, 8th, or 12th house indicates Matru Rin',
        'predictions': {
            'present': {
                'as': 'আপোনাৰ কুণ্ডলীত **মাতৃ ঋণ** বিদ্যমান। চন্দ্ৰ {house} নং ঘৰত অৱস্থান কৰাৰ বাবে মাতৃৰ প্ৰতি কিবা দায়িত্ব বা ঋণ থাকিব পাৰে। মাতৃৰ স্বাস্থ্যৰ প্ৰতি যত্নশীল হওক। মাতৃক সন্মান কৰক আৰু তেওঁৰ সেৱা কৰক। সোমবাৰে শিৱলিংগত দুগ্ধ অৰ্পণ কৰক। মাতৃৰ আশীৰ্বাদ লাভ কৰাটো অতি জৰুৰী। ঘৰৰ পৰিৱেশ শান্তিপূৰ্ণ ৰাখিবলৈ চেষ্টা কৰক।',
                'bn': 'আপনার কুণ্ডলীতে **মাতৃ ঋণ** বিদ্যমান। চন্দ্র {house} নং ঘরে অবস্থানের কারণে মাতার প্রতি কিছু দায়িত্ব বা ঋণ থাকতে পারে। মাতার স্বাস্থ্যের প্রতি যত্নশীল হোন। মাতাকে সম্মান করুন এবং তার সেবা করুন। সোমবারে শিবলিঙ্গে দুগ্ধ অর্পণ করুন। মাতার আশীর্বাদ পাওয়া অত্যন্ত জরুরি। ঘরের পরিবেশ শান্তিপূর্ণ রাখার চেষ্টা করুন।',
                'hi': 'आपकी कुंडली में **मातृ ऋण** विद्यमान है। चंद्र {house} नंबर घर में स्थित होने के कारण माता के प्रति कोई जिम्मेदारी या ऋण हो सकता है। माता के स्वास्थ्य के प्रति सावधान रहें। माता का सम्मान करें और उनकी सेवा करें। सोमवार को शिवलिंग पर दूध चढ़ाएं। माता का आशीर्वाद पाना अत्यंत आवश्यक है। घर का वातावरण शांतिपूर्ण रखने का प्रयास करें।',
                'en': '**Matru Rin (Mother Debt)** is present in your kundli. Moon in the {house}th house indicates some responsibility or debt towards your mother. Take care of your mother\'s health. Respect and serve your mother. Offer milk to Lord Shiva on Mondays. Receiving mother\'s blessings is very important. Try to maintain a peaceful home environment.'
            },
            'not_present': {
                'as': 'আপোনাৰ কুণ্ডলীত **মাতৃ ঋণ** নাই। চন্দ্ৰ {house} নং ঘৰত অৱস্থান কৰি আছে, যি মাতৃ ঋণৰ ঘৰ নহয়। ইয়াৰ অৰ্থ হ\'ল মাতৃৰ প্ৰতি আপোনাৰ কোনো জন্মগত ঋণ নাই। মাতৃৰ সৈতে সম্পৰ্ক মধুৰ আৰু সুস্থ হ\'ব। তথাপিও মাতৃক সন্মান কৰা আৰু তেওঁৰ সেৱা কৰা উচিত।',
                'bn': 'আপনার কুণ্ডলীতে **মাতৃ ঋণ** নেই। চন্দ্র {house} নং ঘরে অবস্থান করছে, যা মাতৃ ঋণের ঘর নয়। এর অর্থ হল মাতার প্রতি আপনার কোনো জন্মগত ঋণ নেই। মাতার সাথে সম্পর্ক মধুর এবং সুস্থ থাকবে। তবুও মাতাকে সম্মান করা এবং তার সেবা করা উচিত।',
                'hi': 'आपकी कुंडली में **मातृ ऋण** नहीं है। चंद्र {house} नंबर घर में स्थित है, जो मातृ ऋण का घर नहीं है। इसका अर्थ है कि माता के प्रति आपका कोई जन्मगत ऋण नहीं है। माता के साथ संबंध मधुर और स्वस्थ रहेंगे। फिर भी माता का सम्मान करें और उनकी सेवा करें।',
                'en': '**Matru Rin (Mother Debt)** is NOT present in your kundli. Moon is in the {house}th house, which is not a debt house. This means you have no inherent debt towards your mother. Relationship with mother will be sweet and healthy. Still, respect and serve your mother.'
            }
        }
    },
    'Bhratru Rin (Sibling Debt)': {
        'planet': 'Mars',
        'houses': [6, 8, 12],
        'description': 'Mars in 6th, 8th, or 12th house indicates Bhratru Rin',
        'predictions': {
            'present': {
                'as': 'আপোনাৰ কুণ্ডলীত **ভ্ৰাতৃ ঋণ** বিদ্যমান। মংগল {house} নং ঘৰত অৱস্থান কৰাৰ বাবে ভাই-ভনীৰ প্ৰতি কিবা দায়িত্ব বা ঋণ থাকিব পাৰে। সহোদৰৰ সৈতে সম্পৰ্কত মাজে-সময়ে tension আহিব পাৰে। ভাই-ভনীৰ প্ৰতি সহনশীল হওক আৰু তেওঁলোকক সহায় কৰক। মংগলবাৰে হনুমান মন্দিৰত সিন্দুৰ আৰু লাডু অৰ্পণ কৰক। সম্পত্তিৰ বিবাদ এৰাই চলক।',
                'bn': 'আপনার কুণ্ডলীতে **ভ্রাতৃ ঋণ** বিদ্যমান। মঙ্গল {house} নং ঘরে অবস্থানের কারণে ভাই-বোনের প্রতি কিছু দায়িত্ব বা ঋণ থাকতে পারে। সহোদরের সাথে সম্পর্কে মাঝে-মধ্যে tension আসতে পারে। ভাই-বোনের প্রতি সহনশীল হোন এবং তাদের সাহায্য করুন। মঙ্গলবারে হনুমান মন্দিরে সিঁদুর এবং লাডু অর্পণ করুন। সম্পত্তির বিবাদ এড়িয়ে চলুন।',
                'hi': 'आपकी कुंडली में **भ्रातृ ऋण** विद्यमान है। मंगल {house} नंबर घर में स्थित होने के कारण भाई-बहनों के प्रति कोई जिम्मेदारी या ऋण हो सकता है। सहोदरों के साथ संबंधों में कभी-कभी तनाव आ सकता है। भाई-बहनों के प्रति सहनशील रहें और उनकी मदद करें। मंगलवार को हनुमान मंदिर में सिंदूर और लड्डू चढ़ाएं। संपत्ति के विवाद से बचें।',
                'en': '**Bhratru Rin (Sibling Debt)** is present in your kundli. Mars in the {house}th house indicates some responsibility or debt towards your siblings. There may be occasional tension in sibling relationships. Be patient with siblings and help them. Offer sindoor and laddus at Hanuman temple on Tuesdays. Avoid property disputes with siblings.'
            },
            'not_present': {
                'as': 'আপোনাৰ কুণ্ডলীত **ভ্ৰাতৃ ঋণ** নাই। মংগল {house} নং ঘৰত অৱস্থান কৰি আছে, যি ভ্ৰাতৃ ঋণৰ ঘৰ নহয়। ইয়াৰ অৰ্থ হ\'ল ভাই-ভনীৰ প্ৰতি আপোনাৰ কোনো জন্মগত ঋণ নাই। সহোদৰৰ সৈতে সম্পৰ্ক ভাল হ\'ব আৰু তেওঁলোকৰ পৰা সহায় পাব।',
                'bn': 'আপনার কুণ্ডলীতে **ভ্রাতৃ ঋণ** নেই। মঙ্গল {house} নং ঘরে অবস্থান করছে, যা ভ্রাতৃ ঋণের ঘর নয়। এর অর্থ হল ভাই-বোনের প্রতি আপনার কোনো জন্মগত ঋণ নেই। সহোদরের সাথে সম্পর্ক ভাল থাকবে এবং তাদের থেকে সাহায্য পাবেন।',
                'hi': 'आपकी कुंडली में **भ्रातृ ऋण** नहीं है। मंगल {house} नंबर घर में स्थित है, जो भ्रातृ ऋण का घर नहीं है। इसका अर्थ है कि भाई-बहनों के प्रति आपका कोई जन्मगत ऋण नहीं है। सहोदरों के साथ संबंध अच्छे रहेंगे और उनसे सहायता मिलेगी।',
                'en': '**Bhratru Rin (Sibling Debt)** is NOT present in your kundli. Mars is in the {house}th house, which is not a debt house. This means you have no inherent debt towards siblings. Relationship with siblings will be good and you will receive their support.'
            }
        }
    },
    'Santati Rin (Child Debt)': {
        'planet': 'Jupiter',
        'houses': [6, 8, 12],
        'description': 'Jupiter in 6th, 8th, or 12th house indicates Santati Rin',
        'predictions': {
            'present': {
                'as': 'আপোনাৰ কুণ্ডলীত **সন্ততি ঋণ** বিদ্যমান। বৃহস্পতি {house} নং ঘৰত অৱস্থান কৰাৰ বাবে সন্তানৰ প্ৰতি কিবা দায়িত্ব বা ঋণ থাকিব পাৰে। সন্তানৰ শিক্ষা আৰু স্বাস্থ্যৰ প্ৰতি বিশেষ যত্নশীল হওক। সন্তানক ধৰ্মীয় শিক্ষা দিয়ক। বৃহস্পতিবাৰে বিষ্ণু মন্দিৰত হালধীয়া ফুল আৰু চানা দাল অৰ্পণ কৰক। সন্তানৰ ভৱিষ্যতৰ বাবে সঞ্চয় কৰক। গুৰুজনৰ আশীৰ্বাদ লওক।',
                'bn': 'আপনার কুণ্ডলীতে **সন্ততি ঋণ** বিদ্যমান। বৃহস্পতি {house} নং ঘরে অবস্থানের কারণে সন্তানের প্রতি কিছু দায়িত্ব বা ঋণ থাকতে পারে। সন্তানের শিক্ষা এবং স্বাস্থ্যের প্রতি বিশেষ যত্নশীল হোন। সন্তানকে ধর্মীয় শিক্ষা দিন। বৃহস্পতিবারে বিষ্ণু মন্দিরে হলুদ ফুল এবং ছোলার ডাল অর্পণ করুন। সন্তানের ভবিষ্যতের জন্য সঞ্চয় করুন। গুরুজনের আশীর্বাদ নিন।',
                'hi': 'आपकी कुंडली में **संतति ऋण** विद्यमान है। बृहस्पति {house} नंबर घर में स्थित होने के कारण संतान के प्रति कोई जिम्मेदारी या ऋण हो सकता है। संतान की शिक्षा और स्वास्थ्य के प्रति विशेष सावधान रहें। संतान को धार्मिक शिक्षा दें। गुरुवार को विष्णु मंदिर में पीले फूल और चना दाल चढ़ाएं। संतान के भविष्य के लिए बचत करें। गुरुजनों का आशीर्वाद लें।',
                'en': '**Santati Rin (Child Debt)** is present in your kundli. Jupiter in the {house}th house indicates some responsibility or debt towards your children. Take special care of children\'s education and health. Give children religious education. Offer yellow flowers and chana dal at Vishnu temple on Thursdays. Save for children\'s future. Seek blessings of elders and gurus.'
            },
            'not_present': {
                'as': 'আপোনাৰ কুণ্ডলীত **সন্ততি ঋণ** নাই। বৃহস্পতি {house} নং ঘৰত অৱস্থান কৰি আছে, যি সন্ততি ঋণৰ ঘৰ নহয়। ইয়াৰ অৰ্থ হ\'ল সন্তানৰ প্ৰতি আপোনাৰ কোনো জন্মগত ঋণ নাই। সন্তানৰ সৈতে সম্পৰ্ক সুখময় হ\'ব আৰু সন্তানে জীৱনত সফলতা লাভ কৰিব।',
                'bn': 'আপনার কুণ্ডলীতে **সন্ততি ঋণ** নেই। বৃহস্পতি {house} নং ঘরে অবস্থান করছে, যা সন্ততি ঋণের ঘর নয়। এর অর্থ হল সন্তানের প্রতি আপনার কোনো জন্মগত ঋণ নেই। সন্তানের সাথে সম্পর্ক সুখময় হবে এবং সন্তান জীবনে সফলতা লাভ করবে।',
                'hi': 'आपकी कुंडली में **संतति ऋण** नहीं है। बृहस्पति {house} नंबर घर में स्थित है, जो संतति ऋण का घर नहीं है। इसका अर्थ है कि संतान के प्रति आपका कोई जन्मगत ऋण नहीं है। संतान के साथ संबंध सुखमय रहेंगे और संतान जीवन में सफलता प्राप्त करेगी।',
                'en': '**Santati Rin (Child Debt)** is NOT present in your kundli. Jupiter is in the {house}th house, which is not a debt house. This means you have no inherent debt towards children. Relationship with children will be joyful and children will achieve success in life.'
            }
        }
    },
    'Dampatya Rin (Spouse Debt)': {
        'planet': 'Venus',
        'houses': [6, 8, 12],
        'description': 'Venus in 6th, 8th, or 12th house indicates Dampatya Rin',
        'predictions': {
            'present': {
                'as': 'আপোনাৰ কুণ্ডলীত **দাম্পত্য ঋণ** বিদ্যমান। শুক্ৰ {house} নং ঘৰত অৱস্থান কৰাৰ বাবে জীৱনসঙ্গীৰ প্ৰতি কিবা দায়িত্ব বা ঋণ থাকিব পাৰে। দাম্পত্য জীৱনত মাজে-সময়ে মনোমালিন্য হ\'ব পাৰে। জীৱনসঙ্গীৰ প্ৰতি সহনশীল আৰু বুজাপৰা হওক। শুক্ৰবাৰে লক্ষ্মী মন্দিৰত বগা ফুল আৰু চাউল অৰ্পণ কৰক। দাম্পত্য জীৱনত বিশ্বাস আৰু সম্মান বজাই ৰাখক।',
                'bn': 'আপনার কুণ্ডলীতে **দাম্পত্য ঋণ** বিদ্যমান। শুক্র {house} নং ঘরে অবস্থানের কারণে জীবনসঙ্গীর প্রতি কিছু দায়িত্ব বা ঋণ থাকতে পারে। দাম্পত্য জীবনে মাঝে-মধ্যে মনোমালিন্য হতে পারে। জীবনসঙ্গীর প্রতি সহনশীল এবং বোঝাপড়া হোন। শুক্রবারে লক্ষ্মী মন্দিরে সাদা ফুল এবং চাল অর্পণ করুন। দাম্পত্য জীবনে বিশ্বাস এবং সম্মান বজায় রাখুন।',
                'hi': 'आपकी कुंडली में **दांपत्य ऋण** विद्यमान है। शुक्र {house} नंबर घर में स्थित होने के कारण जीवनसाथी के प्रति कोई जिम्मेदारी या ऋण हो सकता है। दांपत्य जीवन में कभी-कभी मनमुटाव हो सकता है। जीवनसाथी के प्रति सहनशील और समझदार रहें। शुक्रवार को लक्ष्मी मंदिर में सफेद फूल और चावल चढ़ाएं। दांपत्य जीवन में विश्वास और सम्मान बनाए रखें।',
                'en': '**Dampatya Rin (Spouse Debt)** is present in your kundli. Venus in the {house}th house indicates some responsibility or debt towards your spouse. There may be occasional misunderstandings in married life. Be patient and understanding with your spouse. Offer white flowers and rice at Lakshmi temple on Fridays. Maintain trust and respect in married life.'
            },
            'not_present': {
                'as': 'আপোনাৰ কুণ্ডলীত **দাম্পত্য ঋণ** নাই। শুক্ৰ {house} নং ঘৰত অৱস্থান কৰি আছে, যি দাম্পত্য ঋণৰ ঘৰ নহয়। ইয়াৰ অৰ্থ হ\'ল জীৱনসঙ্গীৰ প্ৰতি আপোনাৰ কোনো জন্মগত ঋণ নাই। দাম্পত্য জীৱন সুখময় আৰু সমৃদ্ধিশালী হ\'ব।',
                'bn': 'আপনার কুণ্ডলীতে **দাম্পত্য ঋণ** নেই। শুক্র {house} নং ঘরে অবস্থান করছে, যা দাম্পত্য ঋণের ঘর নয়। এর অর্থ হল জীবনসঙ্গীর প্রতি আপনার কোনো জন্মগত ঋণ নেই। দাম্পত্য জীবন সুখময় এবং সমৃদ্ধিশালী হবে।',
                'hi': 'आपकी कुंडली में **दांपत्य ऋण** नहीं है। शुक्र {house} नंबर घर में स्थित है, जो दांपत्य ऋण का घर नहीं है। इसका अर्थ है कि जीवनसाथी के प्रति आपका कोई जन्मगत ऋण नहीं है। दांपत्य जीवन सुखमय और समृद्धिशाली रहेगा।',
                'en': '**Dampatya Rin (Spouse Debt)** is NOT present in your kundli. Venus is in the {house}th house, which is not a debt house. This means you have no inherent debt towards your spouse. Married life will be happy and prosperous.'
            }
        }
    },
    'Karma Rin (Work Debt)': {
        'planet': 'Saturn',
        'houses': [6, 8, 12],
        'description': 'Saturn in 6th, 8th, or 12th house indicates Karma Rin',
        'predictions': {
            'present': {
                'as': 'আপোনাৰ কুণ্ডলীত **কৰ্ম ঋণ** বিদ্যমান। শনি {house} নং ঘৰত অৱস্থান কৰাৰ বাবে কৰ্মক্ষেত্ৰত কিবা ঋণ বা দায়িত্ব থাকিব পাৰে। কৰ্মজীৱনত পৰিশ্ৰম বেছি হ\'ব কিন্তু ফল পলমকৈ পাব। ধৈৰ্য্য ধৰি কাম কৰি যাওক। শনিবাৰে শনি মন্দিৰত তেল আৰু ক\'লা তিল অৰ্পণ কৰক। কৰ্মচাৰী আৰু শ্ৰমিকসকলক সন্মান কৰক। ন্যায়পৰায়ণভাৱে কাম কৰিলে সফলতা নিশ্চিত।',
                'bn': 'আপনার কুণ্ডলীতে **কর্ম ঋণ** বিদ্যমান। শনি {house} নং ঘরে অবস্থানের কারণে কর্মক্ষেত্রে কিছু ঋণ বা দায়িত্ব থাকতে পারে। কর্মজীবনে পরিশ্রম বেশি হবে কিন্তু ফল দেরিতে পাবেন। ধৈর্য ধরে কাজ করে যান। শনিবারে শনি মন্দিরে তেল এবং কালো তিল অর্পণ করুন। কর্মচারী এবং শ্রমিকদের সম্মান করুন। ন্যায়পরায়ণভাবে কাজ করলে সফলতা নিশ্চিত।',
                'hi': 'आपकी कुंडली में **कर्म ऋण** विद्यमान है। शनि {house} नंबर घर में स्थित होने के कारण कर्मक्षेत्र में कोई ऋण या जिम्मेदारी हो सकती है। कर्मजीवन में परिश्रम अधिक होगा लेकिन फल देर से मिलेगा। धैर्य रखकर काम करते रहें। शनिवार को शनि मंदिर में तेल और काले तिल चढ़ाएं। कर्मचारियों और श्रमिकों का सम्मान करें। न्यायपूर्ण तरीके से काम करने पर सफलता निश्चित है।',
                'en': '**Karma Rin (Work Debt)** is present in your kundli. Saturn in the {house}th house indicates some debt or responsibility in your professional life. Hard work will be more but results will come late. Keep working with patience. Offer oil and black sesame at Shani temple on Saturdays. Respect employees and laborers. Success is assured if you work with integrity.'
            },
            'not_present': {
                'as': 'আপোনাৰ কুণ্ডলীত **কৰ্ম ঋণ** নাই। শনি {house} নং ঘৰত অৱস্থান কৰি আছে, যি কৰ্ম ঋণৰ ঘৰ নহয়। ইয়াৰ অৰ্থ হ\'ল কৰ্মক্ষেত্ৰত আপোনাৰ কোনো জন্মগত ঋণ নাই। পৰিশ্ৰমৰ সঠিক ফল পাব আৰু কৰ্মজীৱনত উন্নতি হ\'ব।',
                'bn': 'আপনার কুণ্ডলীতে **কর্ম ঋণ** নেই। শনি {house} নং ঘরে অবস্থান করছে, যা কর্ম ঋণের ঘর নয়। এর অর্থ হল কর্মক্ষেত্রে আপনার কোনো জন্মগত ঋণ নেই। পরিশ্রমের সঠিক ফল পাবেন এবং কর্মজীবনে উন্নতি হবে।',
                'hi': 'आपकी कुंडली में **कर्म ऋण** नहीं है। शनि {house} नंबर घर में स्थित है, जो कर्म ऋण का घर नहीं है। इसका अर्थ है कि कर्मक्षेत्र में आपका कोई जन्मगत ऋण नहीं है। परिश्रम का उचित फल मिलेगा और कर्मजीवन में उन्नति होगी।',
                'en': '**Karma Rin (Work Debt)** is NOT present in your kundli. Saturn is in the {house}th house, which is not a debt house. This means you have no inherent debt in your professional life. You will get proper results for your hard work and progress in career.'
            }
        }
    },
}

# ═══════════════════════════════════════════
#  PITRI RIN (पितृ ऋण) — Planet-wise Debt Indicators
#  Based on Lal Kitab: each planet has specific house
#  combinations that indicate Pitri Rin, along with
#  identification symptoms and remedies (pratikar).
# ═══════════════════════════════════════════
PITRI_RIN_INDICATORS = {
    'Jupiter': {
        'planet': 'Jupiter',
        'houses': [2, 5, 9, 12],
        'debt_planets': ['Venus', 'Mercury', 'Rahu'],
        'description': 'Jupiter in 2nd, 5th, 9th, or 12th house with Venus, Mercury, or Rahu indicates Pitri Rin',
        'symptoms': {
            'as': 'বৃহস্পতি গ্ৰহৰ পিতৃ ঋণত জাতকে নিজৰ কুল-পুৰোহিতক সেৱা নকৰে, ধৰ্মীয় কামত অনীহা দেখায়।',
            'bn': 'বৃহস্পতি গ্রহের পিতৃ ঋণে জাতক নিজের কুল-পুরোহিতকে সেবা না করে, ধর্মীয় কাজে অনীহা দেখায়।',
            'hi': 'बृहस्पति ग्रह के पितृ ऋण में जातक अपने कुल-पुरोहित की सेवा नहीं करता, धार्मिक कार्यों में अरुचि दिखाता है।',
            'en': 'In Jupiter\'s Pitri Rin, the native neglects the family priest and shows disinterest in religious duties.',
        },
        'remedy': {
            'as': 'আঁহত গছ ৰুব লাগে আৰু নিজৰ কুল-পুৰোহিতক সেৱা কৰিব লাগে।',
            'bn': 'আঁহত গাছ রোপণ করতে হবে এবং নিজের কুল-পুরোহিতকে সেবা করতে হবে।',
            'hi': 'आंवला का पेड़ लगाएं और अपने कुल-पुरोहित की सेवा करें।',
            'en': 'Plant an amla (Indian gooseberry) tree and serve the family priest.',
        },
    },
    'Sun': {
        'planet': 'Sun',
        'houses': [5],
        'debt_planets': ['Saturn', 'Venus', 'Rahu'],
        'description': 'Sun in 5th house with Saturn, Venus, or Rahu indicates Pitri Rin',
        'symptoms': {
            'as': 'সূৰ্য গ্ৰহৰ পিতৃ ঋণত জাতকে বয়োজ্যেষ্ঠসকলৰ ৰীতি-নীতি নামানে আৰু ঘৰত অগ্নিকুণ্ড অৰ্থাৎ তন্দুৰ-ৰুটিৰ ভাটী বা চালৰ পৰা পোহৰ অহাৰ বাট থাকে।',
            'bn': 'সূর্য গ্রহের পিতৃ ঋণে জাতক বয়োজ্যেষ্ঠদের রীতি-নীতি মানে না এবং ঘরে অগ্নিকুণ্ড অর্থাৎ তন্দুর-রুটির ভাটি বা চাল থেকে আলো আসার পথ থাকে।',
            'hi': 'सूर्य ग्रह के पितृ ऋण में जातक बुजुर्गों की रीति-नीति नहीं मानता और घर में अग्निकुंड अर्थात तंदूर-रोटी की भट्टी या छत से रोशनी आने का रास्ता होता है।',
            'en': 'In Sun\'s Pitri Rin, the native disrespects elders\' traditions and has a tandoor oven or light entering through the roof.',
        },
        'remedy': {
            'as': 'পৰিয়ালৰ সদস্যসকলৰ পৰা ধন সংগ্ৰহ কৰি যজ্ঞ কৰিব লাগে আৰু বিষ্ণুৰ উপাসনা, আদিত্য হৃদয় স্তোত্ৰ আদি পাঠ কৰি হৱন কৰিব লাগে।',
            'bn': 'পরিবারের সদস্যদের থেকে ধন সংগ্রহ করে যজ্ঞ করতে হবে এবং বিষ্ণুর উপাসনা, আদিত্য হৃদয় স্তোত্র ইত্যাদি পাঠ করে হবন করতে হবে।',
            'hi': 'परिवार के सदस्यों से धन एकत्र कर यज्ञ करें और विष्णु की उपासना, आदित्य हृदय स्तोत्र आदि पाठ कर हवन करें।',
            'en': 'Collect money from family members and perform a yajna (fire ritual); worship Lord Vishnu and recite Aditya Hridaya Stotra with havan.',
        },
    },
    'Moon': {
        'planet': 'Moon',
        'houses': [4],
        'debt_planets': ['Ketu'],
        'description': 'Moon in 4th house with Ketu indicates Pitri Rin',
        'symptoms': {
            'as': 'চন্দ্ৰৰ পিতৃ ঋণত জাতকে মাতৃ বা মাতৃসম স্ত্ৰীৰ লগত বেয়া ব্যৱহাৰ কৰে, পত্নীৰ সন্তান জন্ম হ\'লে পিতৃ-মাতৃৰ পৰা আঁতৰি থাকে, মাতৃ দুখী হ\'লে অৱহেলা কৰে, ঘৰৰ ওচৰৰ কুঁৱাত আৱৰ্জনা বা লেতেৰা পানী পেলায়।',
            'bn': 'চন্দ্রের পিতৃ ঋণে জাতক মাতা বা মাতাসম স্ত্রীর সাথে খারাপ ব্যবহার করে, পত্নীর সন্তান জন্ম হলে পিতা-মাতা থেকে দূরে থাকে, মাতা দুঃখী হলে অবহেলা করে, বাড়ির কাছের কুয়ায় আবর্জনা বা নোংরা জল ফেলে।',
            'hi': 'चंद्र के पितृ ऋण में जातक माता या मातृसम स्त्री से बुरा व्यवहार करता है, पत्नी के संतान जन्म होने पर माता-पिता से दूर रहता है, माता दुखी हो तो उपेक्षा करता है, घर के पास के कुएं में कूड़ा या गंदा पानी डालता है।',
            'en': 'In Moon\'s Pitri Rin, the native mistreats the mother or mother-like woman, stays away from parents after wife\'s childbirth, neglects a sorrowful mother, and throws dirt or dirty water into a nearby well.',
        },
        'remedy': {
            'as': 'পৰিয়ালৰ মানুহৰ পৰা চাউল আৰু ৰূপ লৈ পানীত উটুৱাই দিব লাগে।',
            'bn': 'পরিবারের মানুষের থেকে চাল এবং রূপা নিয়ে জলে ভাসিয়ে দিতে হবে।',
            'hi': 'परिवार के लोगों से चावल और चांदी लेकर जल में बहा दें।',
            'en': 'Take rice and silver from family members and float them in flowing water.',
        },
    },
    'Venus': {
        'planet': 'Venus',
        'houses': [2, 7],
        'debt_planets': ['Sun', 'Rahu', 'Ketu'],
        'description': 'Venus in 2nd or 7th house with Sun, Rahu, or Ketu indicates Pitri Rin',
        'symptoms': {
            'as': 'শুক্ৰৰ পিতৃ ঋণত জাতকে স্ত্ৰীক (সন্তান জন্ম হ\'লে বা সন্তান জন্মৰ সময়ত) লোভৰ বশৱৰ্তী হৈ হত্যা কৰে আৰু দাঁত থকা জন্তু পোহাৰ বাবে পৰিয়ালৰ মাজত ঘৃণাৰ সৃষ্টি কৰে।',
            'bn': 'শুক্রের পিতৃ ঋণে জাতক স্ত্রীকে (সন্তান জন্ম হলে বা জন্মের সময়ে) লোভের বশবর্তী হয়ে হত্যা করে এবং দাঁত থাকা জন্তু পোষার জন্য পরিবারে ঘৃণা সৃষ্টি করে।',
            'hi': 'शुक्र के पितृ ऋण में जातक पत्नी का (संतान जन्म होने पर या जन्म के समय) लोभवश हत्या करता है और दाँत वाले जानवर पालने से परिवार में घृणा पैदा करता है।',
            'en': 'In Venus\'s Pitri Rin, the native may harm the wife (at childbirth or during delivery) out of greed, and creates family hatred by keeping toothed animals as pets.',
        },
        'remedy': {
            'as': 'এশৰ পৰা দুশ গৰুক (যিবোৰ অংগহীন নহয়) কেঁচা ঘাঁহ বা সম্পূৰ্ণ আহাৰ খুৱালে এই দোষ নাশ হয়।',
            'bn': 'একশ থেকে দুইশ গরুক (যেগুলো অঙ্গহীন নয়) কাঁচা ঘাস বা সম্পূর্ণ আহার খাওয়ালে এই দোষ নশ হয়।',
            'hi': 'एक सौ से दो सौ गायों को (जो अंगहीन नहीं हैं) कच्चा घास या पूरा आहार खिलाने से यह दोष नष्ट होता है।',
            'en': 'Feed 100 to 200 cows (those that are not disabled) with raw grass or complete meals; this destroys the dosha.',
        },
    },
    'Mars': {
        'planet': 'Mars',
        'houses': [1, 8],
        'debt_planets': ['Mercury', 'Ketu'],
        'description': 'Mars in 1st or 8th house with Mercury or Ketu indicates Pitri Rin (two types: auspicious and inauspicious)',
        'symptoms': {
            'as': 'মংগল (শুভ) পিতৃ ঋণত জাতকে মিত্ৰ, বন্ধু, সহপাঠী আদিৰ ওপৰত আক্ৰমণ কৰে, ভিনিহিয়েকক বিহ দিয়ে, পকা শস্যত জুই লগাই দিয়ে, কাৰোবাৰ ভাল কাম নষ্ট কৰে আৰু আত্মীয়ৰ প্ৰতি ঘৃণাৰ ভাৱ ৰাখে। মংগল (অশুভ) পিতৃ ঋণত কাৰোবাৰ ঘৰত যাদু-টোনা কৰোৱা, গাখীৰতী জন্তু হত্যা কৰা বা কৰোৱা আৰু দিন-উৎসৱৰ আনন্দৰ পৰা আঁতৰি থকা বা ঘৃণা কৰা হয়।',
            'bn': 'মঙ্গল (শুভ) পিতৃ ঋণে জাতক বন্ধু, সহপাঠী ইত্যাদির ওপর আক্রমণ করে, ভিনিহিয়েকক বিষ দেয়, পাকা শস্যে আগুন লাগিয়ে দেয়, কারও ভালো কাজ নষ্ট করে এবং আত্মীয়দের প্রতি ঘৃণা রাখে। মঙ্গল (অশুভ) পিতৃ ঋণে কারও বাড়িত জাদু-টোনা করায়, দুগ্ধবতী জন্তু হত্যা করে বা করায় এবং উৎসবের আনন্দ থেকে দূরে থাকে বা ঘৃণা করে।',
            'hi': 'मंगल (शुभ) पितृ ऋण में जातक मित्र, बंधु, सहपाठी आदि पर आक्रमण करता है, बहिनी-बहनोई को जहर देता है, पकी फसल में आग लगाता है, किसी का अच्छा काम बिगाड़ता है और रिश्तेदारों से घृणा रखता है। मंगल (अशुभ) पितृ ऋण में किसी के घर में जादू-टोना करवाता है, दूध देने वाले जानवर की हत्या करता या करवाता है और उत्सव के आनंद से दूर रहता या घृणा करता है।',
            'en': 'Mars (auspicious) Pitri Rin: native attacks friends/classmates, poisons brother-in-law, burns ripe crops, ruins others\' good work, hates relatives. Mars (inauspicious) Pitri Rin: native gets black magic done at someone\'s house, kills or causes killing of milch animals, and shuns festival joy.',
        },
        'remedy': {
            'as': 'এই ধৰণৰ পিতৃ ঋণৰ প্ৰতিকাৰৰ বাবে জাতকে নিজৰ পৰিয়ালৰ পৰা টকা সংগ্ৰহ কৰি শ্ৰমিকক দান কৰিব লাগে।',
            'bn': 'এই ধরনের পিতৃ ঋণের প্রতিকারের জন্য জাতক নিজের পরিবার থেকে টাকা সংগ্রহ করে শ্রমিককে দান করতে হবে।',
            'hi': 'इस प्रकार के पितृ ऋण के प्रतिकार हेतु जातक अपने परिवार से धन एकत्र कर श्रमिकों को दान करें।',
            'en': 'For this Pitri Rin remedy, collect money from family and donate to laborers.',
        },
    },
    'Mercury': {
        'planet': 'Mercury',
        'houses': [3, 6],
        'debt_planets': ['Moon'],
        'description': 'Mercury in 3rd or 6th house with Moon indicates Pitri Rin',
        'symptoms': {
            'as': 'বুধৰ পিতৃ ঋণত জাতকে কোনো বিবাহিতা স্ত্ৰী বা ভনীয়েকক হত্যা কৰা বা কৰোৱা অথবা তেওঁৰ ওপৰত অত্যাচাৰ কৰা আৰু নিষ্পাপ শিশুক চুৰি কৰি বিক্ৰী কৰা বা লোভত শিশু সালসলনি কৰা, যাৰ ৰহস্য পৃথিৱীত কোনেও নাজানে।',
            'bn': 'বুধের পিতৃ ঋণে জাতক কোনো বিবাহিতা স্ত্রী বা বোনকে হত্যা করে বা করায় অথবা তার ওপর অত্যাচার করে এবং নিষ্পাপ শিশুকে চুরি করে বিক্রি করে বা লোভে শিশু বিনিময় করে, যার রহস্য পৃথিবীতে কেউ জানে না।',
            'hi': 'बुध के पितृ ऋण में जातक किसी विवाहिता स्त्री या बहन की हत्या करता या करवाता है या उस पर अत्याचार करता है और निष्पाप शिशु को चुराकर बेचता या लोभ में शिशु विनिमय करता है, जिसका रहस्य दुनिया में कोई नहीं जानता।',
            'en': 'In Mercury\'s Pitri Rin, the native kills or causes killing of a married woman or sister, or tortures her, and steals and sells innocent children or exchanges them for greed — a mystery no one in the world knows.',
        },
        'remedy': {
            'as': 'পৰিয়ালৰ পৰা হালধীয়া কড়ি সংগ্ৰহ কৰি একেলগে থৈ জ্বলাই দিব লাগে আৰু সেই ছাই পানীত উটুৱাই দিব লাগে।',
            'bn': 'পরিবার থেকে হলুদ কড়ি সংগ্রহ করে একসঙ্গে রেখে জ্বালিয়ে দিতে হবে এবং সেই ছাই জলে ভাসিয়ে দিতে হবে।',
            'hi': 'परिवार से हल्दी की कड़ी इकट्ठा कर एक साथ रखकर जला दें और उस राख को जल में बहा दें।',
            'en': 'Collect turmeric roots (kadi) from the family, burn them together, and float the ashes in flowing water.',
        },
    },
    'Saturn': {
        'planet': 'Saturn',
        'houses': [10, 11],
        'debt_planets': ['Sun', 'Moon'],
        'description': 'Saturn in 10th or 11th house with Sun or Moon indicates Pitri Rin',
        'symptoms': {
            'as': 'শনি গ্ৰহৰ পিতৃ ঋণত জীৱ-হত্যা কৰা বা শনিৰ বস্তু আৰু সামগ্ৰী প্ৰতাৰণাৰে লোৱা বা সলনি কৰা, ঘৰৰ মূল দুৱাৰ দক্ষিণ দিশত থকা, নিসন্তান ব্যক্তিৰ পৰা ঘৰ কিনি থকা, কুঁৱা বন্ধ কৰা বা কুঁৱাৰ ওপৰত ছাদ দি ঘৰ বনাই থকা আদি হয়।',
            'bn': 'শনি গ্রহের পিতৃ ঋণে জীব-হত্যা করা বা শনির বস্তু ও সামগ্রী প্রতারণায় নেওয়া বা বদলানো, ঘরের মূল দরজা দক্ষিণ দিকে থাকা, নিঃসন্তান ব্যক্তির থেকে বাড়ি কেনা, কুয়া বন্ধ করা বা কুয়ার উপর ছাদ দিয়ে ঘর বানানো ইত্যাদি হয়।',
            'hi': 'शनि ग्रह के पितृ ऋण में जीव-हत्या करना या शनि की वस्तु व सामग्री धोखे से लेना या बदलना, घर का मुख्य दरवाजा दक्षिण दिशा में होना, निःसंतान व्यक्ति से घर खरीदना, कुआं बंद करना या कुएं पर छत डालकर घर बनाना आदि होता है।',
            'en': 'In Saturn\'s Pitri Rin: killing living beings, taking or exchanging Saturn-related items by deceit, main door facing south, buying a house from a childless person, closing a well or building a house over a well.',
        },
        'remedy': {
            'as': 'এশটা মাছক (যিবোৰ ক\'লা ৰঙৰ) আটাৰ লাডু বনাই খুৱাব লাগে।',
            'bn': 'একশটা মাছক (যেগুলো কালো রঙের) আটার লাড্ডু বানিয়ে খাওয়াতে হবে।',
            'hi': 'एक सौ मछलियों को (जो काले रंग की हों) आटे का लड्डू बनाकर खिलाएं।',
            'en': 'Feed 100 black-colored fish by making flour laddus (balls) for them.',
        },
    },
    'Rahu': {
        'planet': 'Rahu',
        'houses': [12],
        'debt_planets': ['Sun', 'Venus', 'Mars'],
        'description': 'Rahu in 12th house with Sun, Venus, or Mars indicates Pitri Rin',
        'symptoms': {
            'as': 'ৰাহুৰ পিতৃ ঋণত জাতকে শহুৰেকৰ ঘৰ বা পৃথিৱীৰ পৰা প্ৰতাৰণা, আনৰ পৰিয়াল বা ব্যৱসায় ধ্বংস কৰা, দুৱাৰদলিৰ (চৌকাঠ) তলেৰে ঘৰৰ লেতেৰা পানী ওলোৱা, ঘৰত দক্ষিণ দিশৰ বেৰৰ সৈতে উৰুখা বা শ্মশান বা মৰাঘৰ থকা বা ধোঁৱাৰ ব্যৱসায় হোৱা আদি অন্তৰ্ভুক্ত।',
            'bn': 'রাহুর পিতৃ ঋণে জাতক শ্বশুরের বাড়ি বা পৃথিবী থেকে প্রতারণা, অন্যের পরিবার বা ব্যবসায় ধ্বংস করা, দোরগোড়ার (চৌকাঠ) নিচ থেকে ঘরের নোংরা জল বেরোনো, ঘরে দক্ষিণ দিকের দেয়ালের সাথে মূত্রাশয় বা শ্মশান বা মরাঘর থাকা বা ধোঁয়ার ব্যবসায় হওয়া ইত্যাদি অন্তর্ভুক্ত।',
            'hi': 'राहु के पितृ ऋण में जातक ससुराल या पृथ्वी से धोखा, दूसरों के परिवार या व्यवसाय नष्ट करना, चौखट के नीचे से घर का गंदा पानी निकलना, घर में दक्षिण दिशा की दीवार के साथ मूत्राशय या श्मशान या मराघर होना या धुएं का व्यवसाय होना आदि शामिल।',
            'en': 'In Rahu\'s Pitri Rin: deceiving in-laws or the world, destroying others\' family or business, dirty water flowing under the threshold, a toilet/cremation/mortuary attached to the south wall, or a smoke-related business.',
        },
        'remedy': {
            'as': 'পৰিয়ালৰ পৰা নাৰিকল লৈ পানীত উটুৱাই দিব লাগে।',
            'bn': 'পরিবার থেকে নারকেল নিয়ে জলে ভাসিয়ে দিতে হবে।',
            'hi': 'परिवार से नारियल लेकर जल में बहा दें।',
            'en': 'Take a coconut from the family and float it in flowing water.',
        },
    },
    'Ketu': {
        'planet': 'Ketu',
        'houses': [6],
        'debt_planets': ['Moon', 'Mars'],
        'description': 'Ketu in 6th house with Moon or Mars indicates Pitri Rin',
        'symptoms': {
            'as': 'কেতুৰ পিতৃ ঋণত কুকুৰ, ফকীৰ বা মহাত্মাক কষ্ট দিয়া, কোনো ল\'ৰা বা কুকুৰক বৰ্বাদ কৰা, লোভত আনৰ পৰিয়াল ধ্বংস কৰা আদি হয়।',
            'bn': 'কেতুর পিতৃ ঋণে কুকুর, ফকির বা মহাত্মাকে কষ্ট দেওয়া, কোনও ছেলে বা কুকুরকে বরবাদ করা, লোভে অন্যের পরিবার ধ্বংস করা ইত্যাদি হয়।',
            'hi': 'केतु के पितृ ऋण में कुत्ते, फकीर या महात्मा को कष्ट देना, किसी लड़के या कुत्ते को बर्बाद करना, लोभ में दूसरों के परिवार नष्ट करना आदि होता है।',
            'en': 'In Ketu\'s Pitri Rin: troubling dogs, fakirs, or holy men, ruining a boy or a dog, destroying others\' families out of greed.',
        },
        'remedy': {
            'as': 'এশটা কুকুৰক শুদ্ধ আহাৰ দিব লাগে আৰু নিজৰ ঘৰৰ বাওঁফালে থকা বিধৱা স্ত্ৰীৰ পৰা আশীৰ্বাদ ল\'ব লাগে। তেওঁক যিমান পাৰি সহায় কৰিব লাগে।',
            'bn': 'একশটা কুকুরকে পবিত্র আহার দিতে হবে এবং নিজের বাড়ির বাঁদিকে থাকা বিধবা স্ত্রীর থেকে আশীর্বাদ নিতে হবে। তাকে যত্ন সহকারে সাহায্য করতে হবে।',
            'hi': 'एक सौ कुत्तों को शुद्ध आहार दें और अपने घर के बाएँ तरफ रहने वाली विधवा स्त्री से आशीर्वाद लें। उनकी यथाशक्ति सहायता करें।',
            'en': 'Feed 100 dogs with pure food and take blessings from a widow living to the left of your house. Help her as much as possible.',
        },
    },
}

# Upay (Remedies) database
UPAY_DATABASE = {
    'Sun': {
        'problem_houses': [6, 8, 12],
        'remedies': [
            "Offer water to the rising Sun every morning",
            "Donate wheat, jaggery, and copper on Sunday",
            "Serve your father and elders with respect",
            "Keep a copper vessel filled with water at home",
            "Avoid alcohol and non-vegetarian food on Sundays",
        ]
    },
    'Moon': {
        'problem_houses': [6, 8, 12],
        'remedies': [
            "Offer milk to Lord Shiva on Monday",
            "Donate rice, milk, and silver on Monday",
            "Serve your mother with devotion",
            "Keep a silver glass filled with water at bedside",
            "Feed cows with green grass regularly",
        ]
    },
    'Mars': {
        'problem_houses': [3, 6, 11],
        'remedies': [
            "Offer red flowers to Lord Hanuman on Tuesday",
            "Donate red lentils (masoor dal) and red cloth on Tuesday",
            "Serve your siblings and avoid conflicts with them",
            "Bury a red stone in the south direction of your property",
            "Fast on Tuesdays if possible",
        ]
    },
    'Mercury': {
        'problem_houses': [2, 5, 9],
        'remedies': [
            "Offer green moong dal to Lord Vishnu on Wednesday",
            "Donate green items, books, and stationery to students",
            "Serve your maternal uncle/aunt with respect",
            "Keep a green plant (Tulsi) at home and water it daily",
            "Feed green fodder to cows on Wednesday",
        ]
    },
    'Jupiter': {
        'problem_houses': [3, 6, 11],
        'remedies': [
            "Offer yellow flowers and chana dal to Lord Vishnu on Thursday",
            "Donate yellow items, turmeric, and books to Brahmins",
            "Serve your teachers and gurus with devotion",
            "Keep a yellow topaz (Pukhraj) or wear yellow clothes on Thursday",
            "Never disrespect any religious scripture or elder",
        ]
    },
    'Venus': {
        'problem_houses': [6, 8, 12],
        'remedies': [
            "Offer white flowers and rice to Goddess Lakshmi on Friday",
            "Donate white items, curd, and perfume to women in need",
            "Serve your wife and maintain marital harmony",
            "Keep a silver item or white sandalwood at home",
            "Feed sweet food to young girls on Friday",
        ]
    },
    'Saturn': {
        'problem_houses': [1, 4, 7],
        'remedies': [
            "Offer mustard oil and black sesame to Lord Shani on Saturday",
            "Donate black items, iron, and blankets to the poor",
            "Serve the elderly, disabled, and laborers with compassion",
            "Light a mustard oil lamp under a Peepal tree on Saturday",
            "Never disrespect any laborer or servant",
        ]
    },
    'Rahu': {
        'problem_houses': [3, 6, 11],
        'remedies': [
            "Offer blue flowers and coconut to Lord Bhairav on Saturday",
            "Donate blue items, blankets, and radish to the poor",
            "Keep a piece of coal or a blue thread at home",
            "Avoid alcohol, gambling, and non-vegetarian food",
            "Feed stray dogs regularly",
        ]
    },
    'Ketu': {
        'problem_houses': [3, 6, 11],
        'remedies': [
            "Offer multi-colored flowers to Lord Ganesha on Tuesday",
            "Donate sesame seeds, blankets, and mixed grains to the poor",
            "Keep a piece of sandalwood or a brown stone at home",
            "Feed stray cats and dogs regularly",
            "Practice meditation and spiritual activities daily",
        ]
    },
}


# ═══════════════════════════════════════════
#  CORE CALCULATION FUNCTIONS
# ═══════════════════════════════════════════

def get_lal_kitab_house(planet_rashi_index):
    """
    In Lal Kitab, 1st house is ALWAYS Aries (Mesh, index 0).
    So a planet's Lal Kitab house = planet's rashi index + 1.
    
    Args:
        planet_rashi_index: 0-based rashi index (0=Aries, 11=Pisces)
    Returns:
        1-based house number (1-12)
    """
    return planet_rashi_index + 1


def get_lal_kitab_rashi(house_number):
    """
    Get the rashi for a given Lal Kitab house.
    House 1 = Aries (0), House 2 = Taurus (1), etc.
    
    Args:
        house_number: 1-based house number (1-12)
    Returns:
        0-based rashi index (0-11)
    """
    return (house_number - 1) % 12


def calculate_teewa(planet_rashis):
    """
    Calculate the Teewa (Base Kundli) from actual planetary rashis.
    
    In Lal Kitab, the chart is drawn with Aries always as the 1st house.
    Planets are placed in houses based on their actual rashi positions.
    
    Args:
        planet_rashis: dict mapping planet name -> rashi index (0-11)
    Returns:
        dict with house placements and chart data
    """
    teewa = {}
    for planet, rashi_index in planet_rashis.items():
        house = get_lal_kitab_house(rashi_index)
        teewa[planet] = {
            'rashi': rashi_index,
            'rashi_name': RASHI_NAMES[rashi_index],
            'house': house,
        }
    return teewa


def calculate_varshphal(teewa, age):
    """
    Calculate Varshphal (Annual chart) based on age.
    
    In Lal Kitab Varshphal, each planet moves forward by a specific number
    of houses per year. The movement varies by planet:
    - Sun: 1 house per year
    - Moon: 1 house per ~2.5 days (very fast, ~146 houses/year → effective 2 houses/year)
    - Mars: 1 house per ~45 days
    - Mercury: 1 house per ~30 days
    - Jupiter: 1 house per ~1 year (slowest)
    - Venus: 1 house per ~30 days
    - Saturn: 1 house per ~2.5 years (slow)
    - Rahu/Ketu: 1 house per ~1.5 years (retrograde motion)
    
    Traditional simplified approach:
    - All planets move forward by (age % 12) houses from teewa position
    - This gives the annual chart for the current year of life
    
    Args:
        teewa: dict from calculate_teewa()
        age: float age of the person
    Returns:
        dict with varshphal house placements and detailed analysis
    """
    varshphal = {}
    age_int = int(age)
    advance = age_int % 12
    
    # Planet-specific annual movements (houses per year)
    planet_speeds = {
        'Sun': 1.0,
        'Moon': 2.0,
        'Mars': 0.75,
        'Mercury': 1.0,
        'Jupiter': 0.5,
        'Venus': 1.0,
        'Saturn': 0.4,
        'Rahu': -0.6,   # Retrograde
        'Ketu': -0.6,   # Retrograde
    }
    
    # Varshphal house meanings (what each house signifies in annual chart)
    varshphal_house_meanings = {
        1: 'Self, health, personality for the year',
        2: 'Wealth, family, speech, financial gains',
        3: 'Siblings, courage, short travels, communication',
        4: 'Mother, home, property, domestic peace, vehicles',
        5: 'Children, education, romance, creativity, speculation',
        6: 'Health issues, enemies, debts, competition, service',
        7: 'Spouse, partnerships, business, marriage matters',
        8: 'Sudden events, inheritance, secrets, transformation',
        9: 'Fortune, dharma, father, long journeys, higher learning',
        10: 'Career, karma, fame, public image, profession',
        11: 'Income, gains, fulfillment of desires, elder siblings',
        12: 'Expenses, losses, foreign travel, isolation, spirituality',
    }
    
    # Planet effects in varshphal houses
    planet_house_effects = {
        'Sun': {
            1: 'Strong leadership and confidence this year. Good for career.',
            2: 'Financial gains through authority. Watch speech.',
            3: 'Courage and initiative in communication. Sibling support.',
            4: 'Property matters come to focus. Mother\'s health needs attention.',
            5: 'Creative success. Children bring joy. Romantic opportunities.',
            6: 'Victory over enemies. Health needs care. Legal matters resolve.',
            7: 'Partnership gains. Marriage harmony. Business success.',
            8: 'Sudden transformations. Inheritance possible. Research success.',
            9: 'Fortune rises. Father\'s blessings. Long journeys beneficial.',
            10: 'Career peak. Recognition and fame. Authority positions.',
            11: 'Income increases. Desires fulfilled. Social circle expands.',
            12: 'Expenses rise. Foreign connections. Spiritual growth.',
        },
        'Moon': {
            1: 'Emotional year. Public recognition. Health fluctuations.',
            2: 'Family wealth grows. Emotional spending. Nurturing speech.',
            3: 'Short trips beneficial. Writing success. Sibling harmony.',
            4: 'Domestic happiness. Property gains. Mother\'s support.',
            5: 'Creative inspiration. Children\'s success. Romantic year.',
            6: 'Health sensitivity. Workplace challenges. Service orientation.',
            7: 'Marriage focus. Public partnerships. Emotional bonding.',
            8: 'Emotional depth. Hidden matters surface. Intuitive insights.',
            9: 'Spiritual journeys. Higher learning. Guru\'s blessings.',
            10: 'Public popularity. Career changes. Reputation grows.',
            11: 'Social gains. Friends support. Desires manifest.',
            12: 'Foreign travel. Spiritual retreat. Expenses on comfort.',
        },
        'Mars': {
            1: 'Energetic year. New initiatives. Watch aggression.',
            2: 'Assertive about finances. Family debates. Quick earnings.',
            3: 'Courageous communication. Sibling competition. Short trips.',
            4: 'Property disputes possible. Home renovations. Mother\'s health.',
            5: 'Competitive success. Sports achievements. Romantic passion.',
            6: 'Victory over enemies. Health recovery. Legal wins.',
            7: 'Partnership conflicts. Passionate marriage. Business competition.',
            8: 'Sudden events. Research breakthroughs. Inheritance matters.',
            9: 'Adventurous travel. Fortune through courage. Father debates.',
            10: 'Career aggression. Leadership roles. Professional wins.',
            11: 'Income through effort. Goal achievement. Friend competition.',
            12: 'Foreign ventures. Expenses on travel. Spiritual warrior.',
        },
        'Mercury': {
            1: 'Intellectual year. Communication success. Quick thinking.',
            2: 'Business profits. Smart investments. Family communication.',
            3: 'Writing success. Sibling harmony. Short trips multiply.',
            4: 'Home office success. Property documents. Mother\'s wisdom.',
            5: 'Creative writing. Children\'s education. Intellectual romance.',
            6: 'Health analysis. Workplace communication. Debt resolution.',
            7: 'Business partnerships. Marriage communication. Contract success.',
            8: 'Research success. Secret knowledge. Analytical depth.',
            9: 'Higher education. Teaching success. Long journeys.',
            10: 'Career through communication. Media success. Professional skills.',
            11: 'Network gains. Social media success. Friend circles grow.',
            12: 'Foreign study. Spiritual knowledge. Expenses on education.',
        },
        'Jupiter': {
            1: 'Blessed year. Wisdom grows. Health improves.',
            2: 'Financial prosperity. Family blessings. Charitable speech.',
            3: 'Sibling support. Courage through wisdom. Short pilgrimages.',
            4: 'Property gains. Home expansion. Mother\'s blessings.',
            5: 'Children\'s success. Higher creativity. Spiritual romance.',
            6: 'Health improvement. Enemy reconciliation. Service through wisdom.',
            7: 'Marriage blessings. Business expansion. Wise partnerships.',
            8: 'Inheritance gains. Spiritual transformation. Research wisdom.',
            9: 'Fortune peaks. Guru\'s blessings. Long pilgrimages.',
            10: 'Career growth. Professional respect. Ethical leadership.',
            11: 'Income expansion. Wish fulfillment. Wise friendships.',
            12: 'Spiritual liberation. Foreign blessings. Charitable expenses.',
        },
        'Venus': {
            1: 'Attractive year. Personal beauty. Artistic expression.',
            2: 'Luxury gains. Family harmony. Sweet speech.',
            3: 'Artistic communication. Sibling harmony. Short pleasure trips.',
            4: 'Home beautification. Property luxury. Mother\'s comfort.',
            5: 'Romantic year. Creative arts. Children\'s joy.',
            6: 'Health through beauty. Workplace harmony. Debt through luxury.',
            7: 'Marriage bliss. Business partnerships. Social charm.',
            8: 'Hidden pleasures. Inheritance through relationships. Artistic depth.',
            9: 'Fortune through arts. Long romantic journeys. Guru\'s grace.',
            10: 'Career in arts. Public admiration. Professional charm.',
            11: 'Income through arts. Social popularity. Desires fulfilled.',
            12: 'Foreign pleasures. Spiritual through art. Expenses on luxury.',
        },
        'Saturn': {
            1: 'Disciplined year. Personal growth through hardship. Health caution.',
            2: 'Slow financial growth. Family responsibility. Careful speech.',
            3: 'Patient communication. Sibling responsibility. Hard work travels.',
            4: 'Property responsibility. Home discipline. Mother\'s health care.',
            5: 'Children\'s discipline. Serious creativity. Delayed romance.',
            6: 'Health discipline. Enemy defeat. Debt repayment.',
            7: 'Marriage commitment. Business patience. Long-term partnerships.',
            8: 'Transformation through discipline. Research patience. Inheritance delays.',
            9: 'Fortune through hard work. Long disciplined journeys. Father\'s wisdom.',
            10: 'Career through perseverance. Professional respect slowly. Authority.',
            11: 'Income through hard work. Patient gains. Mature friendships.',
            12: 'Foreign discipline. Spiritual austerity. Controlled expenses.',
        },
        'Rahu': {
            1: 'Ambitious year. Unconventional approach. Identity shifts.',
            2: 'Sudden financial changes. Family illusions. Unusual speech.',
            3: 'Unconventional communication. Sibling surprises. Bold travels.',
            4: 'Home changes. Property illusions. Mother\'s unconventional care.',
            5: 'Unusual creativity. Children surprises. Intense romance.',
            6: 'Enemy confusion. Health mysteries. Debt through speculation.',
            7: 'Unconventional partnerships. Marriage surprises. Foreign spouse.',
            8: 'Sudden transformations. Occult research. Unexpected inheritance.',
            9: 'Foreign fortune. Unconventional wisdom. Long mysterious journeys.',
            10: 'Career through innovation. Public fame sudden. Professional risks.',
            11: 'Sudden income. Unusual social circles. Desires fulfilled unexpectedly.',
            12: 'Foreign settlement. Spiritual through unconventional. Expenses on foreign.',
        },
        'Ketu': {
            1: 'Spiritual year. Detachment from self. Intuitive insights.',
            2: 'Simple finances. Family detachment. Silent speech.',
            3: 'Intuitive communication. Sibling distance. Spiritual short trips.',
            4: 'Home simplicity. Property detachment. Mother\'s spirituality.',
            5: 'Spiritual creativity. Children\'s wisdom. Detached romance.',
            6: 'Health through spirituality. Enemy dissolution. Karmic debt resolution.',
            7: 'Spiritual partnerships. Marriage detachment. Business dissolution.',
            8: 'Deep transformation. Spiritual research. Moksha inclination.',
            9: 'Spiritual fortune. Guru\'s grace. Pilgrimage journeys.',
            10: 'Career through spirituality. Public service. Professional detachment.',
            11: 'Spiritual gains. Detached friendships. Liberation from desires.',
            12: 'Complete liberation. Foreign spirituality. Expenses on pilgrimage.',
        },
    }
    
    for planet, data in teewa.items():
        # Calculate planet-specific advance
        speed = planet_speeds.get(planet, 1.0)
        planet_advance = int((age_int * speed) % 12)
        new_house = ((data['house'] - 1 + planet_advance) % 12) + 1
        new_rashi = get_lal_kitab_rashi(new_house)
        
        # Get effect for this planet in this house
        effects = planet_house_effects.get(planet, {})
        effect = effects.get(new_house, f'{planet} in house {new_house} brings its natural results for this year.')
        
        varshphal[planet] = {
            'house': new_house,
            'rashi': new_rashi,
            'rashi_name': RASHI_NAMES[new_rashi],
            'original_house': data['house'],
            'houses_moved': planet_advance,
            'speed': speed,
            'house_meaning': varshphal_house_meanings.get(new_house, ''),
            'effect': effect,
        }
    
    return varshphal


def determine_chart_type(teewa, lang='as'):
    """
    Determine the Lal Kitab chart type with detailed predictions.
    
    Types:
    - Dharmi Teewa: Jupiter in house 1, 5, or 9
    - Andha Teewa: Sun in house 1
    - Nabalig Teewa: Mercury in house 1
    - Ratandh Teewa: Saturn, Rahu, or Ketu in house 1
    - Samanya Teewa: None of the above
    
    Args:
        teewa: dict from calculate_teewa()
        lang: language code for predictions (as/bn/hi/en)
    Returns:
        list of dicts with chart type info and predictions
    """
    chart_types = []
    
    # Detailed predictions for each chart type in 4 languages
    chart_type_predictions = {
        'Dharmi Teewa': {
            'as': {
                'meaning': 'ধাৰ্মিক টীৱা এক অতি শুভ কুণ্ডলী। এই কুণ্ডলীৰ জাতক ধৰ্মপৰায়ণ, ন্যায়পৰায়ণ আৰু সত্যবাদী হয়। জীৱনত ধৰ্ম আৰু আধ্যাত্মিকতাৰ প্ৰতি গভীৰ আকৰ্ষণ থাকে।',
                'prediction': 'বৃহস্পতি গ্ৰহে লগ্ন, পঞ্চম বা নৱম ঘৰত অৱস্থান কৰাৰ বাবে এই কুণ্ডলী ধাৰ্মিক টীৱা ৰূপে পৰিচিত। ইয়াৰ জাতক/জাতিকাৰ জীৱনত ধৰ্ম, ন্যায় আৰু সত্যৰ প্ৰভাৱ অতি বেছি। তেওঁলোক স্বভাৱতে পৰোপকাৰী, দানশীল আৰু গুৰুজনৰ প্ৰতি শ্ৰদ্ধাশীল হয়। কৰ্মক্ষেত্ৰত তেওঁলোকে সততাৰে সফলতা লাভ কৰে। জীৱনৰ শেষৰ ফালে আধ্যাত্মিকতাৰ প্ৰতি আকৰ্ষিত হয়। বৃহস্পতিৰ কৃপাত তেওঁলোকৰ জীৱনত ধন-সম্পত্তিৰ অভাৱ নহয়। সন্তানসকলো গুণৱান আৰু আজ্ঞাকাৰী হয়। পৰিয়ালত শান্তি বিৰাজ কৰে। এই কুণ্ডলীৰ জাতকে কেতিয়াও অসৎ উপায়ে ধন উপাৰ্জন নকৰে। সমাজত তেওঁলোকৰ সন্মান আৰু প্ৰতিপত্তি থাকে।',
                'remedy': 'প্ৰতিদিনে পূজা-পাঠ কৰক। বৃহস্পতিবাৰে বিষ্ণু মন্দিৰত হালধীয়া ফুল অৰ্পণ কৰক। গুৰুজনৰ সেৱা কৰক। ধৰ্মগ্ৰন্থ পাঠ কৰক। দান-দক্ষিণা কৰক।',
            },
            'bn': {
                'meaning': 'ধার্মিক টীওয়া এক অতি শুভ কুণ্ডলী। এই কুণ্ডলীর জাতক ধর্মপরায়ণ, ন্যায়পরায়ণ এবং সত্যবাদী হন। জীবনে ধর্ম এবং আধ্যাত্মিকতার প্রতি গভীর আকর্ষণ থাকে।',
                'prediction': 'বৃহস্পতি গ্রহ লগ্ন, পঞ্চম বা নবম ঘরে অবস্থানের কারণে এই কুণ্ডলী ধার্মিক টীওয়া রূপে পরিচিত। এর জাতক/জাতিকার জীবনে ধর্ম, ন্যায় এবং সত্যের প্রভাব অত্যন্ত বেশি। তারা স্বভাবতই পরোপকারী, দানশীল এবং গুরুজনদের প্রতি শ্রদ্ধাশীল হন। কর্মক্ষেত্রে তারা সততার সাথে সফলতা লাভ করেন। জীবনের শেষের দিকে আধ্যাত্মিকতার প্রতি আকৃষ্ট হন। বৃহস্পতির কৃপায় তাদের জীবনে ধন-সম্পত্তির অভাব হয় না। সন্তানেরাও গুণবান এবং আজ্ঞাকারী হয়। পরিবারে শান্তি বিরাজ করে। এই কুণ্ডলীর জাতক কখনও অসৎ উপায়ে অর্থ উপার্জন করেন না। সমাজে তাদের সম্মান এবং প্রতিপত্তি থাকে।',
                'remedy': 'প্রতিদিন পূজা-পাঠ করুন। বৃহস্পতিবারে বিষ্ণু মন্দিরে হলুদ ফুল অর্পণ করুন। গুরুজনদের সেবা করুন। ধর্মগ্রন্থ পাঠ করুন। দান-দক্ষিণা করুন।',
            },
            'hi': {
                'meaning': 'धार्मिक टीवा एक अति शुभ कुंडली है। इस कुंडली के जातक धर्मपरायण, न्यायप्रिय और सत्यवादी होते हैं। जीवन में धर्म और अध्यात्म के प्रति गहरा आकर्षण रहता है।',
                'prediction': 'बृहस्पति ग्रह के लग्न, पंचम या नवम भाव में स्थित होने के कारण यह कुंडली धार्मिक टीवा कहलाती है। इसके जातक/जातिका के जीवन में धर्म, न्याय और सत्य का प्रभाव अत्यधिक होता है। वे स्वभाव से परोपकारी, दानशील और गुरुजनों के प्रति श्रद्धालु होते हैं। कर्मक्षेत्र में वे ईमानदारी से सफलता प्राप्त करते हैं। जीवन के अंतिम चरण में अध्यात्म की ओर आकर्षित होते हैं। बृहस्पति की कृपा से उनके जीवन में धन-संपत्ति की कमी नहीं होती। संतान भी गुणवान और आज्ञाकारी होती है। परिवार में शांति बनी रहती है। इस कुंडली के जातक कभी भी गलत तरीके से धन नहीं कमाते। समाज में उनका सम्मान और प्रतिष्ठा होती है।',
                'remedy': 'प्रतिदिन पूजा-पाठ करें। गुरुवार को विष्णु मंदिर में पीले फूल चढ़ाएं। गुरुजनों की सेवा करें। धर्मग्रंथ पढ़ें। दान-दक्षिणा करें।',
            },
            'en': {
                'meaning': 'Dharmi Teewa is a highly auspicious chart. The native is righteous, just, and truthful. There is a deep attraction towards religion and spirituality in life.',
                'prediction': 'Due to Jupiter being placed in the 1st, 5th, or 9th house, this chart is known as Dharmi Teewa. The native\'s life is strongly influenced by dharma, justice, and truth. They are naturally charitable, generous, and respectful towards elders and gurus. In their career, they achieve success through honesty. Towards the later part of life, they are drawn towards spirituality. By Jupiter\'s grace, there is no shortage of wealth in their life. Children are virtuous and obedient. Peace prevails in the family. The native of this chart never earns money through unfair means. They command respect and prestige in society.',
                'remedy': 'Perform daily prayers. Offer yellow flowers at Vishnu temple on Thursdays. Serve your gurus and elders. Read religious scriptures. Practice charity.',
            },
        },
        'Andha Teewa': {
            'as': {
                'meaning': 'অন্ধ টীৱা এক বিশেষ কুণ্ডলী য\'ত সূৰ্য লগ্নত অৱস্থান কৰে। এই কুণ্ডলীৰ জাতকৰ জীৱনত সত্য-মিছাৰ পাৰ্থক্য বুজিবলৈ কেতিয়াবা অসুবিধা হয়।',
                'prediction': 'সূৰ্য লগ্নত (প্ৰথম ঘৰ) অৱস্থান কৰাৰ বাবে এই কুণ্ডলী অন্ধ টীৱা ৰূপে পৰিচিত। ইয়াৰ জাতক/জাতিকাৰ ব্যক্তিত্ব অতি শক্তিশালী কিন্তু কেতিয়াবা অহংকাৰী হ\'ব পাৰে। তেওঁলোকে নিজৰ ভুল সহজতে দেখিব নোৱাৰে আৰু আনৰ পৰামৰ্শ গ্ৰহণ কৰাত কষ্ট পায়। জীৱনৰ প্ৰাৰম্ভিক অৱস্থাত বহু সংঘৰ্ষৰ সন্মুখীন হ\'ব পাৰে। কিন্তু বয়স বাঢ়াৰ লগে লগে তেওঁলোকে নিজৰ ভুল বুজিব পাৰে আৰু উন্নতি কৰে। পিতৃৰ সৈতে সম্পৰ্ক জটিল হ\'ব পাৰে। চৰকাৰী কাম-কাজত সাৱধানতা অৱলম্বন কৰা উচিত। নম্ৰতা আৰু বিনয়ী স্বভাৱে তেওঁলোকৰ জীৱনৰ বহু সমস্যা সমাধান কৰিব পাৰে।',
                'remedy': 'প্ৰতিদিনে ৰাতিপুৱা সূৰ্যক জল অৰ্পণ কৰক। পিতৃক সন্মান কৰক। অহংকাৰ পৰিহাৰ কৰক। নম্ৰতা অৱলম্বন কৰক। দেওবাৰে ব্ৰত ৰাখক।',
            },
            'bn': {
                'meaning': 'অন্ধ টীওয়া এক বিশেষ কুণ্ডলী যেখানে সূর্য লগ্নে অবস্থান করে। এই কুণ্ডলীর জাতকের জীবনে সত্য-মিথ্যার পার্থক্য বুঝতে কখনও কখনও অসুবিধা হয়।',
                'prediction': 'সূর্য লগ্নে (প্রথম ঘর) অবস্থানের কারণে এই কুণ্ডলী অন্ধ টীওয়া রূপে পরিচিত। এর জাতক/জাতিকার ব্যক্তিত্ব অত্যন্ত শক্তিশালী কিন্তু কখনও কখনও অহংকারী হতে পারেন। তারা নিজের ভুল সহজে দেখতে পান না এবং অন্যের পরামর্শ গ্রহণে কষ্ট পান। জীবনের প্রারম্ভিক অবস্থায় অনেক সংঘর্ষের সম্মুখীন হতে পারেন। কিন্তু বয়স বাড়ার সাথে সাথে তারা নিজের ভুল বুঝতে পারেন এবং উন্নতি করেন। পিতার সাথে সম্পর্ক জটিল হতে পারে। সরকারি কাজে সতর্কতা অবলম্বন করা উচিত। নম্রতা এবং বিনয়ী স্বভাব তাদের জীবনের অনেক সমস্যা সমাধান করতে পারে।',
                'remedy': 'প্রতিদিন সকালে সূর্যকে জল অর্পণ করুন। পিতাকে সম্মান করুন। অহংকার পরিহার করুন। নম্রতা অবলম্বন করুন। রবিবারে উপবাস রাখুন।',
            },
            'hi': {
                'meaning': 'अंध टीवा एक विशेष कुंडली है जहां सूर्य लग्न में स्थित होता है। इस कुंडली के जातक के जीवन में सत्य-असत्य का भेद समझने में कभी-कभी कठिनाई होती है।',
                'prediction': 'सूर्य के लग्न (प्रथम भाव) में स्थित होने के कारण यह कुंडली अंध टीवा कहलाती है। इसके जातक/जातिका का व्यक्तित्व अत्यंत शक्तिशाली होता है लेकिन कभी-कभी अहंकारी हो सकते हैं। वे अपनी गलती आसानी से नहीं देख पाते और दूसरों की सलाह लेने में कठिनाई महसूस करते हैं। जीवन के शुरुआती दौर में कई संघर्षों का सामना करना पड़ सकता है। लेकिन उम्र बढ़ने के साथ वे अपनी गलतियों को समझते हैं और सुधार करते हैं। पिता के साथ संबंध जटिल हो सकते हैं। सरकारी कार्यों में सावधानी बरतनी चाहिए। विनम्रता और सरल स्वभाव उनके जीवन की कई समस्याओं का समाधान कर सकता है।',
                'remedy': 'प्रतिदिन सुबह सूर्य को जल अर्पित करें। पिता का सम्मान करें। अहंकार त्यागें। विनम्रता अपनाएं। रविवार का व्रत रखें।',
            },
            'en': {
                'meaning': 'Andha Teewa is a special chart where the Sun is placed in the lagna. The native may sometimes struggle to distinguish between truth and falsehood.',
                'prediction': 'Due to the Sun being placed in the lagna (1st house), this chart is known as Andha Teewa. The native has a very strong personality but can sometimes be egoistic. They may not easily see their own mistakes and find it difficult to accept advice from others. In the early stages of life, they may face many struggles. But as they age, they understand their mistakes and improve. Relationship with father may be complex. Caution is advised in government-related matters. Humility and a modest nature can solve many of their life problems.',
                'remedy': 'Offer water to the rising Sun every morning. Respect your father. Avoid ego. Practice humility. Observe fast on Sundays.',
            },
        },
        'Nabalig Teewa': {
            'as': {
                'meaning': 'নাবালিগ টীৱা এক বিশেষ কুণ্ডলী য\'ত বুধ গ্ৰহ লগ্নত অৱস্থান কৰে। এই কুণ্ডলীৰ জাতক চিৰযুৱা মনোভাৱৰ আৰু কৌতূহলী হয়।',
                'prediction': 'বুধ গ্ৰহ লগ্নত (প্ৰথম ঘৰ) অৱস্থান কৰাৰ বাবে এই কুণ্ডলী নাবালিগ টীৱা ৰূপে পৰিচিত। ইয়াৰ জাতক/জাতিকাৰ মন সদায় কৌতূহলী আৰু নতুন কথা শিকিবলৈ আগ্ৰহী। তেওঁলোকৰ বুদ্ধি অতি চোকা কিন্তু কেতিয়াবা অপৰিপক্ব সিদ্ধান্ত ল\'ব পাৰে। জীৱনত সঠিক পথ প্ৰদৰ্শনৰ প্ৰয়োজন। শিক্ষাৰ প্ৰতি বিশেষ আকৰ্ষণ থাকে। যোগাযোগ দক্ষতা অতি ভাল। কিন্তু একে সময়তে বহু কাম কৰিবলৈ যোৱাৰ ফলত কোনো কাম সম্পূৰ্ণ নোহোৱাৰ আশংকা থাকে। বয়স বাঢ়াৰ লগে লগে পৰিপক্বতা আহে। মাতৃৰ সৈতে সম্পৰ্কত কিছু জটিলতা থাকিব পাৰে।',
                'remedy': 'বুধবাৰে বিষ্ণু মন্দিৰত সেউজীয়া মুগ দাল অৰ্পণ কৰক। কিতাপ আৰু শিক্ষা সামগ্ৰী দান কৰক। গুৰুজনৰ পৰামৰ্শ লওক। ধৈৰ্য্য ধৰি কাম কৰক। তুলসী গছ ৰুই তাক নিতৌ পানী দিয়ক।',
            },
            'bn': {
                'meaning': 'নাবালিগ টীওয়া এক বিশেষ কুণ্ডলী যেখানে বুধ গ্রহ লগ্নে অবস্থান করে। এই কুণ্ডলীর জাতক চিরতরুণ মনোভাবের এবং কৌতূহলী হন।',
                'prediction': 'বুধ গ্রহ লগ্নে (প্রথম ঘর) অবস্থানের কারণে এই কুণ্ডলী নাবালিগ টীওয়া রূপে পরিচিত। এর জাতক/জাতিকার মন সর্বদা কৌতূহলী এবং নতুন কিছু শিখতে আগ্রহী। তাদের বুদ্ধি অত্যন্ত তীক্ষ্ণ কিন্তু কখনও কখনও অপরিপক্ব সিদ্ধান্ত নিতে পারেন। জীবনে সঠিক পথপ্রদর্শনের প্রয়োজন। শিক্ষার প্রতি বিশেষ আকর্ষণ থাকে। যোগাযোগ দক্ষতা অত্যন্ত ভাল। কিন্তু একই সময়ে অনেক কাজ করতে যাওয়ার ফলে কোনো কাজ সম্পূর্ণ না হওয়ার আশঙ্কা থাকে। বয়স বাড়ার সাথে সাথে পরিপক্বতা আসে। মাতার সাথে সম্পর্কে কিছু জটিলতা থাকতে পারে।',
                'remedy': 'বুধবারে বিষ্ণু মন্দিরে সবুজ মুগ ডাল অর্পণ করুন। বই এবং শিক্ষা সামগ্রী দান করুন। গুরুজনের পরামর্শ নিন। ধৈর্য ধরে কাজ করুন। তুলসী গাছ লাগিয়ে তাকে প্রতিদিন জল দিন।',
            },
            'hi': {
                'meaning': 'नाबालिग टीवा एक विशेष कुंडली है जहां बुध ग्रह लग्न में स्थित होता है। इस कुंडली के जातक चिरयुवा मनोभाव के और जिज्ञासु होते हैं।',
                'prediction': 'बुध ग्रह के लग्न (प्रथम भाव) में स्थित होने के कारण यह कुंडली नाबालिग टीवा कहलाती है। इसके जातक/जातिका का मन सदैव जिज्ञासु और नई चीजें सीखने के लिए उत्सुक रहता है। उनकी बुद्धि अत्यंत तीक्ष्ण होती है लेकिन कभी-कभी अपरिपक्व निर्णय ले सकते हैं। जीवन में सही मार्गदर्शन की आवश्यकता होती है। शिक्षा के प्रति विशेष आकर्षण रहता है। संचार कौशल बहुत अच्छा होता है। लेकिन एक साथ कई काम करने के कारण कोई भी काम पूरा न होने का खतरा रहता है। उम्र बढ़ने के साथ परिपक्वता आती है। माता के साथ संबंधों में कुछ जटिलता हो सकती है।',
                'remedy': 'बुधवार को विष्णु मंदिर में हरी मूंग दाल चढ़ाएं। पुस्तकें और शिक्षा सामग्री दान करें। गुरुजनों की सलाह लें। धैर्य से काम करें। तुलसी का पौधा लगाकर रोज जल दें।',
            },
            'en': {
                'meaning': 'Nabalig Teewa is a special chart where Mercury is placed in the lagna. The native has a youthful, curious nature throughout life.',
                'prediction': 'Due to Mercury being placed in the lagna (1st house), this chart is known as Nabalig Teewa. The native\'s mind is always curious and eager to learn new things. Their intellect is very sharp but they may sometimes make immature decisions. They need proper guidance in life. There is a special attraction towards education. Communication skills are excellent. However, by trying to do too many things at once, there is a risk of not completing any task. Maturity comes with age. There may be some complexity in the relationship with mother.',
                'remedy': 'Offer green moong dal at Vishnu temple on Wednesdays. Donate books and educational materials. Take advice from elders and gurus. Work with patience. Plant a Tulsi and water it daily.',
            },
        },
        'Ratandh Teewa': {
            'as': {
                'meaning': 'ৰাতান্ধ টীৱা এক বিশেষ কুণ্ডলী য\'ত শনি, ৰাহু বা কেতু লগ্নত অৱস্থান কৰে। এই কুণ্ডলীৰ জাতকৰ জীৱনত সংঘৰ্ষ আৰু প্ৰত্যাহ্বান বেছি থাকে।',
                'prediction': 'শনি, ৰাহু বা কেতু লগ্নত (প্ৰথম ঘৰ) অৱস্থান কৰাৰ বাবে এই কুণ্ডলী ৰাতান্ধ টীৱা ৰূপে পৰিচিত। ইয়াৰ জাতক/জাতিকাৰ জীৱনত বহু উঠা-নমা থাকে। তেওঁলোকে জীৱনৰ প্ৰাৰম্ভিক অৱস্থাত বহু কষ্ট আৰু সংঘৰ্ষৰ সন্মুখীন হ\'ব পাৰে। কিন্তু এই সংঘৰ্ষই তেওঁলোকক শক্তিশালী কৰি তোলে। তেওঁলোকৰ ইচ্ছাশক্তি অতি প্ৰবল। জীৱনৰ মাজভাগৰ পৰা উন্নতি আৰম্ভ হয়। আধ্যাত্মিকতাৰ প্ৰতি আকৰ্ষিত হয়। তেওঁলোকে সমাজৰ বাবে বহু ভাল কাম কৰিব পাৰে। কিন্তু হতাশাত ভুগিব নালাগে — পৰিশ্ৰম আৰু ধৈৰ্য্যই তেওঁলোকৰ সফলতাৰ চাবি।',
                'remedy': 'শনিবাৰে শনি মন্দিৰত তেল আৰু ক\'লা তিল অৰ্পণ কৰক। পিপল গছত জল দিয়ক। দুখীয়াক সহায় কৰক। নিয়মিত ধ্যান কৰক। শ্ৰমিকসকলক সন্মান কৰক।',
            },
            'bn': {
                'meaning': 'রাতান্ধ টীওয়া এক বিশেষ কুণ্ডলী যেখানে শনি, রাহু বা কেতু লগ্নে অবস্থান করে। এই কুণ্ডলীর জাতকের জীবনে সংঘর্ষ এবং প্রত্যাহ্বান বেশি থাকে।',
                'prediction': 'শনি, রাহু বা কেতু লগ্নে (প্রথম ঘর) অবস্থানের কারণে এই কুণ্ডলী রাতান্ধ টীওয়া রূপে পরিচিত। এর জাতক/জাতিকার জীবনে অনেক ওঠা-নামা থাকে। তারা জীবনের প্রারম্ভিক অবস্থায় অনেক কষ্ট এবং সংঘর্ষের সম্মুখীন হতে পারেন। কিন্তু এই সংঘর্ষই তাদের শক্তিশালী করে তোলে। তাদের ইচ্ছাশক্তি অত্যন্ত প্রবল। জীবনের মধ্যভাগ থেকে উন্নতি শুরু হয়। আধ্যাত্মিকতার প্রতি আকৃষ্ট হন। তারা সমাজের জন্য অনেক ভালো কাজ করতে পারেন। কিন্তু হতাশায় ভোগা উচিত নয় — পরিশ্রম এবং ধৈর্যই তাদের সাফল্যের চাবি।',
                'remedy': 'শনিবারে শনি মন্দিরে তেল এবং কালো তিল অর্পণ করুন। পিপল গাছে জল দিন। গরিবদের সাহায্য করুন। নিয়মিত ধ্যান করুন। শ্রমিকদের সম্মান করুন।',
            },
            'hi': {
                'meaning': 'रातांध टीवा एक विशेष कुंडली है जहां शनि, राहु या केतु लग्न में स्थित होते हैं। इस कुंडली के जातक के जीवन में संघर्ष और चुनौतियां अधिक होती हैं।',
                'prediction': 'शनि, राहु या केतु के लग्न (प्रथम भाव) में स्थित होने के कारण यह कुंडली रातांध टीवा कहलाती है। इसके जातक/जातिका के जीवन में कई उतार-चढ़ाव आते हैं। वे जीवन के शुरुआती दौर में बहुत कष्ट और संघर्ष का सामना कर सकते हैं। लेकिन यह संघर्ष ही उन्हें मजबूत बनाता है। उनकी इच्छाशक्ति अत्यंत प्रबल होती है। जीवन के मध्य भाग से उन्नति शुरू होती है। अध्यात्म की ओर आकर्षित होते हैं। वे समाज के लिए बहुत अच्छे काम कर सकते हैं। लेकिन निराश नहीं होना चाहिए — परिश्रम और धैर्य ही उनकी सफलता की कुंजी है।',
                'remedy': 'शनिवार को शनि मंदिर में तेल और काले तिल चढ़ाएं। पीपल के पेड़ पर जल चढ़ाएं। गरीबों की सहायता करें। नियमित ध्यान करें। श्रमिकों का सम्मान करें।',
            },
            'en': {
                'meaning': 'Ratandh Teewa is a special chart where Saturn, Rahu, or Ketu is placed in the lagna. The native faces more struggles and challenges in life.',
                'prediction': 'Due to Saturn, Rahu, or Ketu being placed in the lagna (1st house), this chart is known as Ratandh Teewa. The native\'s life has many ups and downs. They may face many hardships and struggles in the early stages of life. But these struggles make them stronger. Their willpower is extremely strong. Improvement begins from the middle part of life. They are drawn towards spirituality. They can do a lot of good for society. But they should not despair — hard work and patience are the keys to their success.',
                'remedy': 'Offer oil and black sesame at Shani temple on Saturdays. Pour water on a Peepal tree. Help the poor. Meditate regularly. Respect laborers and workers.',
            },
        },
        'Samanya Teewa': {
            'as': {
                'meaning': 'সাধাৰণ টীৱা এক স্বাভাৱিক কুণ্ডলী। ইয়াত কোনো বিশেষ গ্ৰহৰ প্ৰভাৱ লগ্নত নাই।',
                'prediction': 'এই কুণ্ডলীত লগ্নত কোনো বিশেষ গ্ৰহ (বৃহস্পতি, সূৰ্য, বুধ, শনি, ৰাহু বা কেতু) অৱস্থান কৰা নাই। সেয়েহে ইয়াক সাধাৰণ টীৱা বোলা হয়। ইয়াৰ জাতক/জাতিকাৰ জীৱনত সকলো দিশৰ প্ৰভাৱ সমানে থাকে। তেওঁলোকৰ জীৱনত বেছি উত্থান-পতন নাথাকে। পৰিশ্ৰম কৰিলে সফলতা নিশ্চিত। জীৱনত ভাৰসাম্য বজাই ৰাখিব পাৰে। স্বাস্থ্য, ধন, পৰিয়াল — সকলো দিশত মধ্যমীয়া ফল লাভ কৰে। এই কুণ্ডলীৰ বিশেষত্ব হ\'ল ইয়াৰ স্থিৰতা আৰু ভাৰসাম্য।',
                'remedy': 'নিয়মিত পূজা-পাঠ কৰক। পৰিশ্ৰম কৰি থাকক। সৎ পথত চলক। গুৰুজনৰ আশীৰ্বাদ লওক।',
            },
            'bn': {
                'meaning': 'সাধারণ টীওয়া এক স্বাভাবিক কুণ্ডলী। এতে কোনো বিশেষ গ্রহের প্রভাব লগ্নে নেই।',
                'prediction': 'এই কুণ্ডলীতে লগ্নে কোনো বিশেষ গ্রহ (বৃহস্পতি, সূর্য, বুধ, শনি, রাহু বা কেতু) অবস্থান করছে না। তাই একে সাধারণ টীওয়া বলা হয়। এর জাতক/জাতিকার জীবনে সব দিকের প্রভাব সমানভাবে থাকে। তাদের জীবনে খুব বেশি উত্থান-পতন থাকে না। পরিশ্রম করলে সফলতা নিশ্চিত। জীবনে ভারসাম্য বজায় রাখতে পারেন। স্বাস্থ্য, অর্থ, পরিবার — সব দিকে মধ্যম ফল লাভ করেন। এই কুণ্ডলীর বিশেষত্ব হল এর স্থিরতা এবং ভারসাম্য।',
                'remedy': 'নিয়মিত পূজা-পাঠ করুন। পরিশ্রম করে যান। সৎ পথে চলুন। গুরুজনের আশীর্বাদ নিন।',
            },
            'hi': {
                'meaning': 'सामान्य टीवा एक सामान्य कुंडली है। इसमें लग्न पर किसी विशेष ग्रह का प्रभाव नहीं होता।',
                'prediction': 'इस कुंडली में लग्न पर कोई विशेष ग्रह (बृहस्पति, सूर्य, बुध, शनि, राहु या केतु) स्थित नहीं है। इसलिए इसे सामान्य टीवा कहा जाता है। इसके जातक/जातिका के जीवन में सभी पहलुओं का प्रभाव समान रूप से रहता है। उनके जीवन में बहुत अधिक उतार-चढ़ाव नहीं होते। परिश्रम करने पर सफलता निश्चित है। जीवन में संतुलन बनाए रख सकते हैं। स्वास्थ्य, धन, परिवार — सभी क्षेत्रों में मध्यम फल प्राप्त करते हैं। इस कुंडली की विशेषता है इसकी स्थिरता और संतुलन।',
                'remedy': 'नियमित पूजा-पाठ करें। परिश्रम करते रहें। सन्मार्ग पर चलें। गुरुजनों का आशीर्वाद लें।',
            },
            'en': {
                'meaning': 'Samanya Teewa is a normal chart. No special planet influences the lagna.',
                'prediction': 'In this kundli, no special planet (Jupiter, Sun, Mercury, Saturn, Rahu, or Ketu) is placed in the lagna. Hence it is called Samanya Teewa. The native\'s life has balanced influences from all directions. There are not too many ups and downs in their life. Success is assured with hard work. They can maintain balance in life. They get moderate results in health, wealth, and family. The specialty of this chart is its stability and balance.',
                'remedy': 'Perform regular prayers. Keep working hard. Follow the righteous path. Seek blessings of elders.',
            },
        },
    }
    
    # Check Dharmi Teewa
    jupiter_house = teewa.get('Jupiter', {}).get('house', 0)
    if jupiter_house in [1, 5, 9]:
        pred = chart_type_predictions['Dharmi Teewa'].get(lang, chart_type_predictions['Dharmi Teewa']['en'])
        chart_types.append({
            'type': 'Dharmi Teewa',
            'type_key': 'dharmi',
            'icon': '🕉️',
            'meaning': pred['meaning'],
            'prediction': pred['prediction'],
            'remedy': pred['remedy'],
            'indicator': f'Jupiter in house {jupiter_house}',
            'planet': 'Jupiter',
            'house': jupiter_house,
        })
    
    # Check Andha Teewa
    sun_house = teewa.get('Sun', {}).get('house', 0)
    if sun_house == 1:
        pred = chart_type_predictions['Andha Teewa'].get(lang, chart_type_predictions['Andha Teewa']['en'])
        chart_types.append({
            'type': 'Andha Teewa',
            'type_key': 'andha',
            'icon': '👨‍🦯',
            'meaning': pred['meaning'],
            'prediction': pred['prediction'],
            'remedy': pred['remedy'],
            'indicator': f'Sun in house {sun_house} (Lagna)',
            'planet': 'Sun',
            'house': sun_house,
        })
    
    # Check Nabalig Teewa
    mercury_house = teewa.get('Mercury', {}).get('house', 0)
    if mercury_house == 1:
        pred = chart_type_predictions['Nabalig Teewa'].get(lang, chart_type_predictions['Nabalig Teewa']['en'])
        chart_types.append({
            'type': 'Nabalig Teewa',
            'type_key': 'nabalig',
            'icon': '👶',
            'meaning': pred['meaning'],
            'prediction': pred['prediction'],
            'remedy': pred['remedy'],
            'indicator': f'Mercury in house {mercury_house} (Lagna)',
            'planet': 'Mercury',
            'house': mercury_house,
        })
    
    # Check Ratandh Teewa
    saturn_house = teewa.get('Saturn', {}).get('house', 0)
    rahu_house = teewa.get('Rahu', {}).get('house', 0)
    ketu_house = teewa.get('Ketu', {}).get('house', 0)
    
    ratandh_planet = None
    ratandh_house = None
    if saturn_house == 1:
        ratandh_planet = 'Saturn'
        ratandh_house = saturn_house
    elif rahu_house == 1:
        ratandh_planet = 'Rahu'
        ratandh_house = rahu_house
    elif ketu_house == 1:
        ratandh_planet = 'Ketu'
        ratandh_house = ketu_house
    
    if ratandh_planet:
        pred = chart_type_predictions['Ratandh Teewa'].get(lang, chart_type_predictions['Ratandh Teewa']['en'])
        chart_types.append({
            'type': 'Ratandh Teewa',
            'type_key': 'ratandh',
            'icon': '🌑',
            'meaning': pred['meaning'],
            'prediction': pred['prediction'],
            'remedy': pred['remedy'],
            'indicator': f'{ratandh_planet} in house {ratandh_house} (Lagna)',
            'planet': ratandh_planet,
            'house': ratandh_house,
        })
    
    if not chart_types:
        pred = chart_type_predictions['Samanya Teewa'].get(lang, chart_type_predictions['Samanya Teewa']['en'])
        chart_types.append({
            'type': 'Samanya Teewa',
            'type_key': 'samanya',
            'icon': '📋',
            'meaning': pred['meaning'],
            'prediction': pred['prediction'],
            'remedy': pred['remedy'],
            'indicator': 'No special lagna condition detected',
            'planet': None,
            'house': None,
        })
    
    return chart_types


def calculate_grah_avastha(teewa, lang='as'):
    """
    Determine if each planet is "Soya hua" (sleeping) or "Jaga hua" (awakened).
    Loads detailed predictions from language-specific JSON files.
    
    A planet is sleeping if it's in specific houses (as defined in GRAH_AVASTHA_SLEEPING_HOUSES).
    Otherwise it's awakened.
    
    Args:
        teewa: dict from calculate_teewa()
        lang: language code (as/bn/hi/en)
    Returns:
        dict mapping planet -> avastha info with detailed predictions
    """
    import json
    import os
    
    # Load language-specific avastha data
    _DATA_DIR = os.path.dirname(os.path.abspath(__file__))
    avastha_file = os.path.join(_DATA_DIR, f'grah_avastha_{lang}.json')
    
    avastha_data = {}
    if os.path.exists(avastha_file):
        with open(avastha_file, 'r', encoding='utf-8') as f:
            avastha_data = json.load(f)
    else:
        # Fallback to English
        avastha_file_en = os.path.join(_DATA_DIR, 'grah_avastha_en.json')
        if os.path.exists(avastha_file_en):
            with open(avastha_file_en, 'r', encoding='utf-8') as f:
                avastha_data = json.load(f)
    
    avastha = {}
    for planet, data in teewa.items():
        house = data['house']
        sleeping_houses = GRAH_AVASTHA_SLEEPING_HOUSES.get(planet, [])
        
        planet_data = avastha_data.get(planet, {})
        
        if house in sleeping_houses:
            sleeping_info = planet_data.get('sleeping', {})
            avastha[planet] = {
                'state': sleeping_info.get('state', 'Sleeping (Soya hua)'),
                'state_en': 'sleeping',
                'house': house,
                'description': sleeping_info.get('description', '').format(house=house),
                'prediction': sleeping_info.get('prediction', '').format(house=house),
                'remedy': sleeping_info.get('remedy', ''),
            }
        else:
            awakened_info = planet_data.get('awakened', {})
            avastha[planet] = {
                'state': awakened_info.get('state', 'Awakened (Jaga hua)'),
                'state_en': 'awakened',
                'house': house,
                'description': awakened_info.get('description', ''),
                'prediction': awakened_info.get('prediction', ''),
                'remedy': awakened_info.get('remedy', ''),
            }
    
    return avastha


def calculate_lal_kitab_drishti(teewa):
    """
    Calculate Lal Kitab aspects (Drishti) for all planets.
    
    Lal Kitab has its own aspect system:
    - 100% Drishti: Full aspect
    - 50% Drishti: Half aspect
    - Takkar Drishti: Conflict aspect
    - Dhokha Drishti: Deception aspect
    
    Args:
        teewa: dict from calculate_teewa()
    Returns:
        dict with aspect information for each planet
    """
    drishti_results = {}
    
    for planet, data in teewa.items():
        planet_house = data['house']
        aspects = LAL_KITAB_DRISHTI.get(planet, {})
        
        planet_aspects = {
            'from_house': planet_house,
            'aspects': {}
        }
        
        for strength, target_houses in aspects.items():
            for target in target_houses:
                # Calculate which house receives the aspect
                # The aspect is counted from the planet's position
                actual_target = ((planet_house - 1 + target - 1) % 12) + 1
                
                if strength not in planet_aspects['aspects']:
                    planet_aspects['aspects'][strength] = []
                planet_aspects['aspects'][strength].append(actual_target)
        
        drishti_results[planet] = planet_aspects
    
    return drishti_results


def calculate_rin(teewa, lang='as'):
    """
    Calculate Rin (Debts) in the kundli with detailed predictions.

    Uses the proper Lal Kitab rules (same as PITRI_RIN_INDICATORS):
    a Rin is present only when the planet is in its specific debt house(s)
    AND at least one debt planet is co-located in the same house.

    Categories:
    - Pitru Rin   (Sun)     -> house 5  + Saturn/Venus/Rahu
    - Matru Rin   (Moon)    -> house 4  + Ketu
    - Bhratru Rin (Mars)    -> house 1/8+ Mercury/Ketu
    - Santati Rin (Jupiter) -> house 2/5/9/12 + Venus/Mercury/Rahu
    - Dampatya Rin (Venus)  -> house 2/7 + Sun/Rahu/Ketu
    - Karma Rin   (Saturn)  -> house 10/11 + Sun/Moon
    """
    # Map display category -> planet to inspect
    CATEGORY_PLANET = {
        'Pitru Rin (Father Debt)':   'Sun',
        'Matru Rin (Mother Debt)':   'Moon',
        'Bhratru Rin (Sibling Debt)': 'Mars',
        'Santati Rin (Child Debt)':  'Jupiter',
        'Dampatya Rin (Spouse Debt)': 'Venus',
        'Karma Rin (Work Debt)':     'Saturn',
    }

    rins = []

    for rin_name, planet in CATEGORY_PLANET.items():
        if planet not in teewa:
            continue
        if planet not in PITRI_RIN_INDICATORS:
            continue

        rin_info = PITRI_RIN_INDICATORS[planet]
        planet_house = teewa[planet]['house']
        rin_houses = rin_info['houses']
        debt_planets = rin_info['debt_planets']

        # Co-located debt planets in the same house
        co_located = [dp for dp in debt_planets
                      if dp in teewa and teewa[dp]['house'] == planet_house]

        is_present = (planet_house in rin_houses) and bool(co_located)

        predictions = rin_info.get('predictions', RIN_INDICATORS[rin_name]['predictions'])
        if is_present:
            pred_data = predictions.get('present', {})
        else:
            pred_data = predictions.get('not_present', {})

        prediction = pred_data.get(lang, pred_data.get('en', ''))
        try:
            prediction = prediction.format(house=planet_house)
        except (KeyError, IndexError):
            pass

        # When present, append a Lal-Kitab specific note about the co-located debt planet
        if is_present and co_located:
            co_loc_note = {
                'as': ' (ৰ লগত ' + ', '.join(co_located) + ' একেলগে আছে)',
                'bn': ' (সাথে ' + ', '.join(co_located) + ' একসাথে আছে)',
                'hi': ' (के साथ ' + ', '.join(co_located) + ' साथ में है)',
                'en': ' (co-located with ' + ', '.join(co_located) + ')',
            }.get(lang, '')
            prediction = prediction + co_loc_note

        # Human-readable list of co-located debt planets
        debt_text_map = {
            'as': ', '.join(co_located) if co_located else '—',
            'bn': ', '.join(co_located) if co_located else '—',
            'hi': ', '.join(co_located) if co_located else '—',
            'en': ', '.join(co_located) if co_located else '—',
        }

        rins.append({
            'name': rin_name,
            'planet': planet,
            'house': planet_house,
            'debt_planets': co_located,
            'debt_planets_text': debt_text_map.get(lang, ', '.join(co_located)),
            'description': rin_info['description'],
            'present': is_present,
            'prediction': prediction,
        })

    return rins


def calculate_pitri_rin(teewa, lang='as'):
    """
    Calculate Pitri Rin (पितृ ऋণ) planet-wise based on Lal Kitab.
    
    Each planet has specific house positions and co-located debt planets
    that indicate Pitri Rin. For each planet, checks:
    1. The planet is present in the teewa
    2. The planet is in one of its Pitri Rin houses
    3. Any of the debt planets are co-located in the same house
    
    Args:
        teewa: dict from calculate_teewa()
        lang: language code (as/bn/hi/en)
    Returns:
        list of detected Pitri Rins with symptoms and remedies
    """
    pitri_rins = []
    
    for planet_name, rin_info in PITRI_RIN_INDICATORS.items():
        planet = rin_info['planet']
        rin_houses = rin_info['houses']
        debt_planets = rin_info['debt_planets']
        
        if planet not in teewa:
            continue
        
        planet_house = teewa[planet]['house']
        
        # Check if planet is in a Pitri Rin house
        if planet_house not in rin_houses:
            continue
        
        # Check if any debt planet is co-located in the same house
        co_located_debt_planets = []
        for dp in debt_planets:
            if dp in teewa and teewa[dp]['house'] == planet_house:
                co_located_debt_planets.append(dp)
        
        # Pitri Rin is present only if a debt planet is co-located
        if not co_located_debt_planets:
            continue
        
        # Get language-specific text
        symptoms = rin_info['symptoms'].get(lang, rin_info['symptoms'].get('en', ''))
        remedy = rin_info['remedy'].get(lang, rin_info['remedy'].get('en', ''))
        
        pitri_rins.append({
            'planet': planet,
            'house': planet_house,
            'debt_planets': co_located_debt_planets,
            'description': rin_info['description'],
            'symptoms': symptoms,
            'remedy': remedy,
            'present': True,
        })
    
    return pitri_rins


def calculate_lal_kitab_dasha(birth_date, teewa, lang='as'):
    """
    Calculate the Lal Kitab 35-year Dasha system with Antardasha and detailed predictions.
    Loads dasha phala predictions from language-specific JSON files.
    """
    import json
    import os
    
    # Load language-specific dasha phala data
    _DATA_DIR = os.path.dirname(os.path.abspath(__file__))
    dasha_file = os.path.join(_DATA_DIR, f'lal_kitab_dasha_phala_{lang}.json')
    
    dasha_phala_data = {}
    if os.path.exists(dasha_file):
        with open(dasha_file, 'r', encoding='utf-8') as f:
            dasha_phala_data = json.load(f)
    else:
        dasha_file_en = os.path.join(_DATA_DIR, 'lal_kitab_dasha_phala_en.json')
        if os.path.exists(dasha_file_en):
            with open(dasha_file_en, 'r', encoding='utf-8') as f:
                dasha_phala_data = json.load(f)
    today = datetime.now()
    age_days = (today - birth_date).days
    age_years = age_days / 365.25
    total_cycle = 35.0
    
    # Handle cycle repeats for age > 35
    cycle_number = int(age_years // total_cycle)
    effective_age = age_years % total_cycle
    
    # Find current mahadasha
    total_years = 0.0
    current_md = None
    dasha_sequence = []
    
    for planet, years in LAL_KITAB_DASHA:
        start_year = total_years
        end_year = total_years + years
        
        start_date = birth_date + timedelta(days=(cycle_number * total_cycle + start_year) * 365.25)
        end_date = birth_date + timedelta(days=(cycle_number * total_cycle + end_year) * 365.25)
        
        dasha_info = {
            'planet': planet,
            'years': years,
            'start_year': round(start_year, 1),
            'end_year': round(end_year, 1),
            'start_date': start_date.strftime('%d-%m-%Y'),
            'end_date': end_date.strftime('%d-%m-%Y'),
            'is_current': False,
            'phala': dasha_phala_data.get(planet, {}),
            'planet_house': teewa.get(planet, {}).get('house', '?'),
            'antardasha_sequence': _calculate_antardasha(
                planet, years, start_year, birth_date, cycle_number, total_cycle, teewa
            ),
        }
        
        if start_year <= effective_age < end_year:
            dasha_info['is_current'] = True
            elapsed = effective_age - start_year
            remaining = years - elapsed
            progress_pct = round((elapsed / years) * 100, 1)
            
            # Calculate antardasha for current mahadasha
            antardasha_sequence = _calculate_antardasha(
                planet, years, start_year, birth_date, cycle_number, total_cycle, teewa
            )
            current_ad = _find_current_antardasha(antardasha_sequence, effective_age)
            
            current_md = {
                'planet': planet,
                'total_years': years,
                'elapsed_years': round(elapsed, 2),
                'remaining_years': round(remaining, 2),
                'progress_pct': progress_pct,
                'start_date': start_date.strftime('%d-%m-%Y'),
                'end_date': end_date.strftime('%d-%m-%Y'),
                'planet_house': teewa.get(planet, {}).get('house', '?'),
                'cycle': cycle_number + 1 if cycle_number > 0 else None,
                'antardasha_sequence': antardasha_sequence,
                'current_antardasha': current_ad,
                'phala': dasha_phala_data.get(planet, {}),
            }
        
        dasha_sequence.append(dasha_info)
        total_years = end_year
    
    return {
        'current_dasha': current_md,
        'dasha_sequence': dasha_sequence,
        'total_cycle_years': int(total_cycle),
        'current_cycle': cycle_number + 1,
        'effective_age': round(effective_age, 1),
    }


def _calculate_antardasha(md_planet, md_years, md_start_year, birth_date, cycle_number, total_cycle, teewa):
    """
    Calculate antardasha (sub-periods) within a mahadasha.
    
    Antardasha formula:
    AD years = (MD planet years × AD planet years) / Total cycle years (35)
    
    Args:
        md_planet: The mahadasha planet name
        md_years: Duration of the mahadasha in years
        md_start_year: Start year offset of the mahadasha
        birth_date: datetime of birth
        cycle_number: Current cycle number
        total_cycle: Total cycle years (35)
        teewa: Teewa dict for planet house info
    Returns:
        list of antardasha periods
    """
    antardasha_list = []
    cumulative = 0.0
    
    for ad_planet, ad_planet_years in LAL_KITAB_DASHA:
        # Antardasha duration = (MD years × AD planet years) / 35
        ad_years = (md_years * ad_planet_years) / total_cycle
        ad_start = md_start_year + cumulative
        ad_end = ad_start + ad_years
        
        ad_start_date = birth_date + timedelta(days=(cycle_number * total_cycle + ad_start) * 365.25)
        ad_end_date = birth_date + timedelta(days=(cycle_number * total_cycle + ad_end) * 365.25)
        
        antardasha_list.append({
            'planet': ad_planet,
            'years': round(ad_years, 3),
            'days': round(ad_years * 365.25),
            'start_year': round(ad_start, 2),
            'end_year': round(ad_end, 2),
            'start_date': ad_start_date.strftime('%d-%m-%Y'),
            'end_date': ad_end_date.strftime('%d-%m-%Y'),
            'planet_house': teewa.get(ad_planet, {}).get('house', '?'),
            'is_current': False,
        })
        cumulative += ad_years
    
    return antardasha_list


def _find_current_antardasha(antardasha_sequence, effective_age):
    """Find which antardasha is currently active."""
    for ad in antardasha_sequence:
        if ad['start_year'] <= effective_age < ad['end_year']:
            elapsed = effective_age - ad['start_year']
            remaining = ad['years'] - elapsed
            progress_pct = round((elapsed / ad['years']) * 100, 1) if ad['years'] > 0 else 0
            ad['is_current'] = True
            ad['elapsed_years'] = round(elapsed, 3)
            ad['remaining_years'] = round(remaining, 3)
            ad['elapsed_days'] = round(elapsed * 365.25)
            ad['remaining_days'] = round(remaining * 365.25)
            ad['progress_pct'] = progress_pct
            return ad
    return None


def get_upay(teewa, grah_avastha, rin_list, lang='as'):
    """
    Generate Lal Kitab remedies (Upay) based on planetary positions.
    Loads detailed remedies from language-specific JSON files.
    
    Remedies are suggested for:
    1. Planets that are sleeping (Soya hua)
    2. Planets causing Rin (debts)
    3. Malefic planets in problematic houses
    
    Args:
        teewa: dict from calculate_teewa()
        grah_avastha: dict from calculate_grah_avastha()
        rin_list: list from calculate_rin()
        lang: language code (as/bn/hi/en)
    Returns:
        list of upay suggestions with detailed remedies
    """
    import json
    import os
    
    # Load language-specific upay data
    _DATA_DIR = os.path.dirname(os.path.abspath(__file__))
    upay_file = os.path.join(_DATA_DIR, f'lal_kitab_upay_{lang}.json')
    
    upay_data = {}
    if os.path.exists(upay_file):
        with open(upay_file, 'r', encoding='utf-8') as f:
            upay_data = json.load(f)
    else:
        # Fallback to English
        upay_file_en = os.path.join(_DATA_DIR, 'lal_kitab_upay_en.json')
        if os.path.exists(upay_file_en):
            with open(upay_file_en, 'r', encoding='utf-8') as f:
                upay_data = json.load(f)
    
    upay_list = []
    
    for planet, data in teewa.items():
        reasons = []
        
        # Check if planet is sleeping
        if grah_avastha.get(planet, {}).get('state_en') == 'sleeping':
            reasons.append(f'{planet} is sleeping in house {data["house"]}')
        
        # Check if planet is causing Rin
        for rin in rin_list:
            if rin['planet'] == planet and rin['present']:
                reasons.append(f'{rin["name"]} detected')
        
        # Check if planet is in problematic house
        planet_upay = upay_data.get(planet, {})
        problem_houses = planet_upay.get('problem_houses', [])
        if data['house'] in problem_houses:
            reasons.append(f'{planet} is in problematic house {data["house"]}')
        
        if reasons:
            remedies = planet_upay.get('remedies', [])
            description = planet_upay.get('description', '')
            upay_list.append({
                'planet': planet,
                'house': data['house'],
                'reasons': reasons,
                'description': description,
                'remedies': remedies,
            })
    
    return upay_list


def get_house_meaning_lal_kitab(house_num):
    """
    Get Lal Kitab specific house meanings.
    """
    meanings = {
        1: 'Self, personality, health, head (Always Aries/Mesh in Lal Kitab)',
        2: 'Wealth, family, speech, right eye',
        3: 'Siblings, courage, short journeys, right ear',
        4: 'Mother, home, property, vehicles, chest',
        5: 'Children, education, love, stomach',
        6: 'Enemies, diseases, debts, maternal uncle',
        7: 'Spouse, partnerships, business, kidneys',
        8: 'Longevity, secrets, inheritance, genitals',
        9: 'Fortune, dharma, father, guru, thighs',
        10: 'Career, karma, fame, knees',
        11: 'Income, gains, elder siblings, calves',
        12: 'Expenses, losses, foreign travel, feet',
    }
    return meanings.get(house_num, '')


def generate_full_lal_kitab_report(planet_rashis, birth_date, native_name='', lang='as'):
    """
    Generate a complete Lal Kitab report with all features.
    
    Args:
        planet_rashis: dict mapping planet name -> rashi index (0-11)
        birth_date: datetime object of birth
        native_name: name of the person
        lang: language code for predictions (as/bn/hi/en)
    Returns:
        dict with complete Lal Kitab analysis
    """
    # Calculate age
    today = datetime.now()
    age_days = (today - birth_date).days
    age_years = round(age_days / 365.25, 1)
    
    # 1. Teewa (Base Kundli)
    teewa = calculate_teewa(planet_rashis)
    
    # 2. Varshphal
    varshphal = calculate_varshphal(teewa, int(age_years))
    
    # 3. Chart Type (with language-specific predictions)
    chart_types = determine_chart_type(teewa, lang)
    
    # 4. Grah Avastha
    grah_avastha = calculate_grah_avastha(teewa, lang)
    
    # 5. Lal Kitab Drishti
    drishti = calculate_lal_kitab_drishti(teewa)
    
    # 6. Rin (with language-specific predictions)
    rins = calculate_rin(teewa, lang)
    
    # 6b. Pitri Rin (planet-wise, with symptoms & remedies)
    pitri_rins = calculate_pitri_rin(teewa, lang)
    
    # 7. Dasha
    dasha = calculate_lal_kitab_dasha(birth_date, teewa, lang)
    
    # 8. Upay
    upay = get_upay(teewa, grah_avastha, rins, lang)
    
    return {
        'native_name': native_name,
        'birth_date': birth_date.strftime('%d-%m-%Y'),
        'age_years': age_years,
        'teewa': teewa,
        'varshphal': varshphal,
        'chart_types': chart_types,
        'grah_avastha': grah_avastha,
        'drishti': drishti,
        'rins': rins,
        'pitri_rins': pitri_rins,
        'dasha': dasha,
        'upay': upay,
    }
