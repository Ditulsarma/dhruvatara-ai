"""
KP 4-Step Theory Engine — কৃষ্ণমূৰ্তি পদ্ধতি ৪-স্তৰ সিদ্ধান্ত
===============================================================
Independent evaluation module implementing the 4-Step Theory for
planetary strength and significations in KP Astrology.

Core Principle (per K. Bhaskaran / S.P. Khullar):
  Step 1: The Planet itself    → Houses it OWNS and OCCUPIES
  Step 2: The Planet's Star Lord → Houses the Star Lord OWNS and OCCUPIES
  Step 3: The Planet's Sub-Lord  → Houses the Sub-Lord OWNS and OCCUPIES
  Step 4: Star Lord of Sub-Lord  → Houses THAT Star Lord OWNS and OCCUPIES

  FINAL VERDICT: Step 4 CONFIRMS what Step 1 & 2 promise,
  mediated by Step 3. If Step 4's houses overlap with Step 1+2,
  the planet is a STRONG significator. If Step 4 contradicts,
  the planet's promise is WEAK or NEGATED.

Output:
  A scannable dictionary block per planet with:
    - 4-step hierarchy matrix (houses owned + occupied at each step)
    - Evaluation flags (strong/weak/negated)
    - Event-wise signification strength (marriage, career, health, etc.)

Author: Dhrubatara AI — KP Astrology Module
Version: 1.0.0
"""

from typing import Dict, List, Tuple, Optional, Set

# ═══════════════════════════════════════════════════════════════
# IMPORT KP ENGINE CONSTANTS
# ═══════════════════════════════════════════════════════════════

from kp_engine import (
    SIGN_LORDS, VIMSHOTTARI_ORDER,
    PLANET_NAMES_I18N, RASI_NAMES_I18N, HOUSE_NAMES_I18N,
    get_nakshatra_info,
)

# ═══════════════════════════════════════════════════════════════
# SIGN → HOUSE MAPPING (which rasis each planet owns)
# ═══════════════════════════════════════════════════════════════

# Build a reverse map: planet → list of rasi indices it owns
PLANET_OWNED_RASIS: Dict[str, List[int]] = {}
for rasi_idx, lord in enumerate(SIGN_LORDS):
    if lord not in PLANET_OWNED_RASIS:
        PLANET_OWNED_RASIS[lord] = []
    PLANET_OWNED_RASIS[lord].append(rasi_idx)

# Rahu and Ketu do not own any signs in Vedic astrology
# (Some KP practitioners assign Aquarius to Rahu and Scorpio to Ketu;
#  we follow the standard Vedic sign lordship here.)

# ═══════════════════════════════════════════════════════════════
# EVENT HOUSE GROUPS (for signification strength evaluation)
# ═══════════════════════════════════════════════════════════════

EVENT_HOUSES = {
    "marriage": {
        "positive": [2, 7, 11],
        "negative": [1, 6, 10, 12],
        "label_en": "Marriage",
    },
    "career": {
        "positive": [2, 6, 10, 11],
        "negative": [5, 8, 12],
        "label_en": "Career & Profession",
    },
    "health": {
        "positive": [1, 5, 9],
        "negative": [6, 8, 12],
        "label_en": "Health & Vitality",
    },
    "childbirth": {
        "positive": [2, 5, 11],
        "negative": [1, 6, 8, 12],
        "label_en": "Childbirth & Progeny",
    },
    "finance": {
        "positive": [2, 5, 9, 11],
        "negative": [6, 8, 12],
        "label_en": "Finance & Wealth",
    },
    "education": {
        "positive": [4, 5, 9, 11],
        "negative": [6, 8, 12],
        "label_en": "Education & Learning",
    },
    "property": {
        "positive": [2, 4, 11],
        "negative": [6, 8, 12],
        "label_en": "Property & Vehicle",
    },
    "foreign_travel": {
        "positive": [3, 9, 12],
        "negative": [1, 2, 4, 10],
        "label_en": "Foreign Travel & Settlement",
    },
}


# ═══════════════════════════════════════════════════════════════
# CORE: 4-STEP MATRIX BUILDER
# ═══════════════════════════════════════════════════════════════

def _get_planet_owned_houses(planet_name: str,
                              cusps_kp: List[Dict]) -> List[int]:
    """
    Find which houses a planet OWNS (via sign lordship of cusps).

    A planet owns a house if the house cusp falls in a rasi
    whose lord is that planet.

    Args:
        planet_name: English planet name
        cusps_kp: Cusp data list from calculate_cuspal_lords()

    Returns:
        List of house numbers (1-12) owned by this planet
    """
    owned_rasis = PLANET_OWNED_RASIS.get(planet_name, [])
    owned_houses = []
    for c in cusps_kp:
        if c["rasi_idx"] in owned_rasis:
            owned_houses.append(c["house_num"])
    return sorted(owned_houses)


def _get_planet_occupied_house(planet_name: str,
                                planets_kp: Dict) -> Optional[int]:
    """
    Find which house a planet OCCUPIES.

    Args:
        planet_name: English planet name
        planets_kp: Planet data dict from calculate_kp_chart()

    Returns:
        House number (1-12) or None if planet not in chart
    """
    p = planets_kp.get(planet_name)
    if p:
        return p["house_num"]
    return None


def _get_star_lord_of_planet(planet_name: str,
                              planets_kp: Dict,
                              lang: str = "en") -> Optional[str]:
    """
    Get the star lord (nakshatra lord) of a planet.

    For Rahu/Ketu, uses their longitude to compute nakshatra.
    For other planets, reads from the chart data.

    Args:
        planet_name: English planet name
        planets_kp: Planet data dict
        lang: Language code

    Returns:
        Star lord English name, or None
    """
    p = planets_kp.get(planet_name)
    if p and "star_lord" in p:
        return p["star_lord"]

    # Fallback: compute from longitude if available
    if p and "longitude" in p:
        nak_info = get_nakshatra_info(p["longitude"], lang)
        return nak_info["star_lord"]

    return None


def build_four_step_matrix(chart: Dict,
                           lang: str = "en") -> Dict:
    """
    Build the complete 4-Step Theory matrix for all 9 planets.

    For each planet, computes:
      Step 1: Planet itself → houses owned + occupied
      Step 2: Planet's Star Lord → houses owned + occupied
      Step 3: Planet's Sub-Lord → houses owned + occupied
      Step 4: Star Lord of Sub-Lord → houses owned + occupied

    Then evaluates:
      - Whether Step 4 CONFIRMS Step 1+2 (strong significator)
      - Whether Step 4 CONTRADICTS Step 1+2 (weak/negated)
      - Event-wise signification strength

    Args:
        chart: Complete KP chart dict from kp_engine.calculate_kp_chart()
        lang: Language code for localized names

    Returns:
        Dict with:
            - by_planet: 4-step matrix per planet
            - summary: Overall strongest/weakest planets
            - event_evaluation: Per-event planet rankings
    """
    planets_kp = chart["planets"]
    cusps_kp = chart["cusps"]
    planet_names = list(planets_kp.keys())
    planet_names_local = PLANET_NAMES_I18N.get(lang, PLANET_NAMES_I18N["en"])
    house_names = HOUSE_NAMES_I18N.get(lang, HOUSE_NAMES_I18N["en"])

    by_planet = {}

    for p_name in planet_names:
        p_data = planets_kp[p_name]

        # ═══════════════════════════════════════════════════════
        # STEP 1: The Planet Itself
        # ═══════════════════════════════════════════════════════
        step1_owned = _get_planet_owned_houses(p_name, cusps_kp)
        step1_occupied = _get_planet_occupied_house(p_name, planets_kp)
        step1_all = sorted(set(step1_owned + ([step1_occupied] if step1_occupied else [])))

        # ═══════════════════════════════════════════════════════
        # STEP 2: The Planet's Star Lord
        # ═══════════════════════════════════════════════════════
        star_lord = p_data.get("star_lord")
        step2_owned = _get_planet_owned_houses(star_lord, cusps_kp) if star_lord else []
        step2_occupied = _get_planet_occupied_house(star_lord, planets_kp) if star_lord else None
        step2_all = sorted(set(step2_owned + ([step2_occupied] if step2_occupied else [])))

        # ═══════════════════════════════════════════════════════
        # STEP 3: The Planet's Sub-Lord
        # ═══════════════════════════════════════════════════════
        sub_lord = p_data.get("sub_lord")
        step3_owned = _get_planet_owned_houses(sub_lord, cusps_kp) if sub_lord else []
        step3_occupied = _get_planet_occupied_house(sub_lord, planets_kp) if sub_lord else None
        step3_all = sorted(set(step3_owned + ([step3_occupied] if step3_occupied else [])))

        # ═══════════════════════════════════════════════════════
        # STEP 4: Star Lord of the Sub-Lord
        # ═══════════════════════════════════════════════════════
        ssl_star_lord = None
        if sub_lord and sub_lord in planets_kp:
            ssl_star_lord = planets_kp[sub_lord].get("star_lord")
        elif sub_lord:
            # Compute from sub-lord's longitude if available
            sl_data = planets_kp.get(sub_lord)
            if sl_data and "longitude" in sl_data:
                nak_info = get_nakshatra_info(sl_data["longitude"], lang)
                ssl_star_lord = nak_info["star_lord"]

        step4_owned = _get_planet_owned_houses(ssl_star_lord, cusps_kp) if ssl_star_lord else []
        step4_occupied = _get_planet_occupied_house(ssl_star_lord, planets_kp) if ssl_star_lord else None
        step4_all = sorted(set(step4_owned + ([step4_occupied] if step4_occupied else [])))

        # ═══════════════════════════════════════════════════════
        # EVALUATION: Step 4 confirms or contradicts Step 1+2?
        # ═══════════════════════════════════════════════════════
        step12_union = sorted(set(step1_all + step2_all))
        step4_overlap = sorted(set(step4_all) & set(step12_union))
        step4_contradiction = sorted(set(step4_all) - set(step12_union))

        # Strength assessment
        if len(step4_overlap) >= 2:
            strength = "strong"
            strength_label = "Strong Significator"
        elif len(step4_overlap) == 1:
            strength = "moderate"
            strength_label = "Moderate Significator"
        elif len(step4_overlap) == 0 and len(step4_all) > 0:
            strength = "weak"
            strength_label = "Weak / Contradicted"
        else:
            strength = "neutral"
            strength_label = "Neutral / No Clear Link"

        # ═══════════════════════════════════════════════════════
        # EVENT-WISE EVALUATION
        # ═══════════════════════════════════════════════════════
        event_eval = {}
        for ek, eh in EVENT_HOUSES.items():
            pos_houses = eh["positive"]
            neg_houses = eh["negative"]

            # Count how many positive/negative houses appear at each step
            s1_pos = len(set(step1_all) & set(pos_houses))
            s1_neg = len(set(step1_all) & set(neg_houses))
            s2_pos = len(set(step2_all) & set(pos_houses))
            s2_neg = len(set(step2_all) & set(neg_houses))
            s3_pos = len(set(step3_all) & set(pos_houses))
            s3_neg = len(set(step3_all) & set(neg_houses))
            s4_pos = len(set(step4_all) & set(pos_houses))
            s4_neg = len(set(step4_all) & set(neg_houses))

            total_pos = s1_pos + s2_pos + s3_pos + s4_pos
            total_neg = s1_neg + s2_neg + s3_neg + s4_neg

            # Step 4 confirmation check
            s4_confirms = len(set(step4_all) & set(pos_houses)) > 0
            s4_contradicts = len(set(step4_all) & set(neg_houses)) > 0

            if s4_confirms and not s4_contradicts and total_pos >= 2:
                verdict = "favorable"
            elif s4_contradicts and not s4_confirms:
                verdict = "unfavorable"
            elif s4_confirms and s4_contradicts:
                verdict = "mixed"
            elif total_pos > total_neg:
                verdict = "mildly_favorable"
            elif total_neg > total_pos:
                verdict = "mildly_unfavorable"
            else:
                verdict = "neutral"

            event_eval[ek] = {
                "event_label": eh["label_en"],
                "positive_houses_signified": sorted(set(step1_all + step2_all + step3_all + step4_all) & set(pos_houses)),
                "negative_houses_signified": sorted(set(step1_all + step2_all + step3_all + step4_all) & set(neg_houses)),
                "step4_confirms": s4_confirms,
                "step4_contradicts": s4_contradicts,
                "total_pos_score": total_pos,
                "total_neg_score": total_neg,
                "verdict": verdict,
            }

        # ═══════════════════════════════════════════════════════
        # ASSEMBLE PLANET ENTRY
        # ═══════════════════════════════════════════════════════
        by_planet[p_name] = {
            "planet_name": p_name,
            "planet_name_local": planet_names_local.get(p_name, p_name),
            "step1": {
                "level": "Planet Itself",
                "planet": p_name,
                "planet_local": planet_names_local.get(p_name, p_name),
                "houses_owned": step1_owned,
                "houses_occupied": [step1_occupied] if step1_occupied else [],
                "all_houses": step1_all,
            },
            "step2": {
                "level": "Star Lord of Planet",
                "planet": star_lord,
                "planet_local": planet_names_local.get(star_lord, star_lord) if star_lord else "—",
                "houses_owned": step2_owned,
                "houses_occupied": [step2_occupied] if step2_occupied else [],
                "all_houses": step2_all,
            },
            "step3": {
                "level": "Sub-Lord of Planet",
                "planet": sub_lord,
                "planet_local": planet_names_local.get(sub_lord, sub_lord) if sub_lord else "—",
                "houses_owned": step3_owned,
                "houses_occupied": [step3_occupied] if step3_occupied else [],
                "all_houses": step3_all,
            },
            "step4": {
                "level": "Star Lord of Sub-Lord",
                "planet": ssl_star_lord,
                "planet_local": planet_names_local.get(ssl_star_lord, ssl_star_lord) if ssl_star_lord else "—",
                "houses_owned": step4_owned,
                "houses_occupied": [step4_occupied] if step4_occupied else [],
                "all_houses": step4_all,
            },
            "evaluation": {
                "step12_union": step12_union,
                "step4_overlap": step4_overlap,
                "step4_contradiction": step4_contradiction,
                "strength": strength,
                "strength_label": strength_label,
            },
            "event_evaluation": event_eval,
        }

    # ═══════════════════════════════════════════════════════════
    # OVERALL SUMMARY
    # ═══════════════════════════════════════════════════════════
    strong_planets = [p for p, d in by_planet.items()
                      if d["evaluation"]["strength"] == "strong"]
    weak_planets = [p for p, d in by_planet.items()
                    if d["evaluation"]["strength"] == "weak"]
    moderate_planets = [p for p, d in by_planet.items()
                        if d["evaluation"]["strength"] == "moderate"]

    # Per-event best/worst planets
    event_rankings = {}
    for ek in EVENT_HOUSES:
        ranked = []
        for p_name, d in by_planet.items():
            ev = d["event_evaluation"][ek]
            score = ev["total_pos_score"] - ev["total_neg_score"]
            if ev["step4_confirms"]:
                score += 2
            if ev["step4_contradicts"]:
                score -= 2
            ranked.append((p_name, score, ev["verdict"]))
        ranked.sort(key=lambda x: -x[1])
        event_rankings[ek] = {
            "best": ranked[0] if ranked else None,
            "worst": ranked[-1] if ranked else None,
            "all_ranked": [{"planet": p, "score": s, "verdict": v}
                           for p, s, v in ranked],
        }

    return {
        "by_planet": by_planet,
        "summary": {
            "strong_planets": strong_planets,
            "moderate_planets": moderate_planets,
            "weak_planets": weak_planets,
        },
        "event_rankings": event_rankings,
        "language": lang,
    }


# ═══════════════════════════════════════════════════════════════
# FORMATTER: 4-STEP DATA GRID (for UI tables)
# ═══════════════════════════════════════════════════════════════

def format_four_step_grid(four_step_result: Dict,
                          lang: str = "en") -> List[Dict]:
    """
    Format the 4-Step Theory result into a flat data grid for
    frontend table rendering.

    Each row = one planet, columns = Step 1-4 houses + evaluation.

    Args:
        four_step_result: Dict from build_four_step_matrix()
        lang: Language code

    Returns:
        List of 9 dicts (one per planet) with flat columns
    """
    planet_names = PLANET_NAMES_I18N.get(lang, PLANET_NAMES_I18N["en"])
    house_names = HOUSE_NAMES_I18N.get(lang, HOUSE_NAMES_I18N["en"])
    by_planet = four_step_result["by_planet"]

    grid = []
    for p_name, d in by_planet.items():
        ev = d["evaluation"]
        grid.append({
            "planet": p_name,
            "planet_local": d["planet_name_local"],
            "step1_planet": d["step1"]["planet_local"],
            "step1_houses": d["step1"]["all_houses"],
            "step2_planet": d["step2"]["planet_local"],
            "step2_houses": d["step2"]["all_houses"],
            "step3_planet": d["step3"]["planet_local"],
            "step3_houses": d["step3"]["all_houses"],
            "step4_planet": d["step4"]["planet_local"],
            "step4_houses": d["step4"]["all_houses"],
            "step12_union": ev["step12_union"],
            "step4_overlap": ev["step4_overlap"],
            "step4_contradiction": ev["step4_contradiction"],
            "strength": ev["strength"],
            "strength_label": ev["strength_label"],
        })

    return grid


# ═══════════════════════════════════════════════════════════════
# I18N LABELS
# ═══════════════════════════════════════════════════════════════

FOUR_STEP_I18N = {
    "en": {
        "title": "4-Step Theory — Planetary Strength Evaluation",
        "subtitle": "Step 1 (Planet) → Step 2 (Star Lord) → Step 3 (Sub-Lord) → Step 4 (Star Lord of Sub-Lord)",
        "col_planet": "Planet",
        "col_step1": "Step 1: Planet",
        "col_step2": "Step 2: Star Lord",
        "col_step3": "Step 3: Sub-Lord",
        "col_step4": "Step 4: SL of Sub-Lord",
        "col_houses": "Houses",
        "col_strength": "Strength",
        "strong": "STRONG",
        "moderate": "MODERATE",
        "weak": "WEAK",
        "neutral": "NEUTRAL",
        "step4_confirms": "✓ Step 4 confirms Step 1+2",
        "step4_contradicts": "✗ Step 4 contradicts Step 1+2",
        "event_best": "Best planet for {event}",
        "event_worst": "Worst planet for {event}",
    },
    "as": {
        "title": "৪-স্তৰ সিদ্ধান্ত — গ্ৰহ শক্তি মূল্যায়ন",
        "subtitle": "স্তৰ ১ (গ্ৰহ) → স্তৰ ২ (নক্ষত্ৰপতি) → স্তৰ ৩ (উপ-অধিপতি) → স্তৰ ৪ (উপ-অধিপতিৰ নক্ষত্ৰপতি)",
        "col_planet": "গ্ৰহ",
        "col_step1": "স্তৰ ১: গ্ৰহ",
        "col_step2": "স্তৰ ২: নক্ষত্ৰপতি",
        "col_step3": "স্তৰ ৩: উপ-অধিপতি",
        "col_step4": "স্তৰ ৪: উপ-অধিপতিৰ নক্ষত্ৰপতি",
        "col_houses": "ঘৰসমূহ",
        "col_strength": "শক্তি",
        "strong": "প্ৰবল",
        "moderate": "মধ্যম",
        "weak": "দুৰ্বল",
        "neutral": "নিৰপেক্ষ",
        "step4_confirms": "✓ স্তৰ ৪-এ স্তৰ ১+২ নিশ্চিত কৰে",
        "step4_contradicts": "✗ স্তৰ ৪-এ স্তৰ ১+২ বিৰোধ কৰে",
        "event_best": "{event}-ৰ বাবে শ্ৰেষ্ঠ গ্ৰহ",
        "event_worst": "{event}-ৰ বাবে নিকৃষ্ট গ্ৰহ",
    },
    "bn": {
        "title": "৪-স্তর সিদ্ধান্ত — গ্রহ শক্তি মূল্যায়ন",
        "subtitle": "স্তর ১ (গ্রহ) → স্তর ২ (নক্ষত্রপতি) → স্তর ৩ (উপ-অধিপতি) → স্তর ৪ (উপ-অধিপতির নক্ষত্রপতি)",
        "col_planet": "গ্রহ",
        "col_step1": "স্তর ১: গ্রহ",
        "col_step2": "স্তর ২: নক্ষত্রপতি",
        "col_step3": "স্তর ৩: উপ-অধিপতি",
        "col_step4": "স্তর ৪: উপ-অধিপতির নক্ষত্রপতি",
        "col_houses": "ঘরসমূহ",
        "col_strength": "শক্তি",
        "strong": "প্রবল",
        "moderate": "মধ্যম",
        "weak": "দুর্বল",
        "neutral": "নিরপেক্ষ",
        "step4_confirms": "✓ স্তর ৪ স্তর ১+২ নিশ্চিত করে",
        "step4_contradicts": "✗ স্তর ৪ স্তর ১+২ বিরোধ করে",
        "event_best": "{event}-এর জন্য শ্রেষ্ঠ গ্রহ",
        "event_worst": "{event}-এর জন্য নিকৃষ্ট গ্রহ",
    },
    "hi": {
        "title": "४-स्तर सिद्धांत — ग्रह शक्ति मूल्यांकन",
        "subtitle": "स्तर १ (ग्रह) → स्तर २ (नक्षत्र स्वामी) → स्तर ३ (उप-स्वामी) → स्तर ४ (उप-स्वामी का नक्षत्र स्वामी)",
        "col_planet": "ग्रह",
        "col_step1": "स्तर १: ग्रह",
        "col_step2": "स्तर २: नक्षत्र स्वामी",
        "col_step3": "स्तर ३: उप-स्वामी",
        "col_step4": "स्तर ४: उप-स्वामी का नक्षत्र स्वामी",
        "col_houses": "भाव",
        "col_strength": "शक्ति",
        "strong": "प्रबल",
        "moderate": "मध्यम",
        "weak": "दुर्बल",
        "neutral": "तटस्थ",
        "step4_confirms": "✓ स्तर ४ स्तर १+२ की पुष्टि करता है",
        "step4_contradicts": "✗ स्तर ४ स्तर १+२ का विरोध करता है",
        "event_best": "{event} के लिए सर्वोत्तम ग्रह",
        "event_worst": "{event} के लिए निकृष्ट ग्रह",
    }
}


def get_four_step_label(key: str, lang: str = "en") -> str:
    """Get a localized 4-Step Theory label."""
    labels = FOUR_STEP_I18N.get(lang, FOUR_STEP_I18N["en"])
    return labels.get(key, key)


# ═══════════════════════════════════════════════════════════════
# SELF-TEST / DEMO
# ═══════════════════════════════════════════════════════════════

if __name__ == "__main__":
    import json
    from kp_engine import calculate_kp_chart

    print("=" * 70)
    print("KP 4-STEP THEORY ENGINE — SELF-TEST")
    print("=" * 70)

    # Sample chart
    chart = calculate_kp_chart(
        year=1990, month=5, day=15, hour=10.5,
        lat=26.1445, lon=91.7362, tz_offset=5.5, lang="en"
    )

    # Build 4-step matrix
    result = build_four_step_matrix(chart, "en")

    # --- Print per-planet 4-step matrix ---
    print("\n4-STEP MATRIX (first 4 planets):")
    for p_name in ["Sun", "Moon", "Mars", "Mercury"]:
        d = result["by_planet"][p_name]
        ev = d["evaluation"]
        print(f"\n  {p_name} ({d['planet_name_local']}):")
        print(f"    Step 1 (Planet):        Owns {d['step1']['houses_owned']}, "
              f"Occupies {d['step1']['houses_occupied']} → {d['step1']['all_houses']}")
        print(f"    Step 2 (Star Lord):     {d['step2']['planet']} — "
              f"Owns {d['step2']['houses_owned']}, "
              f"Occupies {d['step2']['houses_occupied']} → {d['step2']['all_houses']}")
        print(f"    Step 3 (Sub-Lord):      {d['step3']['planet']} — "
              f"Owns {d['step3']['houses_owned']}, "
              f"Occupies {d['step3']['houses_occupied']} → {d['step3']['all_houses']}")
        print(f"    Step 4 (SL of Sub):     {d['step4']['planet']} — "
              f"Owns {d['step4']['houses_owned']}, "
              f"Occupies {d['step4']['houses_occupied']} → {d['step4']['all_houses']}")
        print(f"    Step 1+2 Union:         {ev['step12_union']}")
        print(f"    Step 4 Overlap:         {ev['step4_overlap']}")
        print(f"    Step 4 Contradiction:   {ev['step4_contradiction']}")
        print(f"    STRENGTH: {ev['strength_label']} ({ev['strength']})")

    # --- Print event evaluation for Sun ---
    print(f"\n  EVENT EVALUATION for Sun:")
    for ek, ev in result["by_planet"]["Sun"]["event_evaluation"].items():
        print(f"    {ev['event_label']}: {ev['verdict']} "
              f"(+{ev['total_pos_score']}/-{ev['total_neg_score']}, "
              f"S4 confirms={ev['step4_confirms']}, contradicts={ev['step4_contradicts']})")

    # --- Print summary ---
    s = result["summary"]
    print(f"\n  OVERALL SUMMARY:")
    print(f"    Strong:   {s['strong_planets']}")
    print(f"    Moderate: {s['moderate_planets']}")
    print(f"    Weak:     {s['weak_planets']}")

    # --- Print event rankings ---
    print(f"\n  EVENT RANKINGS:")
    for ek, er in result["event_rankings"].items():
        best = er["best"]
        worst = er["worst"]
        print(f"    {EVENT_HOUSES[ek]['label_en']}: "
              f"Best={best[0]}({best[1]}) Worst={worst[0]}({worst[1]})")

    # --- Test data grid formatter ---
    print(f"\n  DATA GRID (first 3 planets):")
    grid = format_four_step_grid(result, "en")
    for row in grid[:3]:
        print(f"    {row['planet']}: S1={row['step1_houses']} | "
              f"S2={row['step2_houses']} | S3={row['step3_houses']} | "
              f"S4={row['step4_houses']} | {row['strength_label']}")

    # --- JSON serialization ---
    print(f"\n  JSON serialization: ", end="")
    json_str = json.dumps(result, ensure_ascii=False, default=str)
    print(f"OK ({len(json_str)} chars)")

    # --- I18n ---
    print(f"\n  I18n Labels:")
    for l in ["en", "as", "bn", "hi"]:
        print(f"    {l}: {get_four_step_label('title', l)}")

    print("\n" + "=" * 70)
    print("SELF-TEST COMPLETE")
    print("=" * 70)
