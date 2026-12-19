"""Ingredient Origin & Supply-Chain Transparency Module."""
from __future__ import annotations

from typing import Any, Dict, List

from app.models.schemas import ParsedIngredient, ProductRecord

INGREDIENT_ORIGIN_MAP: Dict[str, Dict[str, str]] = {
    "ing_whole_oats": {"source_type": "plant_whole_grain", "typical_origins": "India / Australia / Canada", "traceability": "high"},
    "ing_peanuts": {"source_type": "plant_legume", "typical_origins": "Gujarat / Andhra Pradesh, India", "traceability": "high"},
    "ing_cocoa_solids": {"source_type": "plant_seed", "typical_origins": "West Africa / South India (Kerala/Karnataka)", "traceability": "moderate"},
    "ing_palm_oil": {"source_type": "plant_refined_oil", "typical_origins": "Indonesia / Malaysia (check RSPO certification)", "traceability": "low_unless_rspo"},
    "ing_milk_solids": {"source_type": "animal_dairy", "typical_origins": "Regional dairy cooperatives", "traceability": "moderate"},
    "ing_gelatin": {"source_type": "animal_collagen", "typical_origins": "Bovine/porcine/fish processing — source often undisclosed", "traceability": "low"},
    "ing_zinc_oxide": {"source_type": "mineral_inorganic", "typical_origins": "Purified zinc mineral processing", "traceability": "high"},
    "ing_coco_glucoside": {"source_type": "plant_derived_surfactant", "typical_origins": "Coconut fatty alcohols + corn/fruit glucose", "traceability": "high"},
    "ing_retinol": {"source_type": "synthetic_vitamin_derivative", "typical_origins": "Pharmaceutical-grade chemical synthesis", "traceability": "high"},
    "ing_tartrazine": {"source_type": "petrochemical_synthetic_dye", "typical_origins": "Coal-tar / petroleum aromatic synthesis", "traceability": "moderate"},
    "ing_sodium_hypochlorite": {"source_type": "industrial_inorganic_chemical", "typical_origins": "Chlor-alkali industrial manufacturing", "traceability": "high"},
}


def analyze_supply_chain(
    product: ProductRecord,
    parsed_ingredients: List[ParsedIngredient],
) -> Dict[str, Any]:
    """Provide raw material source breakdown, country of origin, certifications, and traceability score."""
    origin_rows: List[Dict[str, Any]] = []
    source_counts: Dict[str, int] = {}

    for p in parsed_ingredients:
        if not p.entry:
            continue
        meta = INGREDIENT_ORIGIN_MAP.get(
            p.entry.canonical_id,
            {
                "source_type": "synthetic_or_processed" if p.entry.nova_marker == 4 else "agricultural_or_mineral",
                "typical_origins": "Not explicitly disclosed on label",
                "traceability": "unknown",
            },
        )
        source_counts[meta["source_type"]] = source_counts.get(meta["source_type"], 0) + 1
        origin_rows.append({
            "ingredient": p.entry.canonical_name,
            "source_type": meta["source_type"],
            "typical_origins": meta["typical_origins"],
            "traceability": meta["traceability"],
        })

    sust = product.sustainability or {}
    certifications: List[str] = []
    if sust.get("rspo_certified"):
        certifications.append("RSPO / Palm-Oil-Free Verified")
    if sust.get("cruelty_free"):
        certifications.append("Cruelty-Free Declared")
    if sust.get("biodegradable"):
        certifications.append("Readily Biodegradable Formula")
    if sust.get("packaging_recyclable"):
        certifications.append("Recyclable Packaging Marked")

    known_count = sum(1 for r in origin_rows if r["traceability"] in ("high", "moderate"))
    trace_score = int(round((known_count / max(1, len(origin_rows))) * 70 + min(30, len(certifications) * 10)))

    return {
        "country_of_sale": product.country_of_sale,
        "availability_regions": product.availability_regions,
        "traceability_score": min(100, trace_score),
        "certifications_verified": certifications,
        "source_type_summary": source_counts,
        "ingredient_origins": origin_rows,
        "uncertainty_note": "Exact farm/factory batch origin is reported only where verified on-pack or via public supply-chain disclosures.",
    }
