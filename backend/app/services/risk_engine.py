"""Risk, Regulatory Flagging, and Ingredient Interaction Analysis Engine.

Explicitly distinguishes Hazard vs. Risk at Typical Exposure to stay trustworthy
and non-alarmist, while surfacing allergens, banned/restricted substances by
jurisdiction, nutrition concerns, and dangerous ingredient combinations.
"""
from __future__ import annotations

from typing import Dict, List, Set, Tuple

from app.models.schemas import ParsedIngredient, ProductRecord, RiskFlag
import re

MULTILINGUAL_ALLERGEN_PATTERNS = {
    "wheat": r"\b(?:wheat|bl[eé]|farine\s+de\s+bl[eé]|gluten|barley|orge|rye|seigle|weizen|trigo|spelt|semolina|maida)\b",
    "milk": r"\b(?:milk|lait|cream|cr[eèé]me|butter|beurre|whey|lactos[eé]rum|lactose|casein|cheese|fromage|yogurt|yaourt|milch|leche|skimmed\s+milk|حليب|زبدة)\b",
    "soy": r"\b(?:soy|soya|soja|soybean|l[eé]cithine\s+de\s+soja)\b",
    "peanut": r"\b(?:peanut|peanuts|groundnut|arachide|arachides|cacahu[eè]te|erdnuss)\b",
    "tree_nut": r"\b(?:hazelnut|noisette|almond|amande|walnut|noix|cashew|pistachio|pecan|macadamia|tree\s+nut|fruits\s+[àa]\s+coque)\b",
    "egg": r"\b(?:egg|eggs|oeuf|oeufs|[œo]euf|albumen|eier|huevo)\b",
    "sesame": r"\b(?:sesame|s[eé]same|tahini)\b",
    "mustard": r"\b(?:mustard|moutarde|senf|mostaza)\b",
    "fish": r"\b(?:fish|poisson|tuna|salmon|anchov|cod|fisch|pescado)\b",
    "shellfish": r"\b(?:shrimp|prawn|crab|lobster|crustacean|crustac[eé]|shellfish|crevette)\b",
    "sulfites": r"\b(?:sulfite|sulphite|sulphur\s+dioxide|sulfur\s+dioxide|metabisulfite|metabisulphite|e22[0-8])\b",
}

# Known cross-ingredient interactions (within a product or across a user's shelf/routine)
INGREDIENT_INTERACTIONS: List[Dict[str, str]] = [
    {
        "id": "int_retinol_aha",
        "ing_a": "ing_retinol",
        "ing_b": "ing_glycolic_acid",
        "domain": "cosmetics",
        "severity": "moderate",
        "title": "Skincare Interaction: Retinol + Glycolic Acid (AHA)",
        "hazard": "Layering or combining Retinol with strong Alpha-Hydroxy Acids increases transepidermal water loss, stinging, peeling, and barrier disruption.",
        "guidance": "Alternate nights (e.g., AHA one evening, Retinol another) and apply broad-spectrum SPF 30+ daily.",
        "evidence_level": "strong",
        "source": "American Academy of Dermatology / Clinical Dermatology Consensus",
    },
    {
        "id": "int_retinol_bha",
        "ing_a": "ing_retinol",
        "ing_b": "ing_salicylic_acid",
        "domain": "cosmetics",
        "severity": "moderate",
        "title": "Skincare Interaction: Retinol + Salicylic Acid (BHA)",
        "hazard": "Simultaneous use of Retinol and Salicylic Acid frequently causes over-exfoliation, redness, and compromised barrier function.",
        "guidance": "Separate usage (e.g., BHA in AM cleanser, Retinol in PM) or alternate days.",
        "evidence_level": "strong",
        "source": "Clinical Dermatology Guidance",
    },
    {
        "id": "int_benzoate_vitc",
        "ing_a": "ing_sodium_benzoate",
        "ing_b": "ing_ascorbic_acid",
        "domain": "food",
        "severity": "moderate",
        "title": "Additive Interaction: Sodium Benzoate (E211) + Ascorbic Acid (Vitamin C)",
        "hazard": "In acidic beverages exposed to heat or UV light, benzoate salts can react with ascorbic acid to form trace levels of benzene.",
        "guidance": "Store beverages cool and away from direct sunlight; manufacturers reformulate or chelate to stay below WHO drinking-water limits (<10 ppb).",
        "evidence_level": "strong",
        "source": "FDA / EFSA Benzene in Beverages Assessment",
    },
    {
        "id": "int_bleach_ammonia",
        "ing_a": "ing_sodium_hypochlorite",
        "ing_b": "ing_ammonia",
        "domain": "household",
        "severity": "critical",
        "title": "CRITICAL HOUSEHOLD HAZARD: Chlorine Bleach + Ammonia",
        "hazard": "Mixing Sodium Hypochlorite with Ammonia produces toxic chloramine gas capable of causing severe acute lung injury.",
        "guidance": "NEVER mix or apply sequentially on the same surface without thoroughly rinsing with plain water and ventilating.",
        "evidence_level": "strong",
        "source": "CDC / CPSC / EPA Household Chemical Safety",
    },
    {
        "id": "int_bleach_acid",
        "ing_a": "ing_sodium_hypochlorite",
        "ing_b": "ing_citric_acid",
        "domain": "household",
        "severity": "critical",
        "title": "CRITICAL HOUSEHOLD HAZARD: Chlorine Bleach + Acidic Cleaner",
        "hazard": "Mixing Sodium Hypochlorite with acids (citric acid, vinegar, hydrochloric descalers) rapidly releases hazardous chlorine gas.",
        "guidance": "Never mix bleach cleaners with acidic descalers or vinegar sprays.",
        "evidence_level": "strong",
        "source": "CDC / EPA Household Chemical Safety",
    },
]


def detect_interactions(canonical_ids: Set[str], domain: str | None = None) -> List[RiskFlag]:
    """Detect known hazardous or irritating ingredient combinations."""
    flags: List[RiskFlag] = []
    for rule in INGREDIENT_INTERACTIONS:
        if domain and rule["domain"] != domain:
            continue
        if rule["ing_a"] in canonical_ids and rule["ing_b"] in canonical_ids:
            flags.append(
                RiskFlag(
                    flag_id=rule["id"],
                    title=rule["title"],
                    flag_type="interaction",
                    severity=rule["severity"],
                    ingredient_name=f"{rule['ing_a']} + {rule['ing_b']}",
                    hazard_summary=rule["hazard"],
                    exposure_risk_context=rule["guidance"],
                    evidence_level=rule["evidence_level"],
                    regulatory_source=rule["source"],
                    citations=[],
                )
            )
    return flags


def analyze_product_risks(
    product: ProductRecord,
    parsed_ingredients: List[ParsedIngredient],
    jurisdiction: str = "IN",
) -> Tuple[List[RiskFlag], List[str]]:
    """Run evidence-graded allergen, additive, regulatory, nutrition, and interaction checks."""
    flags: List[RiskFlag] = []
    allergens_found: Set[str] = set()
    canonical_ids: Set[str] = set()
    seen_flag_ids: Set[str] = set()
    jur = jurisdiction.upper()

    for item in parsed_ingredients:
        entry = item.entry
        if not entry:
            continue
        canonical_ids.add(entry.canonical_id)

        # 1. Allergens
        for allergen in entry.allergen_groups:
            allergens_found.add(allergen)
            fid = f"allergen_{allergen}_{entry.canonical_id}"
            if fid not in seen_flag_ids:
                seen_flag_ids.add(fid)
                flags.append(
                    RiskFlag(
                        flag_id=fid,
                        title=f"Allergen Present: {allergen.replace('_', ' ').title()}",
                        flag_type="allergen",
                        severity="high" if allergen in {"peanut", "tree_nut", "milk", "egg", "wheat", "soy", "fish", "shellfish", "sesame"} else "moderate",
                        ingredient_name=entry.canonical_name,
                        hazard_summary=f"Contains {allergen.replace('_', ' ')} (source: {entry.canonical_name}).",
                        exposure_risk_context=entry.hazard_vs_exposure_note,
                        evidence_level=entry.evidence_level,
                        regulatory_source="FDA / EU / FSSAI Major Allergen Framework",
                        citations=[c.to_dict() for c in entry.citations],
                    )
                )

        # 2. Regulatory Bans & Restrictions (Jurisdiction-aware + cross-jurisdiction alerts)
        for reg in entry.regulatory_statuses:
            if reg.status in ("banned", "restricted", "warning_required"):
                # Avoid false-positive food-ban flag when Titanium Dioxide is used in topical sunscreen
                if entry.canonical_id == "ing_titanium_dioxide" and product.category == "cosmetics":
                    continue
                is_local = reg.jurisdiction in (jur, "GLOBAL")
                if reg.status == "banned" or is_local:
                    fid = f"reg_{entry.canonical_id}_{reg.jurisdiction}_{reg.status}"
                    if fid not in seen_flag_ids:
                        seen_flag_ids.add(fid)
                        sev = "critical" if reg.status == "banned" else ("moderate" if reg.status == "restricted" else "low")
                        flags.append(
                            RiskFlag(
                                flag_id=fid,
                                title=f"Regulatory {reg.status.replace('_', ' ').title()} ({reg.jurisdiction}): {entry.canonical_name}",
                                flag_type="regulatory",
                                severity=sev,
                                ingredient_name=entry.canonical_name,
                                hazard_summary=reg.notes or entry.why_it_matters,
                                exposure_risk_context=entry.hazard_vs_exposure_note,
                                evidence_level=entry.evidence_level,
                                regulatory_source=f"{reg.jurisdiction} Regulatory Database",
                                citations=[c.to_dict() for c in entry.citations],
                            )
                        )

        # 3. Special toxicological tags (Endocrine disruptors, IARC 2B, Trans Fat, Microplastics)
        tag_map = {
            "endocrine_disruptor": ("Endocrine Disruption Concern", "high"),
            "iarc_2b": ("IARC Group 2B (Possibly Carcinogenic — Hazard Classification)", "moderate"),
            "trans_fat": ("Industrial Trans Fat Detected", "critical"),
            "microplastic": ("Microplastic Environmental Hazard", "high"),
            "lethal_mixing_hazard": ("Acute Chemical Mixing Hazard", "high"),
            "strong_skin_sensitizer": ("High Contact Allergy Sensitizer", "high"),
        }
        for tag in entry.risk_tags:
            if tag in tag_map:
                label, sev = tag_map[tag]
                fid = f"tox_{tag}_{entry.canonical_id}"
                if fid not in seen_flag_ids:
                    seen_flag_ids.add(fid)
                    flags.append(
                        RiskFlag(
                            flag_id=fid,
                            title=f"{label}: {entry.canonical_name}",
                            flag_type="additive",
                            severity=sev,
                            ingredient_name=entry.canonical_name,
                            hazard_summary=entry.why_it_matters,
                            exposure_risk_context=entry.hazard_vs_exposure_note,
                            evidence_level=entry.evidence_level,
                            regulatory_source=", ".join({c.authority for c in entry.citations}) or "Curated Toxicology KB",
                            citations=[c.to_dict() for c in entry.citations],
                        )
                    )

    # 4. Nutrition Threshold Flags (WHO / FSSAI HFSS thresholds per 100g)
    if product.category == "food" and product.nutrition:
        n = product.nutrition
        if n.added_sugar_g >= 15.0 or n.total_sugar_g >= 22.5:
            flags.append(
                RiskFlag(
                    flag_id="nutr_high_sugar",
                    title=f"High Sugar ({n.total_sugar_g:.1f}g per {n.serving_size_g:.0f}g)",
                    flag_type="nutrition",
                    severity="high",
                    ingredient_name="Total / Added Sugars",
                    hazard_summary="Exceeds WHO/UK/FSSAI high-sugar threshold (>22.5g total sugar or >15g added sugar per 100g).",
                    exposure_risk_context="A single 100g serving can exceed 100% of WHO's ideal 25g/day free-sugar target.",
                    evidence_level="strong",
                    regulatory_source="WHO / FSSAI HFSS Guidelines",
                )
            )
        if n.sodium_mg >= 600.0:
            flags.append(
                RiskFlag(
                    flag_id="nutr_high_sodium",
                    title=f"High Sodium ({n.sodium_mg:.0f}mg per {n.serving_size_g:.0f}g)",
                    flag_type="nutrition",
                    severity="high",
                    ingredient_name="Sodium",
                    hazard_summary="Exceeds high-sodium threshold (>=600mg per 100g).",
                    exposure_risk_context="Represents >=30% of the WHO 2,000mg daily adult sodium cap in a 100g portion.",
                    evidence_level="strong",
                    regulatory_source="WHO / AHA Sodium Guidelines",
                )
            )
        if n.trans_fat_g >= 0.5:
            flags.append(
                RiskFlag(
                    flag_id="nutr_trans_fat",
                    title=f"Elevated Trans Fat ({n.trans_fat_g:.1f}g per {n.serving_size_g:.0f}g)",
                    flag_type="nutrition",
                    severity="critical",
                    ingredient_name="Trans Fat",
                    hazard_summary="Contains measurable trans fat linked to elevated coronary heart disease risk.",
                    exposure_risk_context="WHO recommends keeping industrial trans fat effectively at 0g/day.",
                    evidence_level="strong",
                    regulatory_source="WHO REPLACE / FSSAI",
                )
            )

    # 4b. Multilingual raw-label allergen fallback (primary ingredients only; excludes "may contain" trace clauses)
    raw_clean = re.sub(r"[_*]", "", product.ingredients_raw or "").lower()
    raw_primary = re.split(
        r"\b(?:may\s+contain|peut\s+contenir|traces\s+of|traces\s+de|puede\s+contener|kann\s+spuren\s+enthalten)\b",
        raw_clean,
        maxsplit=1,
        flags=re.IGNORECASE,
    )[0]
    if product.category == "food" and raw_primary:
        for allergen_key, pat in MULTILINGUAL_ALLERGEN_PATTERNS.items():
            if allergen_key not in allergens_found and re.search(pat, raw_primary, flags=re.IGNORECASE):
                allergens_found.add(allergen_key)
                fid = f"allergen_lexical_{allergen_key}"
                if fid not in seen_flag_ids:
                    seen_flag_ids.add(fid)
                    flags.append(
                        RiskFlag(
                            flag_id=fid,
                            title=f"Allergen Present: {allergen_key.replace('_', ' ').title()}",
                            flag_type="allergen",
                            severity="high",
                            ingredient_name=allergen_key.replace("_", " ").title(),
                            hazard_summary=f"Multilingual label scan detected {allergen_key.replace('_', ' ')} term in declared ingredients.",
                            exposure_risk_context="Verify the physical packaging for mandatory allergen bolding and cross-contact notices.",
                            evidence_level="strong",
                            regulatory_source="FDA / EU Annex II / FSSAI Allergen Rules",
                        )
                    )

    # 5. Intra-product Ingredient Interactions
    flags.extend(detect_interactions(canonical_ids, domain=product.category))

    return flags, sorted(allergens_found)
