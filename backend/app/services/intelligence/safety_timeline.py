"""Product & Ingredient Safety Timeline."""
from __future__ import annotations

from typing import Any, Dict, List

from app.data.recalls_feed import RECALLS_AND_SAFETY_FEED
from app.models.schemas import ParsedIngredient, ProductRecord

HISTORICAL_REGULATORY_EVENTS: List[Dict[str, Any]] = [
    {"date": "2015-05-01", "ingredient_id": "ing_caffeine", "agency": "EFSA", "event": "Established adult safe limit (400mg/day) and pregnancy limit (200mg/day)."},
    {"date": "2016-03-15", "ingredient_id": "ing_sodium_benzoate", "agency": "EFSA", "event": "Re-evaluated benzoic acid & benzoates; reaffirmed group ADI at 5 mg/kg bw/day."},
    {"date": "2017-02-12", "ingredient_id": "ing_methylisothiazolinone", "agency": "European Commission", "event": "Banned Methylisothiazolinone in all leave-on cosmetics due to contact allergy epidemic."},
    {"date": "2018-06-18", "ingredient_id": "ing_partially_hydrogenated_oil", "agency": "US FDA", "event": "Revoked GRAS status for Partially Hydrogenated Oils (industrial trans fats)."},
    {"date": "2020-01-01", "ingredient_id": "ing_polyethylene_microbeads", "agency": "BIS (India)", "event": "Prohibited synthetic microbeads in rinse-off cosmetics & personal care items."},
    {"date": "2021-05-06", "ingredient_id": "ing_titanium_dioxide", "agency": "EFSA", "event": "Concluded E171 can no longer be considered safe as a food additive (genotoxicity not ruled out)."},
    {"date": "2022-01-01", "ingredient_id": "ing_partially_hydrogenated_oil", "agency": "FSSAI (India)", "event": "Enforced <=2% industrial trans-fat cap across oils and packaged foods in India."},
    {"date": "2022-08-07", "ingredient_id": "ing_titanium_dioxide", "agency": "European Commission", "event": "Full EU ban on Titanium Dioxide (E171) in foods took effect."},
    {"date": "2023-07-14", "ingredient_id": "ing_aspartame", "agency": "WHO / IARC / JECFA", "event": "IARC classified Aspartame as Group 2B hazard (limited evidence); JECFA reaffirmed ADI at 40 mg/kg bw/day."},
    {"date": "2024-04-03", "ingredient_id": "ing_retinol", "agency": "European Commission", "event": "Regulation (EU) 2024/996 capped Retinol at 0.3% (face) and 0.05% (body) with Vitamin A advisory."},
]


def build_product_safety_timeline(
    product: ProductRecord,
    parsed_ingredients: List[ParsedIngredient],
) -> Dict[str, Any]:
    """Return chronological regulatory, safety assessment, and recall events affecting a product."""
    cids = {p.canonical_id for p in parsed_ingredients if p.canonical_id}
    events: List[Dict[str, Any]] = []

    for ev in HISTORICAL_REGULATORY_EVENTS:
        if ev["ingredient_id"] in cids:
            events.append({**ev, "event_type": "regulatory_milestone"})

    for rec in RECALLS_AND_SAFETY_FEED:
        aff_ings = set(rec.get("affected_ingredients") or [])
        aff_cats = set(rec.get("affected_categories") or [])
        if (aff_ings & cids) or (not aff_ings and product.category in aff_cats):
            events.append({
                "date": rec["date"],
                "agency": rec["agency"],
                "event": f"[{rec['type'].upper()}] {rec['title']} — {rec['summary']}",
                "event_type": rec["type"],
                "severity": rec["severity"],
                "source_url": rec["source_url"],
            })

    events.sort(key=lambda e: e["date"], reverse=True)
    return {
        "product_name": product.name,
        "event_count": len(events),
        "timeline": events,
    }
