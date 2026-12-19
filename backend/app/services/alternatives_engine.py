"""Non-Sponsored Safer Alternatives Recommendation Engine.

Finds same-category / sub-category products with strictly better health scores
that satisfy the user's allergy, dietary, medical, and regional availability
constraints—explicitly avoiding paid placements or sponsored bias.
"""
from __future__ import annotations

from typing import Any, Dict, List

from app.data.products_catalog import list_all_products
from app.models.schemas import ProductRecord, UserProfile
from app.services.normalization_engine import parse_and_normalize_ingredients
from app.services.personalization_engine import evaluate_personalization
from app.services.risk_engine import analyze_product_risks
from app.services.scoring_engine import compute_health_score


def recommend_safer_alternatives(
    target_product: ProductRecord,
    target_score: int,
    profile: UserProfile,
    max_results: int = 3,
) -> Dict[str, Any]:
    """Recommend higher-scoring, profile-compatible, locally available non-sponsored alternatives."""
    candidates: List[Dict[str, Any]] = []
    region = profile.jurisdiction.upper()

    for candidate in list_all_products():
        if candidate.product_id == target_product.product_id:
            continue
        if candidate.category != target_product.category:
            continue
        # Prefer exact sub-category match first
        same_sub = candidate.sub_category == target_product.sub_category
        if not same_sub:
            continue
        # Regional availability check
        if region not in candidate.availability_regions and "GLOBAL" not in candidate.availability_regions:
            continue

        parsed = parse_and_normalize_ingredients(candidate.ingredients_raw)
        risk_flags, _ = analyze_product_risks(candidate, parsed, jurisdiction=region)
        score_info = compute_health_score(candidate, parsed, risk_flags)
        pers = evaluate_personalization(candidate, parsed, profile)

        # Must be strictly healthier AND compatible with user's allergies/diet/conditions
        if score_info["score"] <= target_score:
            continue
        if not pers["compatible"]:
            continue

        price_delta_inr = round(candidate.price_inr - target_product.price_inr, 2)
        price_note = (
            f"₹{abs(price_delta_inr):.0f} cheaper"
            if price_delta_inr < 0
            else (f"₹{price_delta_inr:.0f} more" if price_delta_inr > 0 else "Same price")
        )

        # Rank primarily by health score gain, with minor bonus for affordability & zero cautions
        rank_score = (
            (score_info["score"] - target_score) * 2.0
            + (10.0 if pers["compatibility_status"] == "compatible" else 0.0)
            + (5.0 if price_delta_inr <= 0 else -min(5.0, price_delta_inr / 200.0))
        )

        candidates.append(
            {
                "product_id": candidate.product_id,
                "barcode": candidate.barcode,
                "name": candidate.name,
                "brand": candidate.brand,
                "score": score_info["score"],
                "score_delta": score_info["score"] - target_score,
                "traffic_light": score_info["traffic_light"],
                "letter_grade": score_info["letter_grade"],
                "price_inr": candidate.price_inr,
                "price_usd": candidate.price_usd,
                "price_comparison": price_note,
                "compatibility_status": pers["compatibility_status"],
                "why_better": (
                    f"+{score_info['score'] - target_score} pts higher transparency score; "
                    f"compatible with {profile.display_name}'s profile ({price_note})."
                ),
                "sponsored": False,
                "_rank": rank_score,
            }
        )

    candidates.sort(key=lambda c: c["_rank"], reverse=True)
    for c in candidates:
        c.pop("_rank", None)

    return {
        "editorial_policy": "100% Non-Sponsored. Ranked strictly by evidence-based health score, personal profile compatibility, and local price/availability.",
        "count": len(candidates[:max_results]),
        "alternatives": candidates[:max_results],
    }
