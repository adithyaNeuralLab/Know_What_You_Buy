"""Unified KWYB Intelligence Engine.

Combines CV/OCR, NLP Normalization, Ingredient Knowledge Graph, NOVA Processing
Classification, Nutrition Intelligence (WHO/ICMR-NIN/FSSAI), Authenticity
Verification, Regulatory Compliance, Child Safety, Sustainability Footprint,
Price Intelligence, Explainable AI (with confidence intervals & uncertainty),
Scientific Evidence Retrieval, and Grounded RAG into one cohesive decision-support
pipeline.
"""
from __future__ import annotations

from typing import Any, Dict, Optional

from app.models.schemas import ProductRecord, UserProfile
from app.services.analysis_orchestrator import analyze_product_complete
from app.services.intelligence.authenticity_verifier import verify_product_authenticity
from app.services.intelligence.child_safety import assess_child_safety
from app.services.intelligence.evidence_explorer import explore_scientific_evidence
from app.services.intelligence.explainable_ai import build_explainable_ai_dashboard
from app.services.intelligence.ingredient_graph import build_ingredient_graph
from app.services.intelligence.label_translator import translate_label_ingredients
from app.services.intelligence.meal_comparator import compare_with_homemade_and_restaurant
from app.services.intelligence.nova_classifier import classify_nova_processing
from app.services.intelligence.nutrition_intelligence import analyze_nutrition_intelligence
from app.services.intelligence.price_intelligence import analyze_price_intelligence
from app.services.intelligence.regulatory_compliance import check_regulatory_compliance
from app.services.intelligence.safety_timeline import build_product_safety_timeline
from app.services.intelligence.substitution_engine import suggest_personalized_substitutions
from app.services.intelligence.supply_chain import analyze_supply_chain
from app.services.intelligence.sustainability_analyzer import analyze_sustainability_footprint
from app.services.normalization_engine import parse_and_normalize_ingredients


def run_kwyb_intelligence_engine(
    product: ProductRecord,
    profile: Optional[UserProfile] = None,
    batch_number: Optional[str] = None,
    mfg_date: Optional[str] = None,
    expiry_date: Optional[str] = None,
    fssai_license: Optional[str] = None,
    net_weight_g: float = 100.0,
    ocr_confidence: Optional[float] = None,
) -> Dict[str, Any]:
    """Execute the full unified KWYB Intelligence Engine decision-support report."""
    active_profile = profile or UserProfile()
    base = analyze_product_complete(product, active_profile)
    parsed = parse_and_normalize_ingredients(product.ingredients_raw)
    canonical_ids = [p.canonical_id for p in parsed if p.canonical_id]

    nova_info = (
        classify_nova_processing(product.ingredients_raw, parsed)
        if product.category == "food"
        else None
    )
    nutrition_intel = (
        analyze_nutrition_intelligence(nutrition=product.nutrition)
        if product.category == "food" and product.nutrition
        else None
    )
    authenticity = verify_product_authenticity(
        barcode=product.barcode,
        batch_number=batch_number,
        mfg_date=mfg_date,
        expiry_date=expiry_date,
        fssai_license=fssai_license,
        claimed_country_of_origin="India" if product.country_of_sale == "IN" else None,
    )
    compliance = check_regulatory_compliance(product, parsed, jurisdiction=active_profile.jurisdiction)
    child_safety = assess_child_safety(
        product, parsed, age_band="1-3y" if active_profile.age_group in ("infant", "child") else "4-8y"
    )
    xai = build_explainable_ai_dashboard(base, ocr_confidence=ocr_confidence)
    graph = build_ingredient_graph(focus_ingredient_ids=canonical_ids)
    supply_chain = analyze_supply_chain(product, parsed)
    sustainability = analyze_sustainability_footprint(product, parsed)
    price_intel = analyze_price_intelligence(
        product.name,
        current_price_inr=product.price_inr or 100.0,
        current_quantity_g_or_ml=net_weight_g,
    )
    substitutions = suggest_personalized_substitutions(
        product, parsed, base["score"]["score"], active_profile
    )
    timeline = build_product_safety_timeline(product, parsed)
    translation = translate_label_ingredients(parsed, target_language=active_profile.language or "hi")
    meal_comparison = (
        compare_with_homemade_and_restaurant(product)
        if product.category == "food"
        else None
    )

    # Pull peer-reviewed papers for top flagged ingredient (if any)
    flagged_evidence = None
    for p in parsed:
        if p.entry and p.entry.base_risk_penalty >= 10:
            ev = explore_scientific_evidence(p.entry.canonical_name)
            if ev["paper_count"] > 0:
                flagged_evidence = ev
                break

    return {
        "engine": "KWYB Intelligence Engine v2.0",
        "core_analysis": base,
        "explainable_ai": xai,
        "authenticity_verification": authenticity,
        "regulatory_compliance": compliance,
        "nova_processing": nova_info,
        "nutrition_intelligence": nutrition_intel,
        "child_safety": child_safety,
        "ingredient_graph": graph,
        "supply_chain_transparency": supply_chain,
        "sustainability_footprint": sustainability,
        "price_intelligence": price_intel,
        "personalized_substitutions": substitutions,
        "safety_timeline": timeline,
        "regional_label_translation": translation,
        "homemade_and_restaurant_comparison": meal_comparison,
        "highlighted_scientific_evidence": flagged_evidence,
    }
