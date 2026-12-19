"""Barcode-Free Visual Product Search System.

Identifies packaged products using packaging OCR text, detected brand/logo
tokens, dominant visual color palette tags, and category hints when barcodes
are missing, obscured, or damaged.
"""
from __future__ import annotations

import difflib
import re
from typing import Any, Dict, List, Optional

from app.data.products_catalog import list_all_products

PRODUCT_VISUAL_SIGNATURES: Dict[str, Dict[str, Any]] = {
    "prod_choco_cereal_01": {"colors": ["brown", "yellow", "red"], "logo_tokens": ["snackwave", "crunchburst", "choco"]},
    "prod_oat_cereal_02": {"colors": ["beige", "green", "brown"], "logo_tokens": ["pureharvest", "oats", "cacao", "muesli"]},
    "prod_oat_plain_03": {"colors": ["white", "green", "beige"], "logo_tokens": ["pureharvest", "nutrisimple", "rolled", "oats"]},
    "prod_diet_soda_04": {"colors": ["silver", "lime", "black"], "logo_tokens": ["voltbev", "fizzzero", "energy", "citrus"]},
    "prod_sparkling_lime_05": {"colors": ["green", "white", "clear"], "logo_tokens": ["botanica", "sparkling", "lime", "mint"]},
    "prod_biscuit_transfat_06": {"colors": ["gold", "yellow", "red"], "logo_tokens": ["classiccrunch", "goldenbake", "butter", "biscuits"]},
    "prod_serum_retinol_07": {"colors": ["amber", "black", "gold"], "logo_tokens": ["luxederm", "glowmax", "retinol", "aha"]},
    "prod_serum_barrier_08": {"colors": ["white", "blue", "teal"], "logo_tokens": ["barescience", "dermacalm", "niacinamide", "ceramide"]},
    "prod_sunscreen_mineral_09": {"colors": ["yellow", "white", "orange"], "logo_tokens": ["barescience", "solshield", "spf", "mineral"]},
    "prod_scrub_microbead_10": {"colors": ["blue", "white"], "logo_tokens": ["freshspark", "deeppore", "face", "wash"]},
    "prod_cleanser_gentle_11": {"colors": ["white", "teal"], "logo_tokens": ["barescience", "cloudsoft", "cleanser"]},
    "prod_cleaner_bleach_12": {"colors": ["blue", "yellow", "red"], "logo_tokens": ["powerspark", "ultrashine", "bathroom", "bleach"]},
    "prod_cleaner_plant_13": {"colors": ["green", "white"], "logo_tokens": ["greenhome", "ecopure", "plant", "spray"]},
}


def visual_search_product(
    packaging_text: str = "",
    detected_logos: Optional[List[str]] = None,
    dominant_colors: Optional[List[str]] = None,
    category_hint: Optional[str] = None,
    top_k: int = 3,
) -> Dict[str, Any]:
    """Rank candidate catalog products from barcode-free visual packaging signals."""
    tokens = set(re.findall(r"[a-z0-9]{3,}", packaging_text.lower()))
    logos = {l.lower().strip() for l in (detected_logos or [])}
    colors = {c.lower().strip() for c in (dominant_colors or [])}

    scored: List[Dict[str, Any]] = []
    for prod in list_all_products():
        if category_hint and category_hint != "all" and prod.category != category_hint:
            continue

        sig = PRODUCT_VISUAL_SIGNATURES.get(prod.product_id, {"colors": [], "logo_tokens": []})
        prod_tokens = set(re.findall(r"[a-z0-9]{3,}", f"{prod.name} {prod.brand} {prod.sub_category}".lower()))
        sig_logos = set(sig["logo_tokens"])
        sig_colors = set(sig["colors"])

        text_overlap = len(tokens & (prod_tokens | sig_logos))
        logo_overlap = len(logos & (prod_tokens | sig_logos))
        color_overlap = len(colors & sig_colors)
        fuzzy_ratio = difflib.SequenceMatcher(None, packaging_text.lower()[:80], f"{prod.brand} {prod.name}".lower()).ratio() if packaging_text else 0.0

        confidence = min(0.99, round(text_overlap * 0.22 + logo_overlap * 0.30 + color_overlap * 0.08 + fuzzy_ratio * 0.35, 3))
        if confidence >= 0.18:
            scored.append({
                "product_id": prod.product_id,
                "barcode": prod.barcode,
                "name": prod.name,
                "brand": prod.brand,
                "category": prod.category,
                "match_confidence": confidence,
                "signals_matched": {
                    "text_tokens": text_overlap,
                    "logo_hits": logo_overlap,
                    "color_hits": color_overlap,
                },
            })

    scored.sort(key=lambda x: x["match_confidence"], reverse=True)
    return {
        "query_summary": {
            "packaging_text": packaging_text,
            "detected_logos": list(logos),
            "dominant_colors": list(colors),
        },
        "matches_found": len(scored[:top_k]),
        "candidates": scored[:top_k],
    }
