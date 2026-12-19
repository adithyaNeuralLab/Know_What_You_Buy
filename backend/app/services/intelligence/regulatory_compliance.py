"""Regulatory Compliance Checker (FSSAI, BIS, EU, FDA)."""
from __future__ import annotations

from typing import Any, Dict, List

from app.models.schemas import ParsedIngredient, ProductRecord
from app.services.claims_detector import verify_front_of_pack_claims


def check_regulatory_compliance(
    product: ProductRecord,
    parsed_ingredients: List[ParsedIngredient],
    jurisdiction: str = "IN",
) -> Dict[str, Any]:
    """Validate ingredient disclosures, allergen labels, mandatory warnings, and claims against FSSAI/BIS/EU/FDA."""
    jur = jurisdiction.upper()
    violations: List[Dict[str, str]] = []
    passed_checks: List[str] = []

    cids = {p.canonical_id for p in parsed_ingredients if p.canonical_id}
    raw = product.ingredients_raw.strip()

    # 1. Ingredient list completeness
    if len(raw) >= 10:
        passed_checks.append("Ingredient list present.")
    else:
        violations.append({
            "rule": "mandatory_ingredient_declaration",
            "authority": "FSSAI / FDA / EU",
            "severity": "high",
            "detail": "Ingredient declaration is missing or incomplete.",
        })

    # 2. Food nutrition panel presence
    if product.category == "food":
        if product.nutrition is not None:
            passed_checks.append("Nutrition panel present (kcal, sugar, sodium, fats).")
        else:
            violations.append({
                "rule": "mandatory_nutrition_table",
                "authority": "FSSAI Labelling Regs 2020 / FDA 21 CFR 101",
                "severity": "moderate",
                "detail": "Nutrition facts panel missing from product record.",
            })

    # 3. Jurisdiction-specific substance bans & mandatory advisories
    for p in parsed_ingredients:
        if not p.entry:
            continue
        for reg in p.entry.regulatory_statuses:
            if p.entry.canonical_id == "ing_titanium_dioxide" and product.category == "cosmetics":
                continue
            if reg.jurisdiction == jur:
                if reg.status == "banned":
                    violations.append({
                        "rule": f"banned_substance_{jur}",
                        "authority": f"{jur} Regulatory Authority",
                        "severity": "critical",
                        "detail": f"{p.entry.canonical_name} is BANNED in {jur}: {reg.notes}",
                    })
                elif reg.status == "warning_required":
                    violations.append({
                        "rule": f"mandatory_warning_statement_{jur}",
                        "authority": f"{jur} Labelling Regulation",
                        "severity": "moderate",
                        "detail": f"Requires mandatory on-pack advisory for {p.entry.canonical_name}: {reg.notes}",
                    })

    # 4. India FSSAI trans-fat cap (<=2%) & Veg/Non-Veg symbol check
    if jur == "IN" and product.category == "food":
        if product.nutrition and product.nutrition.trans_fat_g > 2.0:
            violations.append({
                "rule": "fssai_trans_fat_cap_2pct",
                "authority": "FSSAI (India)",
                "severity": "critical",
                "detail": f"Declared trans fat ({product.nutrition.trans_fat_g}g) risks breaching FSSAI 2% cap.",
            })
        if "ing_gelatin" in cids:
            violations.append({
                "rule": "fssai_non_veg_logo",
                "authority": "FSSAI (India)",
                "severity": "moderate",
                "detail": "Contains animal-derived Gelatin — requires mandatory FSSAI brown non-vegetarian symbol.",
            })

    # 5. India BIS / EU / US Microbead rinse-off ban
    if "ing_polyethylene_microbeads" in cids:
        violations.append({
            "rule": "microbeads_rinse_off_ban",
            "authority": "BIS (India) / EU REACH / US Microbead-Free Waters Act",
            "severity": "critical",
            "detail": "Polyethylene microbeads are prohibited in rinse-off personal care scrubs.",
        })

    # 6. Claims truthfulness check
    claims_audit = verify_front_of_pack_claims(product, parsed_ingredients)
    for cv in claims_audit["claim_verdicts"]:
        if cv["verdict"] == "contradicted":
            violations.append({
                "rule": "misleading_product_claim",
                "authority": "FSSAI Claims Regs / ASCI / FTC / EU 1924/2006",
                "severity": "high",
                "detail": f"Claim '{cv['claim']}' contradicted by ingredient list: {cv['explanation']}",
            })

    compliant = not any(v["severity"] in ("critical", "high") for v in violations)
    return {
        "jurisdiction": jur,
        "compliant": compliant,
        "compliance_status": "compliant" if not violations else ("non_compliant" if not compliant else "advisories_required"),
        "passed_checks": passed_checks,
        "violations_and_advisories": violations,
    }
