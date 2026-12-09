"""
KP Cuspal Interlinks Theory (CIL) Engine — কৃষ্ণমূৰ্তি পদ্ধতি CIL
==================================================================
Extends the KP engine with the 2241 Sub-Sub-Division lookup table
and 3-tier Cuspal Interlinks analysis (K. Bhaskaran / S.P. Khullar).

Core Concepts:
  Level 1 (Involvement):    Cusp Star Lord — shows which houses are involved
  Level 2 (Commitment):     Cusp Sub-Lord — shows whether the event will happen
  Level 3 (Confirmation):   Cusp Sub-Sub-Lord — final confirmation of the event

The 2241 Sub-Sub-Divisions:
  27 Nakshatras × 9 Sub-Lords × 9 Sub-Sub-Lords = 2187
  (Traditional count of 2241 includes junction/overlap entries;
   we use 2187 for mathematical precision, numbered 1-2187.)

Each entry maps to:
  - Sub-sub number (1-2187)
  - Degree range (start, end, midpoint)
  - Sign Lord, Star Lord, Sub Lord, Sub-Sub Lord
  - Nakshatra name and index

Author: Dhrubatara AI — KP Astrology Module
Version: 1.0.0
"""

from typing import Dict, List, Tuple, Optional
import json

# ═══════════════════════════════════════════════════════════════
# IMPORT KP ENGINE CONSTANTS
# ═══════════════════════════════════════════════════════════════

from kp_engine import (
    VIMSHOTTARI_ORDER, VIMSHOTTARI_YEARS, VIMSHOTTARI_TOTAL,
    SIGN_LORDS,
    NAKSHATRA_SPAN_DEG, NAKSHATRA_SPAN_ARC_MIN, NAKSHATRAS_27,
    RASI_NAMES_EN, RASI_NAMES_I18N,
    PLANET_NAMES_I18N, NAKSHATRA_NAMES_I18N, HOUSE_NAMES_I18N,
    get_nakshatra_info, get_sub_lord, get_sub_sub_lord,
    get_full_kp_lords,
)


# ═══════════════════════════════════════════════════════════════
# 2241 (2187) KP SUB-SUB-DIVISION LOOKUP TABLE
# ═══════════════════════════════════════════════════════════════

def _build_2187_sub_sub_division_table() -> List[Dict]:
    """
    Build the complete 2187 KP sub-sub-division lookup table.

    Algorithm:
      For each of the 27 nakshatras:
        For each of the 9 sub-divisions within the nakshatra:
          For each of the 9 sub-sub-divisions within the sub:
            - Calculate span proportional to Vimshottari years
            - Record sign lord, star lord, sub lord, sub-sub lord
            - Record degree range and midpoint

    Returns:
        List of 2187 dicts, sorted by starting degree (0° to 360°)
    """
    table = []
    ss_num = 1

    for nak_idx in range(27):
        # --- Star Lord ---
        star_lord_idx = nak_idx % 9
        star_lord = VIMSHOTTARI_ORDER[star_lord_idx]
        nak_start_deg = nak_idx * NAKSHATRA_SPAN_DEG

        # --- Build 9 sub-divisions ---
        sub_cumulative_arcmin = 0.0

        for sub_offset in range(9):
            sub_lord_idx = (star_lord_idx + sub_offset) % 9
            sub_lord = VIMSHOTTARI_ORDER[sub_lord_idx]
            sub_lord_years = VIMSHOTTARI_YEARS[sub_lord]

            # Sub-span in arc-minutes
            sub_span_arcmin = (sub_lord_years / VIMSHOTTARI_TOTAL) * NAKSHATRA_SPAN_ARC_MIN
            sub_start_deg = nak_start_deg + (sub_cumulative_arcmin / 60.0)

            # --- Build 9 sub-sub-divisions within this sub ---
            ss_cumulative_arcmin = 0.0

            for ss_offset in range(9):
                ss_lord_idx = (sub_lord_idx + ss_offset) % 9
                ss_lord = VIMSHOTTARI_ORDER[ss_lord_idx]
                ss_lord_years = VIMSHOTTARI_YEARS[ss_lord]

                # Sub-sub-span = (years / 120) × sub_span
                ss_span_arcmin = (ss_lord_years / VIMSHOTTARI_TOTAL) * sub_span_arcmin
                ss_span_deg = ss_span_arcmin / 60.0

                ss_start_deg = sub_start_deg + (ss_cumulative_arcmin / 60.0)
                ss_end_deg = ss_start_deg + ss_span_deg
                ss_mid_deg = (ss_start_deg + ss_end_deg) / 2.0

                # --- Determine sign from midpoint ---
                rasi_idx = int(ss_mid_deg / 30.0) % 12
                sign_lord = SIGN_LORDS[rasi_idx]

                table.append({
                    "num": ss_num,
                    "start_deg": round(ss_start_deg, 8),
                    "end_deg": round(ss_end_deg, 8),
                    "mid_deg": round(ss_mid_deg, 8),
                    "rasi_idx": rasi_idx,
                    "sign_lord": sign_lord,
                    "nak_idx": nak_idx,
                    "nak_name": NAKSHATRAS_27[nak_idx],
                    "star_lord": star_lord,
                    "sub_lord": sub_lord,
                    "sub_sub_lord": ss_lord,
                    "ss_span_deg": round(ss_span_deg, 8),
                })

                ss_cumulative_arcmin += ss_span_arcmin
                ss_num += 1

            sub_cumulative_arcmin += sub_span_arcmin

    return table


# Build the table ONCE at module load time
KP_2187_TABLE = _build_2187_sub_sub_division_table()
KP_2187_TOTAL = len(KP_2187_TABLE)  # 2187


# ═══════════════════════════════════════════════════════════════
# SUB-SUB-DIVISION LOOKUP FUNCTIONS
# ═══════════════════════════════════════════════════════════════

def get_sub_sub_division_by_number(number: int) -> Optional[Dict]:
    """
    Look up a KP sub-sub-division by its number (1-2187).

    Args:
        number: Sub-sub-division number (1 to 2187)

    Returns:
        Dict with full sub-sub-division data, or None if invalid.
    """
    if number < 1 or number > KP_2187_TOTAL:
        return None
    return KP_2187_TABLE[number - 1]


def get_sub_sub_division_by_degree(longitude: float) -> Dict:
    """
    Find which KP sub-sub-division a given sidereal longitude falls into.

    Args:
        longitude: Sidereal longitude in degrees (0-360)

    Returns:
        The sub-sub-division dict that contains this longitude.
    """
    lon = longitude % 360.0
    for ssd in KP_2187_TABLE:
        if ssd["start_deg"] <= lon < ssd["end_deg"]:
            return ssd
    return KP_2187_TABLE[-1]


# ═══════════════════════════════════════════════════════════════
# 3-TIER CUSPAL INTERLINKS (CIL) ANALYSIS
# ═══════════════════════════════════════════════════════════════

def analyze_cuspal_interlinks(chart: Dict) -> Dict:
    """
    Perform 3-tier Cuspal Interlinks Theory (CIL) analysis.

    For each of the 12 house cusps, evaluates:
      Level 1 (Involvement):    Which planets share the cusp's STAR LORD
      Level 2 (Commitment):     Which planets share the cusp's SUB LORD
      Level 3 (Confirmation):   Which planets share the cusp's SUB-SUB LORD

    A planet that appears at ALL 3 levels for a house cusp is a
    STRONG CONFIRMED significator for that house's matters.

    Additionally, checks cross-cusp interlinks:
      - Cusp A's star lord = Cusp B's sub lord → houses A and B are linked
      - Cusp A's sub lord = Cusp B's sub-sub lord → deeper linkage

    Args:
        chart: Complete KP chart dict from kp_engine.calculate_kp_chart()

    Returns:
        Dict with:
            - by_cusp: For each house cusp, planets at each level
            - by_planet: For each planet, which cusps it links to at each level
            - cross_links: Inter-cusp linkages
            - summary: Strongest significators per house
    """
    planets = chart["planets"]
    cusps = chart["cusps"]
    planet_names = list(planets.keys())

    # ═══════════════════════════════════════════════════════════
    # Initialize result structures
    # ═══════════════════════════════════════════════════════════
    by_cusp = {}
    for i in range(12):
        by_cusp[i + 1] = {
            "level1_star_lord": [],   # Planets whose star lord = cusp star lord
            "level2_sub_lord": [],    # Planets whose sub lord = cusp sub lord
            "level3_sub_sub_lord": [],# Planets whose sub-sub lord = cusp sub-sub lord
            "all_levels": [],         # Planets appearing at ALL 3 levels
        }

    by_planet = {}
    for p_name in planet_names:
        by_planet[p_name] = {
            "level1_cusps": [],
            "level2_cusps": [],
            "level3_cusps": [],
            "all_level_cusps": [],
        }

    # ═══════════════════════════════════════════════════════════
    # Build the 3-tier linkage table
    # ═══════════════════════════════════════════════════════════
    for cusp in cusps:
        h_num = cusp["house_num"]
        cusp_star = cusp["star_lord"]
        cusp_sub = cusp["sub_lord"]
        cusp_ss = cusp["sub_sub_lord"]

        for p_name, p_data in planets.items():
            p_star = p_data["star_lord"]
            p_sub = p_data["sub_lord"]
            p_ss = p_data["sub_sub_lord"]

            # Level 1: Planet's star lord matches cusp's star lord
            if p_star == cusp_star:
                by_cusp[h_num]["level1_star_lord"].append(p_name)
                by_planet[p_name]["level1_cusps"].append(h_num)

            # Level 2: Planet's sub lord matches cusp's sub lord
            if p_sub == cusp_sub:
                by_cusp[h_num]["level2_sub_lord"].append(p_name)
                by_planet[p_name]["level2_cusps"].append(h_num)

            # Level 3: Planet's sub-sub lord matches cusp's sub-sub lord
            if p_ss == cusp_ss:
                by_cusp[h_num]["level3_sub_sub_lord"].append(p_name)
                by_planet[p_name]["level3_cusps"].append(h_num)

    # ═══════════════════════════════════════════════════════════
    # Find planets at ALL 3 levels (strongest significators)
    # ═══════════════════════════════════════════════════════════
    for h_num in range(1, 13):
        l1 = set(by_cusp[h_num]["level1_star_lord"])
        l2 = set(by_cusp[h_num]["level2_sub_lord"])
        l3 = set(by_cusp[h_num]["level3_sub_sub_lord"])
        by_cusp[h_num]["all_levels"] = sorted(list(l1 & l2 & l3))

    for p_name in planet_names:
        l1c = set(by_planet[p_name]["level1_cusps"])
        l2c = set(by_planet[p_name]["level2_cusps"])
        l3c = set(by_planet[p_name]["level3_cusps"])
        by_planet[p_name]["all_level_cusps"] = sorted(list(l1c & l2c & l3c))

    # ═══════════════════════════════════════════════════════════
    # Cross-cusp interlinks
    # ═══════════════════════════════════════════════════════════
    cross_links = []
    for i in range(12):
        for j in range(i + 1, 12):
            ci = cusps[i]
            cj = cusps[j]
            links = []

            # Cusp i's star lord = Cusp j's sub lord
            if ci["star_lord"] == cj["sub_lord"]:
                links.append(f"Cusp{i+1} Star Lord = Cusp{j+1} Sub Lord ({ci['star_lord']})")
            # Cusp j's star lord = Cusp i's sub lord
            if cj["star_lord"] == ci["sub_lord"]:
                links.append(f"Cusp{j+1} Star Lord = Cusp{i+1} Sub Lord ({cj['star_lord']})")
            # Cusp i's sub lord = Cusp j's sub-sub lord
            if ci["sub_lord"] == cj["sub_sub_lord"]:
                links.append(f"Cusp{i+1} Sub Lord = Cusp{j+1} Sub-Sub Lord ({ci['sub_lord']})")
            # Cusp j's sub lord = Cusp i's sub-sub lord
            if cj["sub_lord"] == ci["sub_sub_lord"]:
                links.append(f"Cusp{j+1} Sub Lord = Cusp{i+1} Sub-Sub Lord ({cj['sub_lord']})")
            # Same star lord
            if ci["star_lord"] == cj["star_lord"]:
                links.append(f"Same Star Lord: {ci['star_lord']}")
            # Same sub lord
            if ci["sub_lord"] == cj["sub_lord"]:
                links.append(f"Same Sub Lord: {ci['sub_lord']}")

            if links:
                cross_links.append({
                    "cusp_a": i + 1,
                    "cusp_b": j + 1,
                    "links": links,
                })

    # ═══════════════════════════════════════════════════════════
    # Summary: strongest significators per house
    # ═══════════════════════════════════════════════════════════
    summary = {}
    for h_num in range(1, 13):
        all3 = by_cusp[h_num]["all_levels"]
        l1l2 = sorted(list(
            set(by_cusp[h_num]["level1_star_lord"]) &
            set(by_cusp[h_num]["level2_sub_lord"])
        ))
        summary[h_num] = {
            "confirmed_significators": all3,
            "strong_significators": l1l2,
            "level1_only": sorted(list(
                set(by_cusp[h_num]["level1_star_lord"]) -
                set(by_cusp[h_num]["level2_sub_lord"]) -
                set(by_cusp[h_num]["level3_sub_sub_lord"])
            )),
            "level2_only": sorted(list(
                set(by_cusp[h_num]["level2_sub_lord"]) -
                set(by_cusp[h_num]["level1_star_lord"]) -
                set(by_cusp[h_num]["level3_sub_sub_lord"])
            )),
        }

    return {
        "by_cusp": by_cusp,
        "by_planet": by_planet,
        "cross_links": cross_links,
        "summary": summary,
    }


# ═══════════════════════════════════════════════════════════════
# CIL DATA GRID FORMATTER (for UI tables and PDF)
# ═══════════════════════════════════════════════════════════════

def format_cil_data_grid(chart: Dict, lang: str = "en") -> List[Dict]:
    """
    Format a clean data grid array for CIL rendering.

    Each row represents one house cusp with ALL its lords:
      Cusp | Longitude | Sign Lord | Star Lord | Sub Lord | Sub-Sub Lord

    This is designed for direct consumption by UI tables and PDF layouts.
    All names are localized to the requested language.

    Args:
        chart: Complete KP chart dict from kp_engine.calculate_kp_chart()
        lang: Language code ("en", "as", "bn", "hi")

    Returns:
        List of 12 dicts, each with:
            house_num, house_name, cusp_longitude, degree_in_rasi,
            rasi_name, sign_lord, sign_lord_local,
            star_lord, star_lord_local,
            sub_lord, sub_lord_local,
            sub_sub_lord, sub_sub_lord_local,
            nak_name, pada
    """
    planet_names = PLANET_NAMES_I18N.get(lang, PLANET_NAMES_I18N["en"])
    rasi_names = RASI_NAMES_I18N.get(lang, RASI_NAMES_I18N["en"])
    house_names = HOUSE_NAMES_I18N.get(lang, HOUSE_NAMES_I18N["en"])
    nak_names = NAKSHATRA_NAMES_I18N.get(lang, NAKSHATRA_NAMES_I18N["en"])

    cusps = chart["cusps"]
    grid = []

    for c in cusps:
        h_num = c["house_num"]
        rasi_idx = c["rasi_idx"]
        sign_lord_en = SIGN_LORDS[rasi_idx]

        grid.append({
            "house_num": h_num,
            "house_name": house_names[h_num - 1],
            "cusp_longitude": c["cusp_longitude"],
            "degree_in_rasi": c["degree_in_rasi"],
            "rasi_idx": rasi_idx,
            "rasi_name": rasi_names[rasi_idx],
            "sign_lord": sign_lord_en,
            "sign_lord_local": planet_names.get(sign_lord_en, sign_lord_en),
            "star_lord": c["star_lord"],
            "star_lord_local": c["star_lord_local"],
            "sub_lord": c["sub_lord"],
            "sub_lord_local": c["sub_lord_local"],
            "sub_sub_lord": c["sub_sub_lord"],
            "sub_sub_lord_local": c["sub_sub_lord_local"],
            "nak_name": c.get("nak_name", nak_names[c.get("nak_idx", 0)]),
            "pada": c.get("pada", 1),
        })

    return grid


def format_cil_analysis_grid(cil_result: Dict, lang: str = "en") -> List[Dict]:
    """
    Format the CIL 3-tier analysis into a data grid for rendering.

    Each row represents one house cusp with its linked planets at each level.

    Args:
        cil_result: Dict from analyze_cuspal_interlinks()
        lang: Language code

    Returns:
        List of 12 dicts with CIL linkage data
    """
    house_names = HOUSE_NAMES_I18N.get(lang, HOUSE_NAMES_I18N["en"])
    planet_names = PLANET_NAMES_I18N.get(lang, PLANET_NAMES_I18N["en"])

    by_cusp = cil_result["by_cusp"]
    summary = cil_result["summary"]
    grid = []

    for h_num in range(1, 13):
        bc = by_cusp[h_num]
        sm = summary[h_num]

        # Localize planet names
        l1_local = [planet_names.get(p, p) for p in bc["level1_star_lord"]]
        l2_local = [planet_names.get(p, p) for p in bc["level2_sub_lord"]]
        l3_local = [planet_names.get(p, p) for p in bc["level3_sub_sub_lord"]]
        confirmed_local = [planet_names.get(p, p) for p in sm["confirmed_significators"]]

        grid.append({
            "house_num": h_num,
            "house_name": house_names[h_num - 1],
            "level1_planets": bc["level1_star_lord"],
            "level1_planets_local": l1_local,
            "level2_planets": bc["level2_sub_lord"],
            "level2_planets_local": l2_local,
            "level3_planets": bc["level3_sub_sub_lord"],
            "level3_planets_local": l3_local,
            "confirmed_planets": sm["confirmed_significators"],
            "confirmed_planets_local": confirmed_local,
            "strong_planets": sm["strong_significators"],
            "strong_planets_local": [planet_names.get(p, p) for p in sm["strong_significators"]],
        })

    return grid


# ═══════════════════════════════════════════════════════════════
# I18N LABELS
# ═══════════════════════════════════════════════════════════════

CIL_I18N = {
    "en": {
        "title": "Cuspal Interlinks Theory (CIL) — 3-Tier Analysis",
        "subtitle": "Star Lord → Sub Lord → Sub-Sub Lord Linkage",
        "col_cusp": "Cusp",
        "col_longitude": "Longitude",
        "col_sign_lord": "Sign Lord",
        "col_star_lord": "Star Lord",
        "col_sub_lord": "Sub Lord",
        "col_sub_sub_lord": "Sub-Sub Lord",
        "col_nak": "Nakshatra",
        "level1_label": "L1: Involvement (Star Lord)",
        "level2_label": "L2: Commitment (Sub Lord)",
        "level3_label": "L3: Confirmation (Sub-Sub Lord)",
        "confirmed_label": "✓ Confirmed (All 3 Levels)",
        "cross_links_title": "Cross-Cusp Interlinks",
        "no_cross_links": "No cross-cusp interlinks found.",
        "ss_table_title": "2241 Sub-Sub-Division Table",
        "ss_table_info": "27 Nakshatras × 9 Sub-Lords × 9 Sub-Sub-Lords = 2187 entries",
    },
    "as": {
        "title": "কাস্পাল ইণ্টাৰলিংক থিয়'ৰী (CIL) — ৩-স্তৰীয় বিশ্লেষণ",
        "subtitle": "নক্ষত্ৰপতি → উপ-অধিপতি → উপ-উপ-অধিপতি সংযোগ",
        "col_cusp": "কাস্প",
        "col_longitude": "দ্ৰাঘিমাংশ",
        "col_sign_lord": "ৰাশিপতি",
        "col_star_lord": "নক্ষত্ৰপতি",
        "col_sub_lord": "উপ-অধিপতি",
        "col_sub_sub_lord": "উপ-উপ-অধিপতি",
        "col_nak": "নক্ষত্ৰ",
        "level1_label": "স্তৰ ১: জড়িততা (নক্ষত্ৰপতি)",
        "level2_label": "স্তৰ ২: প্ৰতিশ্ৰুতি (উপ-অধিপতি)",
        "level3_label": "স্তৰ ৩: নিশ্চিতকৰণ (উপ-উপ-অধিপতি)",
        "confirmed_label": "✓ নিশ্চিত (৩য়ো স্তৰ)",
        "cross_links_title": "আন্তঃ-কাস্প সংযোগ",
        "no_cross_links": "কোনো আন্তঃ-কাস্প সংযোগ পোৱা নগ'ল।",
        "ss_table_title": "২২৪১ উপ-উপ-বিভাজন তালিকা",
        "ss_table_info": "২৭ নক্ষত্ৰ × ৯ উপ-অধিপতি × ৯ উপ-উপ-অধিপতি = ২১৮৭ ভুক্তি",
    },
    "bn": {
        "title": "কাস্পাল ইন্টারলিংক থিওরি (CIL) — ৩-স্তরীয় বিশ্লেষণ",
        "subtitle": "নক্ষত্রপতি → উপ-অধিপতি → উপ-উপ-অধিপতি সংযোগ",
        "col_cusp": "কাস্প",
        "col_longitude": "দ্রাঘিমাংশ",
        "col_sign_lord": "রাশিপতি",
        "col_star_lord": "নক্ষত্রপতি",
        "col_sub_lord": "উপ-অধিপতি",
        "col_sub_sub_lord": "উপ-উপ-অধিপতি",
        "col_nak": "নক্ষত্র",
        "level1_label": "স্তর ১: জড়িততা (নক্ষত্রপতি)",
        "level2_label": "স্তর ২: প্রতিশ্রুতি (উপ-অধিপতি)",
        "level3_label": "স্তর ৩: নিশ্চিতকরণ (উপ-উপ-অধিপতি)",
        "confirmed_label": "✓ নিশ্চিত (৩টি স্তর)",
        "cross_links_title": "আন্তঃ-কাস্প সংযোগ",
        "no_cross_links": "কোনো আন্তঃ-কাস্প সংযোগ পাওয়া যায়নি।",
        "ss_table_title": "২২৪১ উপ-উপ-বিভাজন তালিকা",
        "ss_table_info": "২৭ নক্ষত্র × ৯ উপ-অধিপতি × ৯ উপ-উপ-অধিপতি = ২১৮৭ ভুক্তি",
    },
    "hi": {
        "title": "कस्पल इंटरलिंक थ्योरी (CIL) — ३-स्तरीय विश्लेषण",
        "subtitle": "नक्षत्र स्वामी → उप-स्वामी → प्रति-उप-स्वामी संयोजन",
        "col_cusp": "कस्प",
        "col_longitude": "देशांतर",
        "col_sign_lord": "राशि स्वामी",
        "col_star_lord": "नक्षत्र स्वामी",
        "col_sub_lord": "उप-स्वामी",
        "col_sub_sub_lord": "प्रति-उप-स्वामी",
        "col_nak": "नक्षत्र",
        "level1_label": "स्तर १: संलग्नता (नक्षत्र स्वामी)",
        "level2_label": "स्तर २: प्रतिबद्धता (उप-स्वामी)",
        "level3_label": "स्तर ३: पुष्टि (प्रति-उप-स्वामी)",
        "confirmed_label": "✓ पुष्ट (सभी ३ स्तर)",
        "cross_links_title": "अंतः-कस्प संयोजन",
        "no_cross_links": "कोई अंतः-कस्प संयोजन नहीं मिला।",
        "ss_table_title": "२२४१ प्रति-उप-विभाजन तालिका",
        "ss_table_info": "२७ नक्षत्र × ९ उप-स्वामी × ९ प्रति-उप-स्वामी = २१८७ प्रविष्टियाँ",
    }
}


def get_cil_label(key: str, lang: str = "en") -> str:
    """Get a localized CIL label."""
    labels = CIL_I18N.get(lang, CIL_I18N["en"])
    return labels.get(key, key)


# ═══════════════════════════════════════════════════════════════
# SELF-TEST / DEMO
# ═══════════════════════════════════════════════════════════════

if __name__ == "__main__":
    from kp_engine import calculate_kp_chart

    print("=" * 70)
    print("KP CUSPAL INTERLINKS THEORY (CIL) ENGINE — SELF-TEST")
    print("=" * 70)

    # --- Test 1: Sub-sub-division table ---
    print(f"\nSub-Sub-Division table built: {KP_2187_TOTAL} entries")
    print(f"  Entry 1: Nak={KP_2187_TABLE[0]['nak_name']} | "
          f"Star={KP_2187_TABLE[0]['star_lord']} | "
          f"Sub={KP_2187_TABLE[0]['sub_lord']} | "
          f"SSL={KP_2187_TABLE[0]['sub_sub_lord']} | "
          f"Sign={KP_2187_TABLE[0]['sign_lord']} | "
          f"Range: {KP_2187_TABLE[0]['start_deg']:.6f}° → {KP_2187_TABLE[0]['end_deg']:.6f}°")
    print(f"  Entry 1093: Nak={KP_2187_TABLE[1092]['nak_name']} | "
          f"Star={KP_2187_TABLE[1092]['star_lord']} | "
          f"Sub={KP_2187_TABLE[1092]['sub_lord']} | "
          f"SSL={KP_2187_TABLE[1092]['sub_sub_lord']} | "
          f"Range: {KP_2187_TABLE[1092]['start_deg']:.6f}° → {KP_2187_TABLE[1092]['end_deg']:.6f}°")
    print(f"  Entry 2187: Nak={KP_2187_TABLE[2186]['nak_name']} | "
          f"Star={KP_2187_TABLE[2186]['star_lord']} | "
          f"Sub={KP_2187_TABLE[2186]['sub_lord']} | "
          f"SSL={KP_2187_TABLE[2186]['sub_sub_lord']} | "
          f"Range: {KP_2187_TABLE[2186]['start_deg']:.6f}° → {KP_2187_TABLE[2186]['end_deg']:.6f}°")

    # --- Test 2: Lookup by number ---
    ssd = get_sub_sub_division_by_number(500)
    print(f"\nLookup #500: Nak={ssd['nak_name']}, Star={ssd['star_lord']}, "
          f"Sub={ssd['sub_lord']}, SSL={ssd['sub_sub_lord']}, "
          f"Sign={ssd['sign_lord']}, Mid={ssd['mid_deg']:.6f}°")

    # --- Test 3: Lookup by degree ---
    ssd2 = get_sub_sub_division_by_degree(45.0)
    print(f"Lookup 45.0°: Nak={ssd2['nak_name']}, Sub={ssd2['sub_lord']}, "
          f"SSL={ssd2['sub_sub_lord']}, Num={ssd2['num']}")

    # --- Test 4: CIL Analysis ---
    print("\n" + "-" * 70)
    print("CIL 3-TIER ANALYSIS (Sample chart: May 15, 1990, 10:30 AM, Guwahati)")
    print("-" * 70)

    chart = calculate_kp_chart(
        year=1990, month=5, day=15, hour=10.5,
        lat=26.1445, lon=91.7362, tz_offset=5.5, lang="en"
    )

    cil = analyze_cuspal_interlinks(chart)

    # --- Print CIL by cusp ---
    print(f"\n  CIL by Cusp (first 4 houses):")
    for h_num in range(1, 5):
        bc = cil["by_cusp"][h_num]
        sm = cil["summary"][h_num]
        print(f"    House {h_num}:")
        print(f"      L1 (Star Lord): {bc['level1_star_lord']}")
        print(f"      L2 (Sub Lord):  {bc['level2_sub_lord']}")
        print(f"      L3 (SSL):       {bc['level3_sub_sub_lord']}")
        print(f"      ALL 3 LEVELS:   {bc['all_levels']}")
        print(f"      Confirmed:      {sm['confirmed_significators']}")

    # --- Print cross links ---
    print(f"\n  Cross-Cusp Interlinks ({len(cil['cross_links'])} found):")
    for cl in cil["cross_links"][:5]:
        print(f"    Cusp {cl['cusp_a']} ↔ Cusp {cl['cusp_b']}:")
        for link in cl["links"]:
            print(f"      • {link}")

    # --- Test 5: Data Grid Formatter ---
    print("\n" + "-" * 70)
    print("CIL DATA GRID (first 4 cusps, Assamese):")
    print("-" * 70)
    grid = format_cil_data_grid(chart, "as")
    print(f"  {'Cusp':<12} {'Deg':>7} {'Sign Lord':<12} {'Star Lord':<12} {'Sub Lord':<12} {'SSL':<12}")
    print(f"  {'─'*12} {'─'*7} {'─'*12} {'─'*12} {'─'*12} {'─'*12}")
    for row in grid[:4]:
        print(f"  {row['house_name']:<12} {row['degree_in_rasi']:>6.2f}° "
              f"{row['sign_lord_local']:<12} {row['star_lord_local']:<12} "
              f"{row['sub_lord_local']:<12} {row['sub_sub_lord_local']:<12}")

    # --- Test 6: CIL Analysis Grid ---
    print("\n" + "-" * 70)
    print("CIL ANALYSIS GRID (first 4 houses):")
    print("-" * 70)
    agrid = format_cil_analysis_grid(cil, "en")
    for row in agrid[:4]:
        print(f"  House {row['house_num']}:")
        print(f"    L1: {row['level1_planets']}")
        print(f"    L2: {row['level2_planets']}")
        print(f"    L3: {row['level3_planets']}")
        print(f"    Confirmed: {row['confirmed_planets']}")

    # --- Test 7: JSON serialization ---
    print(f"\n  JSON serialization: ", end="")
    json_str = json.dumps(cil, ensure_ascii=False, default=str)
    print(f"OK ({len(json_str)} chars)")

    # --- Test 8: I18n ---
    print(f"\n  I18n Labels:")
    for l in ["en", "as", "bn", "hi"]:
        print(f"    {l}: {get_cil_label('title', l)}")

    print("\n" + "=" * 70)
    print("SELF-TEST COMPLETE")
    print("=" * 70)
