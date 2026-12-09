"""
KP Astrology Deep Prediction Engine (কৃষ্ণমূৰ্তি পদ্ধতি ভৱিষ্যবাণী)
================================================================
Rule-based prediction logic using Cuspal Sub-Lord (CSL) theory.

Core KP Principle:
  The Sub-Lord of a house cusp determines whether the matters
  of that house will fructify. We check which houses the CSL
  signifies (via the 4-level significator table) and apply
  standard KP rules to generate predictions.

Life Events Covered (17 events matching KP House Groupings):
  1. Marriage (2,7,11)
  2. Love Affair (5,8,11 or 5,7,11)
  3. Divorce/Separation (1,6,10)
  4. Childbirth (2,5,11)
  5. Getting a Job / Promotion (2,6,10,11)
  6. Desirable Transfer (3,10,11)
  7. Loss of Job / Suspension (1,5,9 or 5,9,12)
  8. Business Success (2,7,10,11)
  9. Financial Gain / Loan Approval (2,6,11)
  10. Loss of Money / Theft (5,8,12)
  11. Buying Property/Vehicle (4,11,12)
  12. Selling Property/Vehicle (3,5,10)
  13. Foreign Travel (3,9,12)
  14. Settling Abroad / PR / Visa (3,9,11,12)
  15. Sickness/Disease (6,8,12)
  16. Cure/Recovery (1,5,11)
  17. Winning Litigation / Court (6,11)

Each prediction includes:
  - Verdict (Promised / Delayed / Denied / Mixed)
  - Confidence level (High / Medium / Low)
  - Dynamic explanation text showing WHY the prediction is made
  - Supporting and negating factors
  - Full i18n support (Assamese, Bengali, Hindi, English)
  - Query-based prediction with 6-step KP protocol

Author: Dhrubatara AI - KP Astrology Module
Version: 2.0.0 (17 events + query prediction + full 4-language i18n)
"""

from typing import Dict, List, Tuple, Optional, Any, Set

# ═══════════════════════════════════════════════════════════════
# KP RULE DEFINITIONS
# ═══════════════════════════════════════════════════════════════

# Each rule defines:
#   cusp: Which house cusp's sub-lord to examine
#   positive_houses: Houses that, when signified, indicate the event IS promised
#   negative_houses: Houses that, when signified, indicate denial or obstacles
#   neutral_houses: Houses that are neutral or mildly supportive
#   favorable_lords: Planets that are naturally favorable for this event
#   unfavorable_lords: Planets that are naturally unfavorable

KP_RULES = {
    # ── 1. MARRIAGE & FAMILY ──
    "marriage": {
        "cusp": 7,
        "label_en": "Marriage",
        "positive_houses": [2, 7, 11],
        "negative_houses": [1, 6, 10],
        "neutral_houses": [3, 4, 5, 8, 9, 12],
        "favorable_lords": ["Venus", "Jupiter", "Moon", "Mercury"],
        "unfavorable_lords": ["Saturn", "Mars", "Rahu", "Ketu", "Sun"],
        "description_en": (
            "The 7th CSL is the PRIMARY indicator for marriage. "
            "If it signifies 2 (family), 7 (partnership), 11 (fulfillment), "
            "marriage is strongly promised. Signification of 1 (ego), 6 (separation), "
            "or 10 (career over marriage) indicates denial or delay."
        )
    },
    "love_affair": {
        "cusp": 5, "secondary_cusp": 7,
        "label_en": "Love Affair / Romance",
        "positive_houses": [5, 7, 8, 11],
        "negative_houses": [4, 10],
        "neutral_houses": [1, 2, 3, 6, 9, 12],
        "favorable_lords": ["Venus", "Moon", "Mercury", "Rahu"],
        "unfavorable_lords": ["Saturn", "Sun", "Ketu"],
        "description_en": (
            "The 5th CSL (romance) and 7th CSL (partnership) jointly indicate love affairs. "
            "If they signify 5 (romance), 7/8/11 (relationship/fulfillment), love is promised. "
            "Signification of 4 (home restrictions) or 10 (career interference) indicates obstacles."
        )
    },
    "divorce": {
        "cusp": 1, "secondary_cusp": 6,
        "label_en": "Divorce / Separation",
        "positive_houses": [1, 6, 10],
        "negative_houses": [2, 7, 11],
        "neutral_houses": [3, 4, 5, 8, 9, 12],
        "favorable_lords": ["Mars", "Saturn", "Rahu", "Ketu", "Sun"],
        "unfavorable_lords": ["Venus", "Jupiter", "Moon"],
        "description_en": (
            "The 1st CSL (self/independence) and 6th CSL (separation/divorce) jointly indicate "
            "marital breakdown. If they signify 1 (self), 6 (separation), 10 (career focus), "
            "divorce is indicated. Signification of 2, 7, 11 (marriage houses) negates divorce."
        )
    },
    "childbirth": {
        "cusp": 5,
        "label_en": "Childbirth & Progeny",
        "positive_houses": [2, 5, 11],
        "negative_houses": [1, 4, 10],
        "neutral_houses": [3, 6, 7, 8, 9, 12],
        "favorable_lords": ["Jupiter", "Moon", "Venus", "Mercury"],
        "unfavorable_lords": ["Saturn", "Mars", "Rahu", "Ketu", "Sun"],
        "description_en": (
            "The 5th CSL is the PRIMARY indicator for children. "
            "If it signifies 2 (family), 5 (children), 11 (fulfillment), "
            "children are strongly promised. Signification of 1, 4, or 10 indicates denial."
        )
    },

    # ── 2. CAREER & PROFESSION ──
    "job_promotion": {
        "cusp": 10, "secondary_cusp": 6,
        "label_en": "Getting a Job / Promotion",
        "positive_houses": [2, 6, 10, 11],
        "negative_houses": [1, 5, 9],
        "neutral_houses": [3, 4, 7, 8, 12],
        "favorable_lords": ["Sun", "Mars", "Saturn", "Mercury", "Jupiter"],
        "unfavorable_lords": ["Rahu", "Ketu", "Venus", "Moon"],
        "description_en": (
            "The 10th CSL (career) and 6th CSL (employment) jointly indicate job/promotion. "
            "If they signify 2 (wealth), 6 (service), 10 (profession), 11 (gains), "
            "job success is promised. Signification of 1, 5, or 9 indicates denial."
        )
    },
    "transfer": {
        "cusp": 3, "secondary_cusp": 10,
        "label_en": "Desirable Transfer / Relocation",
        "positive_houses": [3, 10, 11],
        "negative_houses": [1, 4, 9],
        "neutral_houses": [2, 5, 6, 7, 8, 12],
        "favorable_lords": ["Mercury", "Mars", "Rahu", "Saturn"],
        "unfavorable_lords": ["Venus", "Moon", "Jupiter"],
        "description_en": (
            "The 3rd CSL (movement/transfer) and 10th CSL (career) jointly indicate "
            "desirable transfer. If they signify 3 (movement), 10 (career), 11 (gain), "
            "transfer is promised. Signification of 1, 4, or 9 indicates denial."
        )
    },
    "job_loss": {
        "cusp": 5, "secondary_cusp": 9,
        "label_en": "Loss of Job / Suspension",
        "positive_houses": [1, 5, 9, 12],
        "negative_houses": [2, 6, 10, 11],
        "neutral_houses": [3, 4, 7, 8],
        "favorable_lords": ["Saturn", "Rahu", "Ketu", "Mars"],
        "unfavorable_lords": ["Jupiter", "Venus", "Sun", "Mercury"],
        "description_en": (
            "The 5th CSL and 9th CSL jointly indicate job loss. "
            "If they signify 1 (self-isolation), 5/9/12 (loss/endings), "
            "job loss is indicated. Signification of 2, 6, 10, 11 (career houses) negates loss."
        )
    },
    "business_success": {
        "cusp": 7, "secondary_cusp": 10,
        "label_en": "Business Success",
        "positive_houses": [2, 7, 10, 11],
        "negative_houses": [1, 6, 9],
        "neutral_houses": [3, 4, 5, 8, 12],
        "favorable_lords": ["Mercury", "Jupiter", "Venus", "Sun"],
        "unfavorable_lords": ["Saturn", "Mars", "Rahu", "Ketu"],
        "description_en": (
            "The 7th CSL (partnership/business) and 10th CSL (profession) jointly indicate "
            "business success. If they signify 2 (wealth), 7 (partnership), 10 (career), "
            "11 (gains), business success is promised. Signification of 1, 6, or 9 indicates denial."
        )
    },

    # ── 3. FINANCE & PROPERTY ──
    "financial_gain": {
        "cusp": 2, "secondary_cusp": 6,
        "label_en": "Financial Gain / Loan Approval",
        "positive_houses": [2, 6, 11],
        "negative_houses": [1, 5, 8, 10, 12],
        "neutral_houses": [3, 4, 7, 9],
        "favorable_lords": ["Jupiter", "Venus", "Mercury", "Moon"],
        "unfavorable_lords": ["Saturn", "Mars", "Rahu", "Ketu"],
        "description_en": (
            "The 2nd CSL (wealth) and 6th CSL (loan/service) jointly indicate financial gain. "
            "If they signify 2 (wealth), 6 (loan), 11 (income), gain is promised. "
            "Signification of 1, 5, 8, 10, or 12 indicates denial or obstacles."
        )
    },
    "money_loss": {
        "cusp": 5, "secondary_cusp": 8,
        "label_en": "Loss of Money / Theft",
        "positive_houses": [5, 8, 12],
        "negative_houses": [2, 6, 11],
        "neutral_houses": [1, 3, 4, 7, 9, 10],
        "favorable_lords": ["Saturn", "Rahu", "Ketu", "Mars"],
        "unfavorable_lords": ["Jupiter", "Venus", "Mercury"],
        "description_en": (
            "The 5th CSL (speculation/loss) and 8th CSL (obstacles/theft) jointly indicate "
            "money loss. If they signify 5, 8, 12 (loss houses), financial loss is indicated. "
            "Signification of 2, 6, 11 (wealth houses) negates loss."
        )
    },
    "buy_property": {
        "cusp": 4, "secondary_cusp": 11,
        "label_en": "Buying Property / Vehicle",
        "positive_houses": [4, 11, 12],
        "negative_houses": [3, 10],
        "neutral_houses": [1, 2, 5, 6, 7, 8, 9],
        "favorable_lords": ["Venus", "Moon", "Jupiter", "Mars"],
        "unfavorable_lords": ["Saturn", "Rahu", "Ketu", "Sun"],
        "description_en": (
            "The 4th CSL (property/home) and 11th CSL (gains) jointly indicate property purchase. "
            "If they signify 4 (property), 11 (gain), 12 (investment/expenditure), "
            "purchase is promised. Signification of 3 or 10 indicates denial."
        )
    },
    "sell_property": {
        "cusp": 3, "secondary_cusp": 5,
        "label_en": "Selling Property / Vehicle",
        "positive_houses": [3, 5, 10],
        "negative_houses": [4, 11],
        "neutral_houses": [1, 2, 6, 7, 8, 9, 12],
        "favorable_lords": ["Mercury", "Mars", "Saturn", "Sun"],
        "unfavorable_lords": ["Venus", "Moon", "Jupiter"],
        "description_en": (
            "The 3rd CSL (transaction/movement) and 5th CSL (speculation) jointly indicate "
            "property sale. If they signify 3 (transaction), 5 (gain from sale), 10 (profit), "
            "sale is promised. Signification of 4 or 11 indicates denial."
        )
    },

    # ── 4. TRAVEL & SETTLEMENT ──
    "foreign_travel": {
        "cusp": 12, "secondary_cusp": 9,
        "label_en": "Foreign Travel",
        "positive_houses": [3, 9, 12],
        "negative_houses": [2, 8, 11],
        "neutral_houses": [1, 4, 5, 6, 7, 10],
        "favorable_lords": ["Rahu", "Moon", "Saturn", "Venus"],
        "unfavorable_lords": ["Sun", "Mars", "Jupiter"],
        "description_en": (
            "The 12th CSL (foreign lands) and 9th CSL (long journeys) jointly indicate "
            "foreign travel. If they signify 3 (journeys), 9 (long travel), 12 (abroad), "
            "travel is promised. Signification of 2, 8, or 11 indicates denial."
        )
    },
    "settle_abroad": {
        "cusp": 12, "secondary_cusp": 9,
        "label_en": "Settling Abroad / PR / Visa",
        "positive_houses": [3, 9, 11, 12],
        "negative_houses": [2, 4, 11],
        "neutral_houses": [1, 5, 6, 7, 8, 10],
        "favorable_lords": ["Rahu", "Saturn", "Moon", "Venus"],
        "unfavorable_lords": ["Sun", "Mars", "Jupiter", "Mercury"],
        "description_en": (
            "The 12th CSL (foreign settlement) and 9th CSL (long journeys) jointly indicate "
            "settling abroad. If they signify 3 (movement), 9 (long journey), 11 (fulfillment), "
            "12 (foreign land), settlement is promised. Signification of 2, 4 indicates denial."
        )
    },

    # ── 5. HEALTH & LITIGATION ──
    "sickness": {
        "cusp": 6, "secondary_cusp": 8,
        "label_en": "Sickness / Disease",
        "positive_houses": [6, 8, 12],
        "negative_houses": [1, 5, 11],
        "neutral_houses": [2, 3, 4, 7, 9, 10],
        "favorable_lords": ["Saturn", "Mars", "Rahu", "Ketu"],
        "unfavorable_lords": ["Jupiter", "Sun", "Moon", "Venus"],
        "description_en": (
            "The 6th CSL (disease) and 8th CSL (chronic illness) jointly indicate sickness. "
            "If they signify 6 (disease), 8 (chronic), 12 (hospitalization), "
            "sickness is indicated. Signification of 1, 5, 11 (health houses) negates sickness."
        )
    },
    "cure_recovery": {
        "cusp": 1, "secondary_cusp": 5,
        "label_en": "Cure / Recovery from Illness",
        "positive_houses": [1, 5, 11],
        "negative_houses": [6, 8, 12],
        "neutral_houses": [2, 3, 4, 7, 9, 10],
        "favorable_lords": ["Jupiter", "Sun", "Moon", "Venus"],
        "unfavorable_lords": ["Saturn", "Mars", "Rahu", "Ketu"],
        "description_en": (
            "The 1st CSL (health/vitality) and 5th CSL (healing/recovery) jointly indicate "
            "cure. If they signify 1 (health), 5 (healing), 11 (fulfillment), "
            "recovery is promised. Signification of 6, 8, 12 indicates continued illness."
        )
    },
    "litigation": {
        "cusp": 6, "secondary_cusp": 11,
        "label_en": "Winning Litigation / Court Case",
        "positive_houses": [6, 11],
        "negative_houses": [5, 12],
        "neutral_houses": [1, 2, 3, 4, 7, 8, 9, 10],
        "favorable_lords": ["Mars", "Sun", "Jupiter", "Mercury"],
        "unfavorable_lords": ["Saturn", "Rahu", "Ketu", "Venus"],
        "description_en": (
            "The 6th CSL (legal disputes) and 11th CSL (victory/fulfillment) jointly indicate "
            "winning litigation. If they signify 6 (court case), 11 (victory), "
            "winning is promised. Signification of 5 or 12 indicates losing."
        )
    },
}

# ═══════════════════════════════════════════════════════════════
# HOUSE MEANINGS (for explanation text generation)
# ═══════════════════════════════════════════════════════════════

HOUSE_MEANINGS = {
    1:  "self, body, personality, health, vitality",
    2:  "wealth, family, speech, assets, savings",
    3:  "siblings, courage, short journeys, communication",
    4:  "mother, home, property, vehicle, education, comfort",
    5:  "children, creativity, intelligence, romance, speculation",
    6:  "disease, debt, enemies, service, employment, competition",
    7:  "marriage, spouse, partnership, business, public relations",
    8:  "longevity, obstacles, secrets, inheritance, surgery, transformation",
    9:  "fortune, father, guru, higher education, long journeys, dharma",
    10: "career, profession, status, authority, karma, reputation",
    11: "gains, income, fulfillment of desires, elder siblings, friends",
    12: "expenditure, loss, foreign lands, isolation, hospitalization, moksha"
}

# ═══════════════════════════════════════════════════════════════
# I18N: PREDICTION TEXT TEMPLATES
# ═══════════════════════════════════════════════════════════════

I18N_TEMPLATES = {
    "en": {
        "verdict_promised": "Strongly Promised",
        "verdict_likely": "Likely Promised",
        "verdict_delayed": "Delayed but Possible",
        "verdict_denied": "Denied or Highly Challenging",
        "verdict_mixed": "Mixed Indications",
        "confidence_high": "High",
        "confidence_medium": "Medium",
        "confidence_low": "Low",
        "csl_signifies": "The {cusp_label} Cusp Sub-Lord is {sub_lord}. {sub_lord} signifies houses: {houses}.",
        "positive_factor": "✓ Positive: {sub_lord} signifies house {house} ({meaning}), which supports {event}.",
        "negative_factor": "✗ Negative: {sub_lord} signifies house {house} ({meaning}), which obstructs {event}.",
        "neutral_factor": "○ Neutral: {sub_lord} signifies house {house} ({meaning}).",
        "favorable_lord": "✓ {sub_lord} is a naturally favorable planet for {event}.",
        "unfavorable_lord": "✗ {sub_lord} is a naturally unfavorable planet for {event}.",
        "secondary_csl": "The {cusp_label} Cusp Sub-Lord is {sub_lord}. {sub_lord} signifies houses: {houses}.",
        "overall_positive": "Overall, {event} is PROMISED because the {cusp_label} CSL {sub_lord} strongly signifies the supporting houses {pos_houses}.",
        "overall_negative": "Overall, {event} faces DENIAL/OBSTACLES because the {cusp_label} CSL {sub_lord} predominantly signifies the obstructing houses {neg_houses}.",
        "overall_delayed": "Overall, {event} is DELAYED but possible. The {cusp_label} CSL {sub_lord} has mixed significations. It may manifest during the favorable Dasha period.",
        "overall_mixed": "Overall, {event} shows MIXED indications. The {cusp_label} CSL {sub_lord} signifies both supporting and obstructing houses. The outcome depends on the running Dasha and transit.",
        "dasha_timing": "This event is most likely to manifest during the Mahadasha/Bhukti of {lord}.",
        "remedy_note": "Remedial measures such as gemstone therapy, mantra chanting, or charity may help mitigate negative influences.",
        "section_marriage": "MARRIAGE & RELATIONSHIP",
        "section_career": "CAREER & PROFESSION",
        "section_health": "HEALTH & VITALITY",
        "section_childbirth": "CHILDBIRTH & PROGENY",
        "section_finance": "FINANCE & WEALTH",
        "section_education": "EDUCATION & LEARNING",
        "section_property": "PROPERTY & VEHICLE",
        "section_foreign_travel": "FOREIGN TRAVEL & SETTLEMENT",
        # Localized event labels for use in {event} placeholders
        "event_marriage": "Marriage",
        "event_career": "Career & Profession",
        "event_health": "Health & Vitality",
        "event_childbirth": "Childbirth & Progeny",
        "event_finance": "Finance & Wealth",
        "event_education": "Education & Learning",
        "event_property": "Property & Vehicle",
        "event_foreign_travel": "Foreign Travel & Settlement",
    },
    "as": {
        "verdict_promised": "দৃঢ়ভাৱে সম্ভৱ",
        "verdict_likely": "সম্ভাৱনা প্ৰবল",
        "verdict_delayed": "বিলম্বিত কিন্তু সম্ভৱ",
        "verdict_denied": "অস্বীকৃত বা অতি কঠিন",
        "verdict_mixed": "মিশ্ৰিত ইংগিত",
        "confidence_high": "উচ্চ",
        "confidence_medium": "মধ্যম",
        "confidence_low": "নিম্ন",
        "csl_signifies": "{cusp_label} কাস্পৰ উপ-অধিপতি হৈছে {sub_lord}। {sub_lord}-এ এই ঘৰসমূহ সূচিত কৰে: {houses}।",
        "positive_factor": "✓ ইতিবাচক: {sub_lord}-এ {house} নং ঘৰ ({meaning}) সূচিত কৰে, যি {event}-ৰ বাবে সহায়ক।",
        "negative_factor": "✗ নেতিবাচক: {sub_lord}-এ {house} নং ঘৰ ({meaning}) সূচিত কৰে, যি {event}-ত বাধা দিয়ে।",
        "neutral_factor": "○ নিৰপেক্ষ: {sub_lord}-এ {house} নং ঘৰ ({meaning}) সূচিত কৰে।",
        "favorable_lord": "✓ {sub_lord} {event}-ৰ বাবে স্বাভাৱিকভাৱে অনুকূল গ্ৰহ।",
        "unfavorable_lord": "✗ {sub_lord} {event}-ৰ বাবে স্বাভাৱিকভাৱে প্ৰতিকূল গ্ৰহ।",
        "secondary_csl": "{cusp_label} কাস্পৰ উপ-অধিপতি হৈছে {sub_lord}। {sub_lord}-এ এই ঘৰসমূহ সূচিত কৰে: {houses}।",
        "overall_positive": "সামগ্ৰিকভাৱে, {event} সম্ভৱ কাৰণ {cusp_label} কাস্পৰ উপ-অধিপতি {sub_lord}-এ সহায়ক ঘৰ {pos_houses} দৃঢ়ভাৱে সূচিত কৰে।",
        "overall_negative": "সামগ্ৰিকভাৱে, {event}-ত অস্বীকৃতি/বাধা আছে কাৰণ {cusp_label} কাস্পৰ উপ-অধিপতি {sub_lord}-এ প্ৰধানকৈ বাধাজনক ঘৰ {neg_houses} সূচিত কৰে।",
        "overall_delayed": "সামগ্ৰিকভাৱে, {event} বিলম্বিত কিন্তু সম্ভৱ। {cusp_label} কাস্পৰ উপ-অধিপতি {sub_lord}-ৰ মিশ্ৰিত সূচনা আছে। অনুকূল দশা কালত ই ফলৱতী হ'ব পাৰে।",
        "overall_mixed": "সামগ্ৰিকভাৱে, {event}-ত মিশ্ৰিত ইংগিত আছে। {cusp_label} কাস্পৰ উপ-অধিপতি {sub_lord}-এ সহায়ক আৰু বাধাজনক দুয়োটা ঘৰ সূচিত কৰে। ফলাফল চলি থকা দশা আৰু গোচৰৰ ওপৰত নিৰ্ভৰ কৰিব।",
        "dasha_timing": "এই ঘটনা {lord}-ৰ মহাদশা/ভুক্তি কালত সংঘটিত হোৱাৰ সম্ভাৱনা সৰ্বাধিক।",
        "remedy_note": "ৰত্ন ধাৰণ, মন্ত্ৰ জপ, বা দান-দক্ষিণাৰ দৰে প্ৰতিকাৰমূলক ব্যৱস্থাই নেতিবাচক প্ৰভাৱ কমাব পাৰে।",
        "section_marriage": "বিবাহ আৰু সম্পৰ্ক",
        "section_career": "কৰ্মজীৱন আৰু বৃত্তি",
        "section_health": "স্বাস্থ্য আৰু জীৱনীশক্তি",
        "section_childbirth": "সন্তান আৰু বংশবৃদ্ধি",
        "section_finance": "অৰ্থ আৰু ধন-সম্পত্তি",
        "section_education": "শিক্ষা আৰু জ্ঞান",
        "section_property": "সম্পত্তি আৰু বাহন",
        "section_foreign_travel": "বিদেশ ভ্ৰমণ আৰু বসতি",
        # Localized event labels for use in {event} placeholders
        "event_marriage": "বিবাহ",
        "event_career": "কৰ্মজীৱন",
        "event_health": "স্বাস্থ্য",
        "event_childbirth": "সন্তান লাভ",
        "event_finance": "অৰ্থ-সম্পত্তি",
        "event_education": "শিক্ষা",
        "event_property": "সম্পত্তি আৰু বাহন",
        "event_foreign_travel": "বিদেশ ভ্ৰমণ",
        "event_love_affair": "প্ৰেম-সম্পৰ্ক",
        "event_divorce": "বিবাহ বিচ্ছেদ",
        "event_job_promotion": "চাকৰি / পদোন্নতি",
        "event_transfer": "ইচ্ছিত বদলি",
        "event_job_loss": "চাকৰি হেৰুওৱা / নিলম্বন",
        "event_business_success": "ব্যৱসায়িক সফলতা",
        "event_financial_gain": "আৰ্থিক লাভ / ঋণ",
        "event_money_loss": "অৰ্থ হানি / চুৰি",
        "event_buy_property": "সম্পত্তি / বাহন ক্ৰয়",
        "event_sell_property": "সম্পত্তি / বাহন বিক্ৰী",
        "event_settle_abroad": "বিদেশত বসতি / PR / ভিছা",
        "event_sickness": "ৰোগ / অসুস্থতা",
        "event_cure_recovery": "আৰোগ্য / পুনৰুদ্ধাৰ",
        "event_litigation": "মোকৰ্দমা জয়",
        "section_love_affair": "প্ৰেম আৰু সম্পৰ্ক",
        "section_divorce": "বিবাহ বিচ্ছেদ আৰু পৃথক্কৰণ",
        "section_job_promotion": "চাকৰি আৰু পদোন্নতি",
        "section_transfer": "বদলি আৰু স্থানান্তৰ",
        "section_job_loss": "চাকৰি হানি আৰু নিলম্বন",
        "section_business_success": "ব্যৱসায়িক সফলতা",
        "section_financial_gain": "আৰ্থিক লাভ আৰু ঋণ",
        "section_money_loss": "অৰ্থ হানি আৰু চুৰি",
        "section_buy_property": "সম্পত্তি আৰু বাহন ক্ৰয়",
        "section_sell_property": "সম্পত্তি আৰু বাহন বিক্ৰী",
        "section_settle_abroad": "বিদেশত বসতি / PR / ভিছা",
        "section_sickness": "ৰোগ আৰু অসুস্থতা",
        "section_cure_recovery": "আৰোগ্য আৰু পুনৰুদ্ধাৰ",
        "section_litigation": "মোকৰ্দমা আৰু আদালত",
    },
    "bn": {
        "verdict_promised": "দৃঢ়ভাবে সম্ভব",
        "verdict_likely": "সম্ভাবনা প্রবল",
        "verdict_delayed": "বিলম্বিত কিন্তু সম্ভব",
        "verdict_denied": "অস্বীকৃত বা অতি কঠিন",
        "verdict_mixed": "মিশ্রিত ইঙ্গিত",
        "confidence_high": "উচ্চ",
        "confidence_medium": "মধ্যম",
        "confidence_low": "নিম্ন",
        "csl_signifies": "{cusp_label} কাস্পের উপ-অধিপতি হল {sub_lord}। {sub_lord} এই ঘরগুলি সূচিত করে: {houses}।",
        "positive_factor": "✓ ইতিবাচক: {sub_lord} {house} নং ঘর ({meaning}) সূচিত করে, যা {event}-এর জন্য সহায়ক।",
        "negative_factor": "✗ নেতিবাচক: {sub_lord} {house} নং ঘর ({meaning}) সূচিত করে, যা {event}-এ বাধা দেয়।",
        "neutral_factor": "○ নিরপেক্ষ: {sub_lord} {house} নং ঘর ({meaning}) সূচিত করে।",
        "favorable_lord": "✓ {sub_lord} {event}-এর জন্য স্বাভাবিকভাবে অনুকূল গ্রহ।",
        "unfavorable_lord": "✗ {sub_lord} {event}-এর জন্য স্বাভাবিকভাবে প্রতিকূল গ্রহ।",
        "secondary_csl": "{cusp_label} কাস্পের উপ-অধিপতি হল {sub_lord}। {sub_lord} এই ঘরগুলি সূচিত করে: {houses}।",
        "overall_positive": "সামগ্রিকভাবে, {event} সম্ভব কারণ {cusp_label} কাস্পের উপ-অধিপতি {sub_lord} সহায়ক ঘর {pos_houses} দৃঢ়ভাবে সূচিত করে।",
        "overall_negative": "সামগ্রিকভাবে, {event}-এ অস্বীকৃতি/বাধা আছে কারণ {cusp_label} কাস্পের উপ-অধিপতি {sub_lord} প্রধানত বাধাজনক ঘর {neg_houses} সূচিত করে।",
        "overall_delayed": "সামগ্রিকভাবে, {event} বিলম্বিত কিন্তু সম্ভব। {cusp_label} কাস্পের উপ-অধিপতি {sub_lord}-এর মিশ্রিত সূচনা আছে। অনুকূল দশা কালে এটি ফলবতী হতে পারে।",
        "overall_mixed": "সামগ্রিকভাবে, {event}-এ মিশ্রিত ইঙ্গিত আছে। {cusp_label} কাস্পের উপ-অধিপতি {sub_lord} সহায়ক এবং বাধাজনক উভয় ঘর সূচিত করে। ফলাফল চলমান দশা এবং গোচরের উপর নির্ভর করবে।",
        "dasha_timing": "এই ঘটনা {lord}-এর মহাদশা/ভুক্তি কালে সংঘটিত হওয়ার সম্ভাবনা সর্বাধিক।",
        "remedy_note": "রত্ন ধারণ, মন্ত্র জপ, বা দান-দক্ষিণার মতো প্রতিকারমূলক ব্যবস্থা নেতিবাচক প্রভাব কমাতে পারে।",
        "section_marriage": "বিবাহ এবং সম্পর্ক",
        "section_career": "কর্মজীবন এবং বৃত্তি",
        "section_health": "স্বাস্থ্য এবং জীবনীশক্তি",
        "section_childbirth": "সন্তান এবং বংশবৃদ্ধি",
        "section_finance": "অর্থ এবং ধন-সম্পত্তি",
        "section_education": "শিক্ষা এবং জ্ঞান",
        "section_property": "সম্পত্তি এবং বাহন",
        "section_foreign_travel": "বিদেশ ভ্রমণ এবং বসতি",
        # Localized event labels for use in {event} placeholders
        "event_marriage": "বিবাহ",
        "event_career": "কর্মজীবন",
        "event_health": "স্বাস্থ্য",
        "event_childbirth": "সন্তান লাভ",
        "event_finance": "অর্থ-সম্পত্তি",
        "event_education": "শিক্ষা",
        "event_property": "সম্পত্তি এবং বাহন",
        "event_foreign_travel": "বিদেশ ভ্রমণ",
        "event_love_affair": "প্রেম-সম্পর্ক",
        "event_divorce": "বিবাহ বিচ্ছেদ",
        "event_job_promotion": "চাকরি / পদোন্নতি",
        "event_transfer": "ইচ্ছিত বদলি",
        "event_job_loss": "চাকরি হারানো / সাসপেনশন",
        "event_business_success": "ব্যবসায়িক সফলতা",
        "event_financial_gain": "আর্থিক লাভ / ঋণ",
        "event_money_loss": "অর্থ হানি / চুরি",
        "event_buy_property": "সম্পত্তি / বাহন ক্রয়",
        "event_sell_property": "সম্পত্তি / বাহন বিক্রয়",
        "event_settle_abroad": "বিদেশে বসতি / PR / ভিসা",
        "event_sickness": "রোগ / অসুস্থতা",
        "event_cure_recovery": "আরোগ্য / পুনরুদ্ধার",
        "event_litigation": "মোকদ্দমা জয়",
        "section_love_affair": "প্রেম এবং সম্পর্ক",
        "section_divorce": "বিবাহ বিচ্ছেদ এবং পৃথক্করণ",
        "section_job_promotion": "চাকরি এবং পদোন্নতি",
        "section_transfer": "বদলি এবং স্থানান্তর",
        "section_job_loss": "চাকরি হানি এবং সাসপেনশন",
        "section_business_success": "ব্যবসায়িক সফলতা",
        "section_financial_gain": "আর্থিক লাভ এবং ঋণ",
        "section_money_loss": "অর্থ হানি এবং চুরি",
        "section_buy_property": "সম্পত্তি এবং বাহন ক্রয়",
        "section_sell_property": "সম্পত্তি এবং বাহন বিক্রয়",
        "section_settle_abroad": "বিদেশে বসতি / PR / ভিসা",
        "section_sickness": "রোগ এবং অসুস্থতা",
        "section_cure_recovery": "আরোগ্য এবং পুনরুদ্ধার",
        "section_litigation": "মোকদ্দমা এবং আদালত",
    },
    "hi": {
        "verdict_promised": "दृढ़ता से संभव",
        "verdict_likely": "संभावना प्रबल",
        "verdict_delayed": "विलंबित किंतु संभव",
        "verdict_denied": "अस्वीकृत या अति कठिन",
        "verdict_mixed": "मिश्रित संकेत",
        "confidence_high": "उच्च",
        "confidence_medium": "मध्यम",
        "confidence_low": "निम्न",
        "csl_signifies": "{cusp_label} कस्प का उप-स्वामी {sub_lord} है। {sub_lord} इन भावों को सूचित करता है: {houses}।",
        "positive_factor": "✓ सकारात्मक: {sub_lord} भाव {house} ({meaning}) को सूचित करता है, जो {event} के लिए सहायक है।",
        "negative_factor": "✗ नकारात्मक: {sub_lord} भाव {house} ({meaning}) को सूचित करता है, जो {event} में बाधा डालता है।",
        "neutral_factor": "○ तटस्थ: {sub_lord} भाव {house} ({meaning}) को सूचित करता है।",
        "favorable_lord": "✓ {sub_lord} {event} के लिए स्वाभाविक रूप से अनुकूल ग्रह है।",
        "unfavorable_lord": "✗ {sub_lord} {event} के लिए स्वाभाविक रूप से प्रतिकूल ग्रह है।",
        "secondary_csl": "{cusp_label} कस्प का उप-स्वामी {sub_lord} है। {sub_lord} इन भावों को सूचित करता है: {houses}।",
        "overall_positive": "कुल मिलाकर, {event} संभव है क्योंकि {cusp_label} कस्प का उप-स्वामी {sub_lord} सहायक भाव {pos_houses} को दृढ़ता से सूचित करता है।",
        "overall_negative": "कुल मिलाकर, {event} में अस्वीकृति/बाधा है क्योंकि {cusp_label} कस्प का उप-स्वामी {sub_lord} मुख्यतः बाधाजनक भाव {neg_houses} को सूचित करता है।",
        "overall_delayed": "कुल मिलाकर, {event} विलंबित किंतु संभव है। {cusp_label} कस्प के उप-स्वामी {sub_lord} के मिश्रित संकेत हैं। अनुकूल दशा काल में यह फलित हो सकता है।",
        "overall_mixed": "कुल मिलाकर, {event} में मिश्रित संकेत हैं। {cusp_label} कस्प का उप-स्वामी {sub_lord} सहायक और बाधाजनक दोनों भावों को सूचित करता है। परिणाम चल रही दशा और गोचर पर निर्भर करेगा।",
        "dasha_timing": "यह घटना {lord} की महादशा/भुक्ति काल में घटित होने की सर्वाधिक संभावना है।",
        "remedy_note": "रत्न धारण, मंत्र जप, या दान-दक्षिणा जैसे प्रतिकारात्मक उपाय नकारात्मक प्रभाव को कम कर सकते हैं।",
        "section_marriage": "विवाह और संबंध",
        "section_career": "करियर और व्यवसाय",
        "section_health": "स्वास्थ्य और जीवन शक्ति",
        "section_childbirth": "संतान और वंश वृद्धि",
        "section_finance": "वित्त और धन-संपत्ति",
        "section_education": "शिक्षा और ज्ञान",
        "section_property": "संपत्ति और वाहन",
        "section_foreign_travel": "विदेश यात्रा और निवास",
        # Localized event labels for use in {event} placeholders
        "event_marriage": "विवाह",
        "event_career": "करियर और व्यवसाय",
        "event_health": "स्वास्थ्य",
        "event_childbirth": "संतान प्राप्ति",
        "event_finance": "वित्त और धन",
        "event_education": "शिक्षा",
        "event_property": "संपत्ति और वाहन",
        "event_foreign_travel": "विदेश यात्रा",
        "event_love_affair": "प्रेम-संबंध",
        "event_divorce": "तलाक / अलगाव",
        "event_job_promotion": "नौकरी / पदोन्नति",
        "event_transfer": "इच्छित स्थानांतरण",
        "event_job_loss": "नौकरी छूटना / निलंबन",
        "event_business_success": "व्यावसायिक सफलता",
        "event_financial_gain": "आर्थिक लाभ / ऋण",
        "event_money_loss": "धन हानि / चोरी",
        "event_buy_property": "संपत्ति / वाहन खरीद",
        "event_sell_property": "संपत्ति / वाहन बिक्री",
        "event_settle_abroad": "विदेश में बसना / PR / वीज़ा",
        "event_sickness": "रोग / बीमारी",
        "event_cure_recovery": "आरोग्य / स्वास्थ्य लाभ",
        "event_litigation": "मुकदमा जीत",
        "section_love_affair": "प्रेम और संबंध",
        "section_divorce": "तलाक और अलगाव",
        "section_job_promotion": "नौकरी और पदोन्नति",
        "section_transfer": "स्थानांतरण और पुनर्स्थापन",
        "section_job_loss": "नौकरी हानि और निलंबन",
        "section_business_success": "व्यावसायिक सफलता",
        "section_financial_gain": "आर्थिक लाभ और ऋण",
        "section_money_loss": "धन हानि और चोरी",
        "section_buy_property": "संपत्ति और वाहन खरीद",
        "section_sell_property": "संपत्ति और वाहन बिक्री",
        "section_settle_abroad": "विदेश में बसना / PR / वीज़ा",
        "section_sickness": "रोग और बीमारी",
        "section_cure_recovery": "आरोग्य और स्वास्थ्य लाभ",
        "section_litigation": "मुकदमा और न्यायालय",
    }
}


# ═══════════════════════════════════════════════════════════════
# CORE PREDICTION FUNCTIONS
# ═══════════════════════════════════════════════════════════════

def _get_csl_signified_houses(chart: Dict, cusp_num: int) -> Tuple[str, List[int]]:
    """
    Get the sub-lord of a house cusp and the houses it signifies.

    Uses the 4-level KP significator table (kp_significators) to find
    all houses signified by the cuspal sub-lord planet.

    Args:
        chart: Complete KP chart dict from calculate_kp_chart()
        cusp_num: House number (1-12)

    Returns:
        Tuple of (sub_lord_name, list_of_signified_house_numbers)
    """
    # Get the sub-lord of the specified cusp
    cusp_data = chart["cusps"][cusp_num - 1]
    sub_lord = cusp_data["sub_lord"]

    # Get all houses signified by this sub-lord planet
    kp_sigs = chart["kp_significators"]["by_planet"]
    if sub_lord in kp_sigs:
        signified_houses = kp_sigs[sub_lord]["all_houses"]
    else:
        signified_houses = []

    return sub_lord, signified_houses


def _classify_houses(signified_houses: List[int],
                     positive: List[int],
                     negative: List[int],
                     neutral: List[int]) -> Tuple[List[int], List[int], List[int]]:
    """
    Classify signified houses into positive, negative, and neutral categories
    based on the KP rule definitions.

    Args:
        signified_houses: Houses signified by the CSL
        positive: List of positive house numbers for this event
        negative: List of negative house numbers for this event
        neutral: List of neutral house numbers for this event

    Returns:
        Tuple of (pos_found, neg_found, neu_found)
    """
    pos_found = [h for h in signified_houses if h in positive]
    neg_found = [h for h in signified_houses if h in negative]
    neu_found = [h for h in signified_houses if h in neutral]
    return pos_found, neg_found, neu_found


def _determine_verdict(pos_houses: List[int], neg_houses: List[int],
                       sub_lord: str, favorable_lords: List[str],
                       unfavorable_lords: List[str]) -> Dict:
    """
    Determine the prediction verdict based on the balance of positive
    vs negative house significations and the natural nature of the CSL.

    KP Verdict Logic:
      - If positive houses >= 2 AND negative houses == 0 → STRONGLY PROMISED
      - If positive houses >= 2 AND negative houses <= 1 → LIKELY PROMISED
      - If positive houses >= 1 AND negative houses >= 2 → DELAYED
      - If positive houses == 0 AND negative houses >= 2 → DENIED
      - Otherwise → MIXED

    Args:
        pos_houses: Positive houses signified by the CSL
        neg_houses: Negative houses signified by the CSL
        sub_lord: The CSL planet name
        favorable_lords: Naturally favorable planets for this event
        unfavorable_lords: Naturally unfavorable planets for this event

    Returns:
        Dict with verdict, confidence, and score
    """
    pos_count = len(pos_houses)
    neg_count = len(neg_houses)

    # Base score: +1 per positive house, -1 per negative house
    score = pos_count - neg_count

    # Adjust for natural benefic/malefic nature
    if sub_lord in favorable_lords:
        score += 1
    if sub_lord in unfavorable_lords:
        score -= 1

    # Determine verdict
    if pos_count >= 2 and neg_count == 0:
        verdict = "promised"
        confidence = "high"
    elif pos_count >= 2 and neg_count <= 1:
        verdict = "likely"
        confidence = "medium"
    elif pos_count >= 1 and neg_count >= 2:
        verdict = "delayed"
        confidence = "medium"
    elif pos_count == 0 and neg_count >= 2:
        verdict = "denied"
        confidence = "high"
    elif pos_count == 0 and neg_count == 0:
        verdict = "mixed"
        confidence = "low"
    else:
        verdict = "mixed"
        confidence = "low"

    return {
        "verdict": verdict,
        "confidence": confidence,
        "score": score,
        "pos_count": pos_count,
        "neg_count": neg_count
    }


def _generate_explanation(event_key: str, rule: Dict,
                          sub_lord: str, pos_houses: List[int],
                          neg_houses: List[int], neu_houses: List[int],
                          verdict_info: Dict,
                          secondary_data: Optional[Dict],
                          lang: str) -> Dict:
    """
    Generate the dynamic explanation text blocks for a prediction.

    Creates a structured explanation showing WHY the prediction was made,
    with individual factor lines and an overall summary.

    Args:
        event_key: Key in KP_RULES (e.g., "marriage")
        rule: The rule definition dict
        sub_lord: The CSL planet name
        pos_houses: Positive houses signified
        neg_houses: Negative houses signified
        neu_houses: Neutral houses signified
        verdict_info: Verdict dict from _determine_verdict
        secondary_data: Optional secondary CSL data dict
        lang: Language code

    Returns:
        Dict with explanation text blocks
    """
    t = I18N_TEMPLATES.get(lang, I18N_TEMPLATES["en"])
    event_label = rule["label_en"]
    # Use localized event label if available, otherwise fall back to English
    event_label_local = t.get(f"event_{event_key}", event_label)
    cusp_num = rule["cusp"]
    cusp_label = f"{cusp_num}{'th' if lang == 'en' else 'ম' if lang in ('as','bn') else 'वाँ'}"

    # --- Build factor lines ---
    factors = []

    # Primary CSL statement
    all_houses = pos_houses + neg_houses + neu_houses
    house_str = ", ".join(str(h) for h in sorted(set(all_houses))) if all_houses else "none"
    factors.append({
        "type": "info",
        "text": t["csl_signifies"].format(
            cusp_label=cusp_label, sub_lord=sub_lord, houses=house_str
        )
    })

    # Positive factors
    for h in sorted(pos_houses):
        meaning = HOUSE_MEANINGS.get(h, "")
        factors.append({
            "type": "positive",
            "text": t["positive_factor"].format(
                sub_lord=sub_lord, house=h, meaning=meaning, event=event_label_local
            )
        })

    # Negative factors
    for h in sorted(neg_houses):
        meaning = HOUSE_MEANINGS.get(h, "")
        factors.append({
            "type": "negative",
            "text": t["negative_factor"].format(
                sub_lord=sub_lord, house=h, meaning=meaning, event=event_label_local
            )
        })

    # Neutral factors
    for h in sorted(neu_houses):
        meaning = HOUSE_MEANINGS.get(h, "")
        factors.append({
            "type": "neutral",
            "text": t["neutral_factor"].format(
                sub_lord=sub_lord, house=h, meaning=meaning
            )
        })

    # Natural benefic/malefic note
    if sub_lord in rule["favorable_lords"]:
        factors.append({
            "type": "positive",
            "text": t["favorable_lord"].format(sub_lord=sub_lord, event=event_label_local)
        })
    elif sub_lord in rule["unfavorable_lords"]:
        factors.append({
            "type": "negative",
            "text": t["unfavorable_lord"].format(sub_lord=sub_lord, event=event_label_local)
        })

    # Secondary CSL (if applicable)
    if secondary_data:
        sec_sub_lord = secondary_data["sub_lord"]
        sec_houses = secondary_data["signified_houses"]
        sec_house_str = ", ".join(str(h) for h in sorted(sec_houses)) if sec_houses else "none"
        sec_cusp = secondary_data["cusp_num"]
        sec_label = f"{sec_cusp}{'th' if lang == 'en' else 'ম' if lang in ('as','bn') else 'वाँ'}"
        factors.append({
            "type": "info",
            "text": t["secondary_csl"].format(
                cusp_label=sec_label, sub_lord=sec_sub_lord, houses=sec_house_str
            )
        })

    # --- Overall summary ---
    verdict = verdict_info["verdict"]
    pos_str = ", ".join(str(h) for h in sorted(pos_houses)) if pos_houses else "none"
    neg_str = ", ".join(str(h) for h in sorted(neg_houses)) if neg_houses else "none"

    if verdict == "promised":
        summary = t["overall_positive"].format(
            event=event_label_local, cusp_label=cusp_label,
            sub_lord=sub_lord, pos_houses=pos_str
        )
    elif verdict == "likely":
        summary = t["overall_positive"].format(
            event=event_label_local, cusp_label=cusp_label,
            sub_lord=sub_lord, pos_houses=pos_str
        )
    elif verdict == "denied":
        summary = t["overall_negative"].format(
            event=event_label_local, cusp_label=cusp_label,
            sub_lord=sub_lord, neg_houses=neg_str
        )
    elif verdict == "delayed":
        summary = t["overall_delayed"].format(
            event=event_label_local, cusp_label=cusp_label, sub_lord=sub_lord
        )
    else:
        summary = t["overall_mixed"].format(
            event=event_label_local, cusp_label=cusp_label, sub_lord=sub_lord
        )

    # --- Dasha timing hint ---
    timing_hint = ""
    if pos_houses and verdict in ("promised", "likely", "delayed"):
        # The CSL itself is the best dasha lord for timing
        timing_hint = t["dasha_timing"].format(lord=sub_lord)

    return {
        "verdict": t.get(f"verdict_{verdict}", verdict),
        "confidence": t.get(f"confidence_{verdict_info['confidence']}",
                             verdict_info["confidence"]),
        "score": verdict_info["score"],
        "factors": factors,
        "summary": summary,
        "timing_hint": timing_hint,
        "remedy_note": t["remedy_note"] if verdict in ("delayed", "denied", "mixed") else ""
    }


def predict_single_event(chart: Dict, event_key: str,
                         lang: str = "en") -> Dict:
    """
    Generate a KP prediction for a single life event.

    This is the core prediction function. It:
      1. Gets the relevant cusp sub-lord(s)
      2. Finds which houses the CSL signifies
      3. Classifies houses as positive/negative/neutral
      4. Determines the verdict
      5. Generates explanation text

    Args:
        chart: Complete KP chart dict from calculate_kp_chart()
        event_key: Key in KP_RULES (e.g., "marriage", "career", "health")
        lang: Language code ("en", "as", "bn", "hi")

    Returns:
        Prediction dict with verdict, confidence, factors, summary, etc.
    """
    if event_key not in KP_RULES:
        return {"error": f"Unknown event key: {event_key}"}

    rule = KP_RULES[event_key]
    t = I18N_TEMPLATES.get(lang, I18N_TEMPLATES["en"])

    # --- Primary CSL analysis ---
    cusp_num = rule["cusp"]
    sub_lord, signified_houses = _get_csl_signified_houses(chart, cusp_num)

    pos_houses, neg_houses, neu_houses = _classify_houses(
        signified_houses,
        rule["positive_houses"],
        rule["negative_houses"],
        rule["neutral_houses"]
    )

    verdict_info = _determine_verdict(
        pos_houses, neg_houses, sub_lord,
        rule["favorable_lords"], rule["unfavorable_lords"]
    )

    # --- Secondary CSL analysis (if applicable) ---
    secondary_data = None
    if "secondary_cusp" in rule:
        sec_cusp = rule["secondary_cusp"]
        sec_sub_lord, sec_signified = _get_csl_signified_houses(chart, sec_cusp)
        secondary_data = {
            "cusp_num": sec_cusp,
            "sub_lord": sec_sub_lord,
            "signified_houses": sec_signified
        }

        # Adjust verdict based on secondary CSL
        sec_pos, sec_neg, _ = _classify_houses(
            sec_signified,
            rule["positive_houses"],
            rule["negative_houses"],
            rule["neutral_houses"]
        )
        # Secondary CSL can boost or reduce confidence
        if sec_pos and not sec_neg:
            verdict_info["score"] += 1
        if sec_neg and not sec_pos:
            verdict_info["score"] -= 1

    # --- Generate explanation ---
    explanation = _generate_explanation(
        event_key, rule, sub_lord,
        pos_houses, neg_houses, neu_houses,
        verdict_info, secondary_data, lang
    )

    # --- Extract CSL planet's nakshatra & sub-lord details ---
    csl_nakshatra = ""
    csl_nakshatra_lord = ""
    csl_nakshatra_lord_local = ""
    csl_sub_lord_of_planet = ""
    csl_sub_lord_of_planet_local = ""
    csl_rasi = ""
    csl_rasi_local = ""
    csl_nak_idx = -1

    if sub_lord and sub_lord in chart.get("planets", {}):
        csl_planet_data = chart["planets"][sub_lord]
        csl_nakshatra = csl_planet_data.get("nak_name", "")
        csl_nakshatra_lord = csl_planet_data.get("star_lord", "")
        csl_nakshatra_lord_local = csl_planet_data.get("star_lord_local", "")
        csl_sub_lord_of_planet = csl_planet_data.get("sub_lord", "")
        csl_sub_lord_of_planet_local = csl_planet_data.get("sub_lord_local", "")
        csl_rasi = csl_planet_data.get("rasi_name", "")
        csl_nak_idx = csl_planet_data.get("nak_idx", -1)

        from kp_engine import RASI_NAMES_I18N
        rasi_names = RASI_NAMES_I18N.get(lang, RASI_NAMES_I18N["en"])
        csl_rasi_idx = csl_planet_data.get("rasi_idx", 0)
        csl_rasi_local = rasi_names[csl_rasi_idx] if csl_rasi_idx < len(rasi_names) else csl_rasi

    return {
        "event_key": event_key,
        "event_label": rule["label_en"],
        "section_title": t.get(f"section_{event_key}", rule["label_en"]),
        "primary_cusp": cusp_num,
        "csl_planet": sub_lord,
        "csl_nakshatra": csl_nakshatra,
        "csl_nakshatra_lord": csl_nakshatra_lord,
        "csl_nakshatra_lord_local": csl_nakshatra_lord_local,
        "csl_sub_lord": csl_sub_lord_of_planet,
        "csl_sub_lord_local": csl_sub_lord_of_planet_local,
        "csl_rasi": csl_rasi,
        "csl_rasi_local": csl_rasi_local,
        "csl_nak_idx": csl_nak_idx,
        "signified_houses": signified_houses,
        "positive_houses": pos_houses,
        "negative_houses": neg_houses,
        "neutral_houses": neu_houses,
        "secondary_csl": secondary_data,
        **explanation
    }


def analyze_chart(chart: Dict, lang: str = "en",
                  events: Optional[List[str]] = None) -> Dict:
    """
    Analyze a complete KP chart and generate predictions for all
    major life events.

    This is the MAIN entry point for the prediction engine.
    It runs all event predictions and returns a comprehensive
    analysis dict ready for frontend consumption.

    Args:
        chart: Complete KP chart dict from calculate_kp_chart()
        lang: Language code ("en", "as", "bn", "hi")
        events: Optional list of event keys to analyze.
                If None, analyzes ALL events.
                Valid keys: marriage, career, health, childbirth,
                           finance, education, property, foreign_travel

    Returns:
        Comprehensive analysis dict with:
            - predictions: Dict of event_key → prediction dict
            - summary: Overall chart summary
            - language: Language used
            - chart_info: Brief chart reference data

    Example:
        >>> from kp_engine import calculate_kp_chart
        >>> from kp_prediction_engine import analyze_chart
        >>> chart = calculate_kp_chart(1990, 5, 15, 10.5, 26.14, 91.74, 5.5, "as")
        >>> analysis = analyze_chart(chart, "as")
        >>> print(analysis["predictions"]["marriage"]["summary"])
    """
    if events is None:
        events = list(KP_RULES.keys())

    t = I18N_TEMPLATES.get(lang, I18N_TEMPLATES["en"])

    predictions = {}
    for event_key in events:
        if event_key in KP_RULES:
            predictions[event_key] = predict_single_event(chart, event_key, lang)

    # --- Generate overall chart summary ---
    overall_notes = []
    for ek, pred in predictions.items():
        verdict = pred.get("verdict", "")
        csl = pred.get("csl_planet", "?")
        if "promised" in pred.get("verdict", "").lower() or "সম্ভৱ" in verdict or "সম্ভব" in verdict or "संभव" in verdict:
            overall_notes.append(f"✓ {pred['event_label']}: {verdict} (CSL: {csl})")
        elif "denied" in pred.get("verdict", "").lower() or "অস্বীকৃত" in verdict or "अस्वीकृत" in verdict:
            overall_notes.append(f"✗ {pred['event_label']}: {verdict} (CSL: {csl})")
        else:
            overall_notes.append(f"○ {pred['event_label']}: {verdict} (CSL: {csl})")

    return {
        "predictions": predictions,
        "overall_notes": overall_notes,
        "language": lang,
        "chart_info": {
            "ascendant": chart["ascendant"]["rasi_name"],
            "ayanamsa": chart["ayanamsa"],
            "moon_nakshatra": chart["dasha"]["birth_data"]["moon_nakshatra"],
            "birth_mahadasha": chart["dasha"]["birth_data"]["mahadasha"]
        }
    }


def prediction_to_json(analysis: Dict) -> Dict:
    """
    Ensure the analysis dict is fully JSON-serializable.
    (It already is, but this provides a clean copy.)
    """
    import copy
    return copy.deepcopy(analysis)


# ═══════════════════════════════════════════════════════════════
# QUERY-BASED PREDICTION — 6-STEP KP PROTOCOL
# ═══════════════════════════════════════════════════════════════

# Keyword-to-event mapping for query matching
QUERY_KEYWORDS = {
    "marriage": ["marriage", "wedding", "spouse", "wife", "husband", "marry", "married", "matrimony", "বিবাহ", "বিয়ে", "বিয়া", "বিয়া", "विवाह", "शादी"],
    "love_affair": ["love", "affair", "romance", "girlfriend", "boyfriend", "dating", "relationship", "প্রেম", "प्यार", "प्रेम", "সম্পৰ্ক"],
    "divorce": ["divorce", "separation", "breakup", "split", "separate", "separated", "বিচ্ছেদ", "तलाक", "अलगाव", "পৃথক"],
    "childbirth": ["child", "baby", "pregnancy", "progeny", "son", "daughter", "birth", "children", "সন্তান", "संतान", "बच्चा", "শিশু"],
    "job_promotion": ["job", "promotion", "employment", "work", "career", "profession", "চাকৰি", "চাকরি", "नौकरी", "पदोन्नति", "কাজ"],
    "transfer": ["transfer", "relocation", "move", "relocate", "বদলি", "स्थानांतरण", "স্থানান্তৰ"],
    "job_loss": ["job loss", "suspension", "fired", "terminated", "layoff", "চাকৰি হানি", "नौकरी छूटना", "চাকরি হারানো"],
    "business_success": ["business", "enterprise", "startup", "company", "venture", "ব্যৱসায়", "व्यवसाय", "ব্যবসা"],
    "financial_gain": ["loan", "financial gain", "income", "profit", "money gain", "wealth", "ঋণ", "आर्थिक लाभ", "ऋण", "ধন"],
    "money_loss": ["money loss", "theft", "stolen", "financial loss", "debt", "চুরি", "चोरी", "धन हानि", "চুৰি"],
    "buy_property": ["buy property", "purchase", "buy house", "buy car", "buy vehicle", "buy land", "buying", "সম্পত্তি ক্ৰয়", "संपत्ति खरीद", "সম্পত্তি ক্রয়"],
    "sell_property": ["sell property", "sell house", "sell car", "sell vehicle", "sell land", "selling", "সম্পত্তি বিক্ৰী", "संपत्ति बिक्री", "সম্পত্তি বিক্রয়"],
    "foreign_travel": ["foreign travel", "abroad", "overseas", "travel", "journey", "trip", "বিদেশ", "विदेश यात्रा", "ভ্ৰমণ"],
    "settle_abroad": ["settle abroad", "PR", "visa", "immigration", "citizenship", "green card", "বিদেশত বসতি", "विदेश में बसना", "বিদেশে বসতি"],
    "sickness": ["sickness", "disease", "illness", "health problem", "sick", "ৰোগ", "रोग", "बीमारी", "অসুস্থ"],
    "cure_recovery": ["cure", "recovery", "heal", "treatment", "recover", "আৰোগ্য", "आरोग्य", "সুস্থ"],
    "litigation": ["litigation", "court", "lawsuit", "legal", "case", "lawyer", "মোকৰ্দমা", "मुकदमा", "মামলা"],
}


def _match_query_to_event(query: str) -> Optional[str]:
    """Map a free-text query to the closest KP event key using keyword matching."""
    q = query.lower().strip()
    best_event = None
    best_score = 0
    for event_key, keywords in QUERY_KEYWORDS.items():
        score = sum(1 for kw in keywords if kw.lower() in q)
        if score > best_score:
            best_score = score
            best_event = event_key
    return best_event if best_score > 0 else None


def _get_significators_for_event(chart: Dict, event_key: str) -> Dict:
    """
    Generate the 4-level significator list for an event's required houses.
    Returns planets that signify the positive houses for the event.
    """
    rule = KP_RULES.get(event_key, {})
    pos_houses = set(rule.get("positive_houses", []))
    kp_sigs = chart["kp_significators"]["by_planet"]

    sigs = {}
    for planet, sig_data in kp_sigs.items():
        all_h = set(sig_data.get("all_houses", []))
        matched = sorted(pos_houses & all_h)
        if matched:
            sigs[planet] = {
                "matched_houses": matched,
                "level1": sig_data.get("level1", []),
                "level2": sig_data.get("level2", []),
                "level3": sig_data.get("level3", []),
                "level4": sig_data.get("level4", []),
            }
    return sigs


def _planet_signifies_event(chart: Dict, event_key: str, planet: str) -> Tuple[bool, bool]:
    """Check if a planet signifies the positive or negative houses for an event.
    Returns (supports_event, obstructs_event)."""
    rule = KP_RULES.get(event_key, {})
    pos_houses = set(rule.get("positive_houses", []))
    neg_houses = set(rule.get("negative_houses", []))
    kp_sigs = chart["kp_significators"]["by_planet"]
    if planet not in kp_sigs:
        return False, False
    all_h = set(kp_sigs[planet].get("all_houses", []))
    supports = bool(all_h & pos_houses)
    obstructs = bool(all_h & neg_houses)
    return supports, obstructs


def _get_dasha_timing(chart: Dict, event_key: str, lang: str, primary_csl: str = None) -> Dict:
    """
    Find Pratyantar Dasha (PD) timing windows based on the CSL-Planet
    connection rule.

    ── KP Rule ──
    If the Primary CSL (Cusp Sub Lord) appears as Sign Lord, Star Lord
    (Nakshatra Lord), Sub Lord, or Sub-Sub Lord of ANY planet, then
    the event can happen during the Pratyantar Dasha (Antara) of that
    planet — provided the Antardasha (Bhukti) lord is ALSO a connected
    planet.

    ── Filters ──
    • Only Pratyantar Dasha (PD/Antara) level — no Bhukti-only windows.
    • Both AD lord AND PD lord must be connected to the Primary CSL.
    • Age ≥ 25 at the PD start date (includes past + future windows).
    • Within a reasonable future horizon (~15 years or up to age ~75).

    Args:
        chart: Complete KP chart dict
        event_key: Event type key
        lang: Language code
        primary_csl: The Primary CSL planet name (from Step 1)

    Returns:
        Dict with ALL matching PD windows, best_window, total_found,
        connected_planets, and primary_csl.
    """
    from datetime import datetime as dt_module, timedelta

    dasha = chart["dasha"]
    planets_data = chart.get("planets", {})

    # ── Determine birth date ──
    inp = chart.get("input", {})
    birth_year = inp.get("year")
    birth_month = inp.get("month")
    birth_day = inp.get("day")
    birth_hour = inp.get("hour", 0)

    if birth_year and birth_month and birth_day:
        birth_dt = dt_module(birth_year, birth_month, birth_day,
                             int(birth_hour), int((birth_hour % 1) * 60))
    else:
        birth_dt = None

    now = dt_module.now()
    today = now.date()

    # ── Search horizon ──
    if birth_dt:
        age_now = (now - birth_dt).days / 365.25
        max_age_years = max(75 - age_now, 5)
        search_horizon_years = min(15, max_age_years)
    else:
        search_horizon_years = 15

    horizon_date = now + timedelta(days=search_horizon_years * 365.25)

    def _parse_date(date_str: str):
        """Parse DD/MM/YYYY date string to datetime."""
        try:
            return dt_module.strptime(date_str, "%d/%m/%Y")
        except (ValueError, TypeError):
            return None

    def _age_at_date(date_str: str) -> float:
        """Calculate native's age at a given date string."""
        if not birth_dt:
            return 999.0
        dt = _parse_date(date_str)
        if not dt:
            return 999.0
        return (dt - birth_dt).days / 365.25

    def _get_connection_types(planet_name: str, csl: str):
        """Return list of ways the CSL connects to this planet."""
        p = planets_data.get(planet_name, {})
        types = []
        if p.get("sign_lord") == csl:
            types.append("sign_lord")
        if p.get("star_lord") == csl:
            types.append("star_lord")
        if p.get("sub_lord") == csl:
            types.append("sub_lord")
        if p.get("sub_sub_lord") == csl:
            types.append("sub_sub_lord")
        return types

    # ═══════════════════════════════════════════════════════════
    # STEP A: Find connected planets
    # ═══════════════════════════════════════════════════════════
    connected_planets = set()
    connection_map = {}  # planet -> list of connection types

    if primary_csl:
        for p_name, p_data in planets_data.items():
            ctypes = _get_connection_types(p_name, primary_csl)
            if ctypes:
                connected_planets.add(p_name)
                connection_map[p_name] = ctypes

    # ═══════════════════════════════════════════════════════════
    # STEP B: Collect Pratyantar Dasha (PD) windows only
    # ═══════════════════════════════════════════════════════════
    # Rule: BOTH AD lord AND PD lord must be connected planets.
    # Only PD-level windows (no standalone Bhukti windows).
    # ALL windows from age 25 to future horizon (past + future).
    timing_windows = []
    seen_keys = set()

    for md in dasha["mahadashas"]:
        md_start_dt = _parse_date(md.get("start", ""))
        if md_start_dt and md_start_dt > horizon_date:
            continue

        for ad in md["bhuktis"]:
            ad_lord = ad["lord"]

            # AD lord must be a connected planet
            if ad_lord not in connected_planets:
                continue

            ad_start_dt = _parse_date(ad.get("start", ""))
            if ad_start_dt and ad_start_dt > horizon_date:
                continue

            for pd in ad.get("antaras", []):
                pd_lord = pd["lord"]

                # PD lord must ALSO be a connected planet
                if pd_lord not in connected_planets:
                    continue

                pd_start_dt = _parse_date(pd.get("start", ""))
                if pd_start_dt and pd_start_dt > horizon_date:
                    continue

                # ── Age ≥ 25 filter ──
                age_at_pd = _age_at_date(pd["start"])
                if age_at_pd < 25:
                    continue

                key = (md["lord"], ad["lord"], pd["lord"], pd["start"])
                if key not in seen_keys:
                    seen_keys.add(key)
                    timing_windows.append({
                        "md": md["lord"],
                        "ad": ad["lord"],
                        "pd": pd["lord"],
                        "start": pd["start"],
                        "end": pd["end"],
                        "level": "pratyantar",
                        "connected_planet": pd_lord,
                        "connected_as": connection_map.get(pd_lord, []),
                        "age_at_start": round(age_at_pd, 1),
                    })

    # ═══════════════════════════════════════════════════════════
    # STEP C: Sort by start date (nearest first) and return
    # ═══════════════════════════════════════════════════════════
    timing_windows.sort(key=lambda w: _parse_date(w["start"]) or dt_module(2100, 1, 1))

    return {
        "windows": timing_windows,
        "best_window": timing_windows[0] if timing_windows else None,
        "total_found": len(timing_windows),
        "connected_planets": sorted(connected_planets),
        "primary_csl": primary_csl,
    }


def predict_query(chart: Dict, query: str, lang: str = "en") -> Dict:
    """
    Full 6-step KP protocol prediction for any user query.

    Steps:
      1. INGESTION — Map query to event, extract CSL data
      2. PROMISE CHECK — Analyze CSL significations vs positive/negative houses
      3. SIGNIFICATORS — List all planets driving the event
      4. TIMING — Find Dasha/Bhukti/Antara windows
      5. TRANSIT — Verify with Sun/Moon transit (simplified)
      6. POST-EVENT — Analyze upcoming periods after the event

    Args:
        chart: Complete KP chart dict
        query: Free-text user query (e.g., "When will I get married?")
        lang: Language code

    Returns:
        Structured prediction dict with all 6 sections
    """
    t = I18N_TEMPLATES.get(lang, I18N_TEMPLATES["en"])

    # ── STEP 1: INGESTION ──
    event_key = _match_query_to_event(query)
    if not event_key:
        return {
            "error": True,
            "message": "Could not determine the event type from your query. Please be more specific.",
            "query": query,
        }

    rule = KP_RULES[event_key]
    cusp_num = rule["cusp"]
    sub_lord, signified_houses = _get_csl_signified_houses(chart, cusp_num)
    pos_houses, neg_houses, neu_houses = _classify_houses(
        signified_houses, rule["positive_houses"], rule["negative_houses"], rule["neutral_houses"]
    )

    # Secondary CSL
    sec_data = None
    if "secondary_cusp" in rule:
        sec_cusp = rule["secondary_cusp"]
        sec_sl, sec_sh = _get_csl_signified_houses(chart, sec_cusp)
        sec_pos, sec_neg, _ = _classify_houses(sec_sh, rule["positive_houses"], rule["negative_houses"], rule["neutral_houses"])
        sec_data = {"cusp": sec_cusp, "sub_lord": sec_sl, "signified_houses": sec_sh, "pos": sec_pos, "neg": sec_neg}

    # ── STEP 2: PROMISE CHECK ──
    verdict_info = _determine_verdict(pos_houses, neg_houses, sub_lord, rule["favorable_lords"], rule["unfavorable_lords"])
    if sec_data:
        if sec_data["pos"] and not sec_data["neg"]:
            verdict_info["score"] += 1
        if sec_data["neg"] and not sec_data["pos"]:
            verdict_info["score"] -= 1

    verdict = verdict_info["verdict"]
    event_label_local = t.get(f"event_{event_key}", rule["label_en"])
    cusp_label = f"{cusp_num}{'th' if lang == 'en' else 'ম' if lang in ('as','bn') else 'वाँ'}"

    pos_str = ", ".join(str(h) for h in sorted(pos_houses)) if pos_houses else "none"
    neg_str = ", ".join(str(h) for h in sorted(neg_houses)) if neg_houses else "none"

    # ── Extract CSL planet's nakshatra & sub-lord details ──
    csl_nakshatra = ""
    csl_nakshatra_lord = ""
    csl_nakshatra_lord_local = ""
    csl_sub_lord = ""
    csl_sub_lord_local = ""
    csl_rasi = ""
    csl_rasi_local = ""
    csl_nak_idx = -1

    if sub_lord and sub_lord in chart.get("planets", {}):
        csl_planet_data = chart["planets"][sub_lord]
        csl_nakshatra = csl_planet_data.get("nak_name", "")
        csl_nakshatra_lord = csl_planet_data.get("star_lord", "")
        csl_nakshatra_lord_local = csl_planet_data.get("star_lord_local", "")
        csl_sub_lord = csl_planet_data.get("sub_lord", "")
        csl_sub_lord_local = csl_planet_data.get("sub_lord_local", "")
        csl_rasi = csl_planet_data.get("rasi_name", "")
        csl_nak_idx = csl_planet_data.get("nak_idx", -1)

        # Localize rasi name if needed
        from kp_engine import RASI_NAMES_I18N
        rasi_names = RASI_NAMES_I18N.get(lang, RASI_NAMES_I18N["en"])
        csl_rasi_idx = csl_planet_data.get("rasi_idx", 0)
        csl_rasi_local = rasi_names[csl_rasi_idx] if csl_rasi_idx < len(rasi_names) else csl_rasi

    if verdict == "promised":
        promise_text = t["overall_positive"].format(event=event_label_local, cusp_label=cusp_label, sub_lord=sub_lord, pos_houses=pos_str)
    elif verdict == "denied":
        promise_text = t["overall_negative"].format(event=event_label_local, cusp_label=cusp_label, sub_lord=sub_lord, neg_houses=neg_str)
    elif verdict == "delayed":
        promise_text = t["overall_delayed"].format(event=event_label_local, cusp_label=cusp_label, sub_lord=sub_lord)
    else:
        promise_text = t["overall_mixed"].format(event=event_label_local, cusp_label=cusp_label, sub_lord=sub_lord)

    # ── STEP 3: SIGNIFICATORS ──
    sigs = _get_significators_for_event(chart, event_key)
    sig_list = []
    for planet, sdata in sigs.items():
        sig_list.append({
            "planet": planet,
            "houses": sdata["matched_houses"],
            "level1": sdata["level1"],
            "level2": sdata["level2"],
            "level3": sdata["level3"],
            "level4": sdata["level4"],
        })

    # ── STEP 4: TIMING ──
    timing = _get_dasha_timing(chart, event_key, lang, sub_lord)
    best_window = timing.get("best_window")

    # ── STEP 5: TRANSIT (simplified) ──
    transit_note = ""
    if best_window and verdict in ("promised", "likely", "delayed"):
        pd_part = f"{best_window['pd']} Antara" if best_window['pd'] != "—" else ""
        transit_note = (
            f"The event is most likely during {best_window['md']} Mahadasha, "
            f"{best_window['ad']} Bhukti"
            f"{', ' + pd_part if pd_part else ''} "
            f"({best_window['start']} → {best_window['end']}). "
            f"Transit of Sun through the star/sub of {best_window['ad']} will trigger the event."
        )

    # ── STEP 6: POST-EVENT TRAJECTORY ──
    post_event = ""
    if best_window and verdict in ("promised", "likely"):
        # Find the next 2 Bhuktis after the event window
        next_periods = []
        found = False
        for md in chart["dasha"]["mahadashas"]:
            for ad in md["bhuktis"]:
                if found and len(next_periods) < 2:
                    ad_supports, ad_obstructs = _planet_signifies_event(chart, event_key, ad["lord"])
                    next_periods.append({
                        "lord": ad["lord"],
                        "start": ad["start"],
                        "end": ad["end"],
                        "supports": ad_supports,
                        "obstructs": ad_obstructs,
                    })
                if ad["lord"] == best_window["ad"] and ad["start"] == best_window["start"]:
                    found = True
        if next_periods:
            supportive = [p for p in next_periods if p["supports"] and not p["obstructs"]]
            challenging = [p for p in next_periods if p["obstructs"]]
            if supportive:
                post_event = f"After the event, the upcoming periods of {', '.join(p['lord'] for p in supportive)} continue to support this domain, indicating stability and growth."
            elif challenging:
                post_event = f"After the event, the upcoming periods of {', '.join(p['lord'] for p in challenging)} may bring challenges. Caution is advised."
            else:
                post_event = "The post-event trajectory shows mixed indications. Some periods support while others challenge this domain."

    # ── Assemble final response ──
    return {
        "query": query,
        "event_key": event_key,
        "event_label": event_label_local,
        "event_label_en": rule["label_en"],
        "section_title": t.get(f"section_{event_key}", rule["label_en"]),
        "primary_cusp": cusp_num,
        "csl_planet": sub_lord,
        "csl_nakshatra": csl_nakshatra,
        "csl_nakshatra_lord": csl_nakshatra_lord,
        "csl_nakshatra_lord_local": csl_nakshatra_lord_local,
        "csl_sub_lord": csl_sub_lord,
        "csl_sub_lord_local": csl_sub_lord_local,
        "csl_rasi": csl_rasi,
        "csl_rasi_local": csl_rasi_local,
        "csl_nak_idx": csl_nak_idx,
        "signified_houses": signified_houses,
        "positive_houses": pos_houses,
        "negative_houses": neg_houses,
        "neutral_houses": neu_houses,
        "secondary_csl": sec_data,
        "verdict": t.get(f"verdict_{verdict}", verdict),
        "verdict_key": verdict,
        "confidence": t.get(f"confidence_{verdict_info['confidence']}", verdict_info["confidence"]),
        "confidence_key": verdict_info["confidence"],
        "score": verdict_info["score"],
        "promise_text": promise_text,
        "significators": sig_list,
        "timing": timing,
        "best_window": best_window,
        "transit_note": transit_note,
        "post_event_trajectory": post_event,
        "remedy_note": t["remedy_note"] if verdict in ("delayed", "denied", "mixed") else "",
        "description": rule.get("description_en", ""),
    }


# ═══════════════════════════════════════════════════════════════
# SELF-TEST / DEMO
# ═══════════════════════════════════════════════════════════════

if __name__ == "__main__":
    """
    Demo: Run the prediction engine on a sample KP chart.
    Tests all 8 life event predictions in all 4 languages.
    """
    import json
    from kp_engine import calculate_kp_chart

    print("=" * 70)
    print("KP PREDICTION ENGINE — SELF-TEST")
    print("=" * 70)

    # Sample birth data: May 15, 1990, 10:30 AM IST, Guwahati, Assam
    chart = calculate_kp_chart(
        year=1990, month=5, day=15, hour=10.5,
        lat=26.1445, lon=91.7362, tz_offset=5.5, lang="en"
    )

    # --- Run analysis in English ---
    print("\n" + "=" * 70)
    print("LANGUAGE: ENGLISH")
    print("=" * 70)
    analysis_en = analyze_chart(chart, "en")

    for ek, pred in analysis_en["predictions"].items():
        print(f"\n{'─' * 70}")
        print(f"  {pred['section_title']}")
        print(f"  Verdict: {pred['verdict']} (Confidence: {pred['confidence']})")
        print(f"  Primary CSL: {pred['csl_planet']} (Cusp {pred['primary_cusp']})")
        print(f"  Signified Houses: {pred['signified_houses']}")
        print(f"  Positive: {pred['positive_houses']} | Negative: {pred['negative_houses']}")
        print(f"\n  Factors:")
        for f in pred["factors"]:
            print(f"    {f['text']}")
        print(f"\n  SUMMARY: {pred['summary']}")
        if pred.get("timing_hint"):
            print(f"  TIMING: {pred['timing_hint']}")

    # --- Run analysis in Assamese ---
    print("\n\n" + "=" * 70)
    print("LANGUAGE: ASSAMESE (অসমীয়া)")
    print("=" * 70)
    analysis_as = analyze_chart(chart, "as")

    for ek in ["marriage", "career", "health", "childbirth"]:
        pred = analysis_as["predictions"][ek]
        print(f"\n{'─' * 70}")
        print(f"  {pred['section_title']}")
        print(f"  ৰায়: {pred['verdict']} (বিশ্বাস: {pred['confidence']})")
        print(f"  মুখ্য CSL: {pred['csl_planet']} (কাস্প {pred['primary_cusp']})")
        print(f"\n  সাৰাংশ: {pred['summary']}")

    # --- JSON output sample ---
    print("\n\n" + "=" * 70)
    print("JSON OUTPUT SAMPLE (marriage prediction, first 800 chars):")
    print("=" * 70)
    json_str = json.dumps(analysis_en["predictions"]["marriage"],
                          indent=2, ensure_ascii=False)
    print(json_str[:800] + "...")

    # --- Overall notes ---
    print("\n\n" + "=" * 70)
    print("OVERALL CHART SUMMARY:")
    print("=" * 70)
    for note in analysis_en["overall_notes"]:
        print(f"  {note}")

    print("\n" + "=" * 70)
    print("SELF-TEST COMPLETE")
    print("=" * 70)
