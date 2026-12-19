"""Offline-First Regional Sync, Public Transparency Leaderboard, and Research Analytics."""
from __future__ import annotations

from datetime import datetime, timezone
from typing import Any, Dict, List, Optional

from app.data.knowledge_base import KB_VERSION
from app.data.products_catalog import list_all_products
from app.data.recalls_feed import get_recalls_feed
from app.models.schemas import ProductRecord
from app.services.claims_detector import verify_front_of_pack_claims
from app.services.intelligence.nova_classifier import classify_nova_processing
from app.services.intelligence.regulatory_compliance import check_regulatory_compliance
from app.services.normalization_engine import parse_and_normalize_ingredients


def build_offline_regional_sync_pack(region: str = "IN") -> Dict[str, Any]:
    """Build compact offline-first database sync bundle for low-connectivity scanning."""
    reg = region.upper()
    products = [p for p in list_all_products() if reg in p.availability_regions or "GLOBAL" in p.availability_regions]
    recalls = get_recalls_feed(jurisdiction=reg)

    return {
        "sync_version": f"{KB_VERSION}-{reg}",
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "region": reg,
        "product_count": len(products),
        "recall_count": len(recalls),
        "products_compact": [
            {
                "barcode": p.barcode,
                "product_id": p.product_id,
                "name": p.name,
                "brand": p.brand,
                "category": p.category,
                "ingredients_raw": p.ingredients_raw,
                "price_inr": p.price_inr,
            }
            for p in products
        ],
        "active_recalls": recalls,
    }


def compute_public_transparency_leaderboard(
    products: Optional[List[ProductRecord]] = None,
    jurisdiction: str = "IN",
) -> Dict[str, Any]:
    """Rank brands strictly on disclosure transparency, label completeness, certifications, and compliance.

    Explicitly NOT a subjective healthiness ranking — rewards honest, complete, compliant labeling.
    """
    catalog = products if products is not None else list_all_products()
    brand_scores: Dict[str, List[Dict[str, Any]]] = {}

    for prod in catalog:
        parsed = parse_and_normalize_ingredients(prod.ingredients_raw)
        claims = verify_front_of_pack_claims(prod, parsed)
        comp = check_regulatory_compliance(prod, parsed, jurisdiction=jurisdiction)

        # Disclosure transparency score (0-100)
        t_score = 40.0
        # 1. Ingredient list completeness & percentage disclosure
        if len(parsed) >= 1:
            t_score += 15.0
        if any(p.percentage is not None for p in parsed):
            t_score += 10.0
        # 2. Avoids undisclosed umbrella 'Parfum / Fragrance'
        if not any(p.canonical_id == "ing_parfum" for p in parsed):
            t_score += 10.0
        # 3. Nutrition panel provided (for food) or eco metadata provided
        if (prod.category == "food" and prod.nutrition) or (prod.category != "food" and prod.sustainability):
            t_score += 10.0
        # 4. Truthful claims (penalize contradicted/misleading claims heavily)
        misleading = claims["misleading_or_contradicted_count"]
        t_score -= misleading * 15.0
        # 5. Regulatory compliance & verified certifications
        if comp["compliant"]:
            t_score += 15.0
        else:
            t_score -= 15.0

        t_score = max(0.0, min(100.0, t_score))
        brand_scores.setdefault(prod.brand, []).append({
            "product_id": prod.product_id,
            "transparency_score": round(t_score, 1),
            "compliant": comp["compliant"],
            "misleading_claims": misleading,
        })

    leaderboard = []
    for brand, items in brand_scores.items():
        avg_t = round(sum(x["transparency_score"] for x in items) / len(items), 1)
        comp_rate = round((sum(1 for x in items if x["compliant"]) / len(items)) * 100.0, 1)
        total_misleading = sum(x["misleading_claims"] for x in items)
        leaderboard.append({
            "brand": brand,
            "transparency_score": avg_t,
            "products_audited": len(items),
            "regulatory_compliance_rate_pct": comp_rate,
            "misleading_claims_flagged": total_misleading,
        })

    leaderboard.sort(key=lambda b: (-b["transparency_score"], b["misleading_claims_flagged"]))
    for rank, row in enumerate(leaderboard, start=1):
        row["rank"] = rank

    return {
        "methodology": "Ranked strictly on label completeness, percentage/ingredient disclosure, claim truthfulness, certifications, and regulatory compliance — NOT subjective healthiness.",
        "jurisdiction": jurisdiction.upper(),
        "brands_ranked": len(leaderboard),
        "leaderboard": leaderboard,
    }


def compute_research_analytics(products: Optional[List[ProductRecord]] = None) -> Dict[str, Any]:
    """Research & Analytics Dashboard summarizing additive prevalence, NOVA distribution, and nutrition trends."""
    catalog = products if products is not None else list_all_products()
    additive_counts: Dict[str, int] = {}
    category_counts: Dict[str, int] = {}
    nova_dist: Dict[str, int] = {"1": 0, "2": 0, "3": 0, "4": 0}
    sugar_vals: List[float] = []
    sodium_vals: List[float] = []

    for prod in catalog:
        category_counts[prod.category] = category_counts.get(prod.category, 0) + 1
        parsed = parse_and_normalize_ingredients(prod.ingredients_raw)

        for p in parsed:
            if p.entry and (p.entry.e_number or p.entry.nova_marker == 4):
                additive_counts[p.entry.canonical_name] = additive_counts.get(p.entry.canonical_name, 0) + 1

        if prod.category == "food":
            nova = classify_nova_processing(prod.ingredients_raw, parsed)
            nova_dist[str(nova["nova_group"])] += 1
            if prod.nutrition:
                sugar_vals.append(prod.nutrition.total_sugar_g)
                sodium_vals.append(prod.nutrition.sodium_mg)

    top_additives = sorted(additive_counts.items(), key=lambda kv: kv[1], reverse=True)[:10]

    return {
        "products_analyzed": len(catalog),
        "category_distribution": category_counts,
        "nova_distribution": nova_dist,
        "top_additives_prevalence": [{"ingredient": k, "product_count": v} for k, v in top_additives],
        "food_nutrition_averages": {
            "avg_sugar_g_per_100g": round(sum(sugar_vals) / max(1, len(sugar_vals)), 1) if sugar_vals else None,
            "avg_sodium_mg_per_100g": round(sum(sodium_vals) / max(1, len(sodium_vals)), 1) if sodium_vals else None,
        },
    }
