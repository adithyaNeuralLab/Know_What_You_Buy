"""Unified Product Analysis Orchestrator & Side-by-Side Comparison Service."""
from __future__ import annotations

from typing import Any, Dict, List, Optional

from app.data.knowledge_base import KB_LAST_AUDITED, KB_VERSION, MEDICAL_DISCLAIMER
from app.models.schemas import ProductRecord, UserProfile
from app.services.alternatives_engine import recommend_safer_alternatives
from app.services.claims_detector import verify_front_of_pack_claims
from app.services.normalization_engine import parse_and_normalize_ingredients
from app.services.personalization_engine import evaluate_personalization
from app.services.risk_engine import analyze_product_risks
from app.services.scoring_engine import compute_health_score


def analyze_product_complete(
    product: ProductRecord,
    profile: Optional[UserProfile] = None,
) -> Dict[str, Any]:
    """Run full transparency analysis pipeline on a ProductRecord."""
    active_profile = profile or UserProfile()
    parsed = parse_and_normalize_ingredients(product.ingredients_raw)
    risk_flags, allergens = analyze_product_risks(
        product, parsed, jurisdiction=active_profile.jurisdiction
    )
    score_info = compute_health_score(product, parsed, risk_flags)
    personalization = evaluate_personalization(product, parsed, active_profile)
    claims_audit = verify_front_of_pack_claims(product, parsed)
    alternatives = recommend_safer_alternatives(
        product, target_score=score_info["score"], profile=active_profile
    )

    recognized_count = sum(1 for p in parsed if p.entry is not None)
    coverage_pct = round((recognized_count / max(1, len(parsed))) * 100.0, 1)

    return {
        "product": product.to_dict(),
        "score": score_info,
        "personalization": personalization,
        "allergens_detected": allergens,
        "risk_flags": [f.to_dict() for f in risk_flags],
        "claims_verification": claims_audit,
        "ingredients_parsed": [p.to_dict() for p in parsed],
        "ingredient_coverage": {
            "total_parsed": len(parsed),
            "kb_matched": recognized_count,
            "coverage_percent": coverage_pct,
        },
        "alternatives": alternatives,
        "sustainability": product.sustainability,
        "trust_metadata": {
            "kb_version": KB_VERSION,
            "kb_last_audited": KB_LAST_AUDITED,
            "sponsored_content": False,
            "medical_disclaimer": MEDICAL_DISCLAIMER,
        },
    }


def compare_products(
    products: List[ProductRecord],
    profile: Optional[UserProfile] = None,
) -> Dict[str, Any]:
    """Compare two or more products side by side and identify the best profile-compatible choice."""
    active_profile = profile or UserProfile()
    analyses = [analyze_product_complete(p, active_profile) for p in products]

    # Pick winner: compatible first, then highest score
    ranked = sorted(
        analyses,
        key=lambda a: (
            1 if a["personalization"]["compatible"] else 0,
            a["score"]["score"],
        ),
        reverse=True,
    )
    winner = ranked[0] if ranked else None

    return {
        "compared_count": len(analyses),
        "profile_used": active_profile.display_name,
        "recommended_winner": {
            "product_id": winner["product"]["product_id"],
            "name": winner["product"]["name"],
            "score": winner["score"]["score"],
            "compatible": winner["personalization"]["compatible"],
        } if winner else None,
        "comparisons": [
            {
                "product_id": a["product"]["product_id"],
                "name": a["product"]["name"],
                "brand": a["product"]["brand"],
                "category": a["product"]["category"],
                "price_inr": a["product"]["price_inr"],
                "score": a["score"]["score"],
                "traffic_light": a["score"]["traffic_light"],
                "letter_grade": a["score"]["letter_grade"],
                "nova_group": a["score"]["nova_group"],
                "compatible": a["personalization"]["compatible"],
                "compatibility_status": a["personalization"]["compatibility_status"],
                "allergens": a["allergens_detected"],
                "risk_flag_count": len(a["risk_flags"]),
                "misleading_claims": a["claims_verification"]["misleading_or_contradicted_count"],
                "sustainability": a["sustainability"],
            }
            for a in analyses
        ],
    }
