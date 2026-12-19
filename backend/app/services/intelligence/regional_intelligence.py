"""Regional Product Intelligence Engine (India FMCG State-Wise Availability & Brand Comparisons)."""
from __future__ import annotations

from typing import Any, Dict, List, Optional

from app.data.products_catalog import list_all_products
from app.services.normalization_engine import parse_and_normalize_ingredients
from app.services.risk_engine import analyze_product_risks
from app.services.scoring_engine import compute_health_score

# State-wise retail / quick-commerce availability enrichment for Indian FMCG market
INDIAN_STATE_AVAILABILITY: Dict[str, List[str]] = {
    "prod_choco_cereal_01": ["KA", "MH", "DL", "TN", "TG", "WB", "GJ", "UP", "KL"],
    "prod_oat_cereal_02": ["KA", "MH", "DL", "TN", "TG", "GJ", "KL"],
    "prod_oat_plain_03": ["KA", "MH", "DL", "TN", "TG", "WB", "GJ", "UP", "KL", "RJ"],
    "prod_diet_soda_04": ["KA", "MH", "DL", "TN", "TG", "WB"],
    "prod_sparkling_lime_05": ["KA", "MH", "DL", "TG", "TN"],
    "prod_biscuit_transfat_06": ["UP", "BR", "MP", "MH", "WB", "KA", "TN"],
    "prod_serum_retinol_07": ["KA", "MH", "DL", "TG", "TN", "WB"],
    "prod_serum_barrier_08": ["KA", "MH", "DL", "TG", "TN", "KL", "GJ"],
    "prod_sunscreen_mineral_09": ["KA", "MH", "DL", "TG", "TN", "GA", "KL"],
    "prod_scrub_microbead_10": ["UP", "MH", "KA", "TN", "WB"],
    "prod_cleanser_gentle_11": ["KA", "MH", "DL", "TG", "TN", "KL"],
    "prod_cleaner_bleach_12": ["KA", "MH", "DL", "TN", "TG", "WB", "GJ", "UP"],
    "prod_cleaner_plant_13": ["KA", "MH", "DL", "TG", "TN", "KL"],
}

STATE_NAMES = {
    "KA": "Karnataka", "MH": "Maharashtra", "DL": "Delhi NCR", "TN": "Tamil Nadu",
    "TG": "Telangana", "WB": "West Bengal", "GJ": "Gujarat", "UP": "Uttar Pradesh",
    "KL": "Kerala", "RJ": "Rajasthan", "BR": "Bihar", "MP": "Madhya Pradesh", "GA": "Goa",
}


def query_regional_products(
    state_code: Optional[str] = None,
    category: Optional[str] = None,
    query: Optional[str] = None,
) -> Dict[str, Any]:
    """Search Indian FMCG products with state-wise availability and brand transparency scores."""
    st = state_code.upper().strip() if state_code else None
    cat = category.lower().strip() if category and category != "all" else None
    ql = query.lower().strip() if query else None

    results: List[Dict[str, Any]] = []
    brand_buckets: Dict[str, List[int]] = {}

    for prod in list_all_products():
        states = INDIAN_STATE_AVAILABILITY.get(prod.product_id, ["KA", "MH", "DL"])
        if st and st not in states:
            continue
        if cat and prod.category != cat:
            continue
        if ql and ql not in prod.name.lower() and ql not in prod.brand.lower() and ql not in prod.sub_category.lower():
            continue

        parsed = parse_and_normalize_ingredients(prod.ingredients_raw)
        flags, _ = analyze_product_risks(prod, parsed, jurisdiction="IN")
        score_info = compute_health_score(prod, parsed, flags)

        brand_buckets.setdefault(prod.brand, []).append(score_info["score"])
        results.append({
            "product_id": prod.product_id,
            "barcode": prod.barcode,
            "name": prod.name,
            "brand": prod.brand,
            "category": prod.category,
            "sub_category": prod.sub_category,
            "price_inr": prod.price_inr,
            "score": score_info["score"],
            "letter_grade": score_info["letter_grade"],
            "states_available": [STATE_NAMES.get(s, s) for s in states],
            "state_codes": states,
        })

    results.sort(key=lambda r: r["score"], reverse=True)
    brand_comparison = sorted(
        [
            {"brand": b, "avg_score": round(sum(s) / len(s), 1), "product_count": len(s)}
            for b, s in brand_buckets.items()
        ],
        key=lambda x: x["avg_score"],
        reverse=True,
    )

    return {
        "region": STATE_NAMES.get(st, "All India") if st else "All India",
        "count": len(results),
        "products": results,
        "brand_comparison": brand_comparison,
    }
