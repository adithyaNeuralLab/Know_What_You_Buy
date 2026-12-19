"""Product Formulation Change & Shrinkflation Detector."""
from __future__ import annotations

from typing import Any, Dict, List

from app.services.normalization_engine import parse_and_normalize_ingredients


def detect_formulation_changes(
    historical_snapshot: Dict[str, Any],
    current_snapshot: Dict[str, Any],
) -> Dict[str, Any]:
    """Compare historical vs current ingredient lists, nutrition, net weight, and price."""
    old_parsed = parse_and_normalize_ingredients(historical_snapshot.get("ingredients_raw", ""))
    new_parsed = parse_and_normalize_ingredients(current_snapshot.get("ingredients_raw", ""))

    old_names = [p.normalized_name for p in old_parsed]
    new_names = [p.normalized_name for p in new_parsed]
    old_set = set(old_names)
    new_set = set(new_names)

    added = sorted(new_set - old_set)
    removed = sorted(old_set - new_set)

    # Check top-3 primary ingredient rank shifts
    rank_shifts: List[Dict[str, Any]] = []
    old_ranks = {p.normalized_name: p.rank_position for p in old_parsed}
    for p in new_parsed:
        if p.normalized_name in old_ranks and old_ranks[p.normalized_name] != p.rank_position:
            rank_shifts.append({
                "ingredient": p.normalized_name,
                "previous_rank": old_ranks[p.normalized_name],
                "current_rank": p.rank_position,
            })

    # Nutrition deltas
    old_n = historical_snapshot.get("nutrition") or {}
    new_n = current_snapshot.get("nutrition") or {}
    nutrition_deltas: Dict[str, float] = {}
    for k in ("total_sugar_g", "added_sugar_g", "sodium_mg", "saturated_fat_g", "protein_g", "fiber_g", "energy_kcal"):
        if k in old_n and k in new_n:
            delta = round(float(new_n[k]) - float(old_n[k]), 2)
            if abs(delta) >= 0.1:
                nutrition_deltas[k] = delta

    # Shrinkflation & unit-price calculation
    old_wt = float(historical_snapshot.get("net_weight_g", 100.0) or 100.0)
    new_wt = float(current_snapshot.get("net_weight_g", old_wt) or old_wt)
    old_price = float(historical_snapshot.get("price_inr", 0.0) or 0.0)
    new_price = float(current_snapshot.get("price_inr", old_price) or old_price)

    old_unit = round((old_price / old_wt) * 100.0, 2) if old_wt > 0 else 0.0
    new_unit = round((new_price / new_wt) * 100.0, 2) if new_wt > 0 else 0.0
    unit_price_change_pct = round(((new_unit - old_unit) / old_unit) * 100.0, 1) if old_unit > 0 else 0.0
    weight_change_pct = round(((new_wt - old_wt) / old_wt) * 100.0, 1) if old_wt > 0 else 0.0

    shrinkflation_detected = new_wt < old_wt and new_unit > old_unit
    reformulation_detected = bool(added or removed or rank_shifts)

    # Quality impact verdict
    quality_notes: List[str] = []
    if nutrition_deltas.get("total_sugar_g", 0) > 1.5:
        quality_notes.append(f"Sugar increased by +{nutrition_deltas['total_sugar_g']}g/100g.")
    if nutrition_deltas.get("protein_g", 0) < -1.0:
        quality_notes.append(f"Protein dropped by {nutrition_deltas['protein_g']}g/100g.")
    if any("palm" in a.lower() or "maltodextrin" in a.lower() or "hfcs" in a.lower() for a in added):
        quality_notes.append("Added lower-cost industrial filler/oil ingredient(s).")
    if shrinkflation_detected:
        quality_notes.append(
            f"Shrinkflation detected: pack size shrank by {abs(weight_change_pct)}% ({old_wt:.0f}g -> {new_wt:.0f}g), "
            f"raising effective price per 100g by +{unit_price_change_pct}%."
        )

    return {
        "reformulation_detected": reformulation_detected,
        "shrinkflation_detected": shrinkflation_detected,
        "ingredients_added": added,
        "ingredients_removed": removed,
        "rank_shifts": rank_shifts,
        "nutrition_deltas": nutrition_deltas,
        "packaging_and_price": {
            "previous_weight_g": old_wt,
            "current_weight_g": new_wt,
            "weight_change_pct": weight_change_pct,
            "previous_price_per_100g": old_unit,
            "current_price_per_100g": new_unit,
            "effective_unit_price_change_pct": unit_price_change_pct,
        },
        "quality_summary": quality_notes or ["No major degradation or shrinkflation detected between snapshots."],
    }
