"""Product Price Intelligence & Misleading Discount / Shrinkflation Detector."""
from __future__ import annotations

from typing import Any, Dict, List, Optional


def analyze_price_intelligence(
    product_name: str,
    current_price_inr: float,
    current_quantity_g_or_ml: float,
    claimed_mrp_inr: Optional[float] = None,
    historical_records: Optional[List[Dict[str, Any]]] = None,
    category_avg_per_100: float = 65.0,
) -> Dict[str, Any]:
    """Track unit price per 100g/ml, detect shrinkflation, misleading discounts, and value score."""
    qty = max(1.0, float(current_quantity_g_or_ml))
    unit_price = round((float(current_price_inr) / qty) * 100.0, 2)

    alerts: List[str] = []
    shrinkflation_detected = False
    misleading_discount_detected = False
    historical_unit_change_pct = 0.0

    if historical_records:
        earliest = historical_records[0]
        old_qty = max(1.0, float(earliest.get("quantity_g_or_ml", qty)))
        old_price = float(earliest.get("price_inr", current_price_inr))
        old_unit = round((old_price / old_qty) * 100.0, 2)
        if old_unit > 0:
            historical_unit_change_pct = round(((unit_price - old_unit) / old_unit) * 100.0, 1)
        if qty < old_qty and unit_price > old_unit:
            shrinkflation_detected = True
            alerts.append(
                f"Shrinkflation Alert: Pack shrank from {old_qty:.0f}g/ml to {qty:.0f}g/ml while unit price rose +{historical_unit_change_pct}%."
            )
        # Check fake/inflated MRP discount
        max_hist_price = max(float(r.get("price_inr", 0)) for r in historical_records)
        if claimed_mrp_inr and claimed_mrp_inr > max_hist_price * 1.15 and current_price_inr >= max_hist_price * 0.98:
            misleading_discount_detected = True
            alerts.append(
                f"Misleading Discount Alert: Claimed MRP (₹{claimed_mrp_inr:.0f}) is inflated above recent selling history (₹{max_hist_price:.0f}); actual savings are negligible."
            )

    value_ratio = round(category_avg_per_100 / max(1.0, unit_price), 2)
    value_rating = "high_value" if value_ratio >= 1.15 else ("fair_value" if value_ratio >= 0.80 else "premium_priced")

    return {
        "product_name": product_name,
        "current_price_inr": round(current_price_inr, 2),
        "quantity_g_or_ml": qty,
        "price_per_100_units_inr": unit_price,
        "category_benchmark_per_100_inr": category_avg_per_100,
        "value_for_money_rating": value_rating,
        "historical_unit_price_change_pct": historical_unit_change_pct,
        "shrinkflation_detected": shrinkflation_detected,
        "misleading_discount_detected": misleading_discount_detected,
        "alerts": alerts,
    }
