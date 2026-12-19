"""Smart Family Shopping Profile Evaluator.

Evaluates an entire shopping list against ALL household members' distinct
allergies, diets, medical conditions, pregnancy, and pediatric restrictions.
"""
from __future__ import annotations

from typing import Any, Dict, List

from app.models.schemas import ProductRecord, UserProfile
from app.services.normalization_engine import parse_and_normalize_ingredients
from app.services.personalization_engine import evaluate_personalization


def evaluate_family_shopping_list(
    products: List[ProductRecord],
    family_members: List[UserProfile],
) -> Dict[str, Any]:
    """Cross-matrix evaluation of every shopping list item against every household member."""
    matrix: List[Dict[str, Any]] = []
    universal_safe_items: List[str] = []
    conflict_items: List[Dict[str, Any]] = []

    for prod in products:
        parsed = parse_and_normalize_ingredients(prod.ingredients_raw)
        member_results: List[Dict[str, Any]] = []
        any_blocker = False

        for member in family_members:
            res = evaluate_personalization(prod, parsed, member)
            if not res["compatible"]:
                any_blocker = True
            member_results.append({
                "member_name": member.display_name,
                "age_group": member.age_group,
                "compatible": res["compatible"],
                "status": res["compatibility_status"],
                "blockers": res["blockers"],
                "cautions": res["cautions"],
            })

        entry = {
            "product_id": prod.product_id,
            "product_name": prod.name,
            "safe_for_entire_family": not any_blocker,
            "member_compatibility": member_results,
        }
        matrix.append(entry)
        if not any_blocker:
            universal_safe_items.append(prod.name)
        else:
            conflict_items.append({
                "product_name": prod.name,
                "affected_members": [m["member_name"] for m in member_results if not m["compatible"]],
            })

    return {
        "family_member_count": len(family_members),
        "shopping_list_count": len(products),
        "safe_for_all_count": len(universal_safe_items),
        "safe_for_all_items": universal_safe_items,
        "family_conflicts": conflict_items,
        "matrix": matrix,
    }
