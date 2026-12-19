"""Regulatory change alerts and official agency Recall & Safety Notice feed."""
from __future__ import annotations

from typing import Any, Dict, List

RECALLS_AND_SAFETY_FEED: List[Dict[str, Any]] = [
    {
        "notice_id": "rec_fssai_2026_041",
        "agency": "FSSAI (India)",
        "jurisdiction": "IN",
        "type": "recall",
        "date": "2026-11-28",
        "severity": "high",
        "title": "Undeclared Peanut & Sesame Allergen in Imported Spice Mix Batches",
        "affected_categories": ["food", "spices"],
        "summary": "Voluntary recall issued for select batches lacking mandatory peanut and sesame allergen declarations under FSSAI Labelling Regulations.",
        "action_advice": "Consumers with peanut or sesame allergies should not consume affected lots and return to point of purchase.",
        "source_url": "https://www.fssai.gov.in/",
    },
    {
        "notice_id": "reg_eu_2024_996",
        "agency": "European Commission / SCCS",
        "jurisdiction": "EU",
        "type": "regulatory_change",
        "date": "2026-11-01",
        "severity": "moderate",
        "title": "EU Retinol Concentration Caps Fully Enforced (0.3% Face / 0.05% Body)",
        "affected_ingredients": ["ing_retinol"],
        "affected_categories": ["cosmetics"],
        "summary": "Regulation (EU) 2024/996 restricts cosmetic Vitamin A (Retinol, Retinyl Acetate, Retinyl Palmitate) to prevent excess cumulative Vitamin A intake.",
        "action_advice": "Check leave-on serums and body lotions on your cosmetic shelf; avoid high-strength retinoids during pregnancy.",
        "source_url": "https://ec.europa.eu/growth/tools-databases/cosing/",
    },
    {
        "notice_id": "rec_fda_2026_112",
        "agency": "U.S. FDA",
        "jurisdiction": "US",
        "type": "safety_notice",
        "date": "2026-10-19",
        "severity": "high",
        "title": "FDA Advisory on Undeclared Industrial Trans Fat in Unregulated Bakery Shortenings",
        "affected_ingredients": ["ing_partially_hydrogenated_oil"],
        "affected_categories": ["food"],
        "summary": "Imported bakery products found containing partially hydrogenated vegetable oil despite '0g trans fat' front-of-pack claim.",
        "action_advice": "Inspect ingredient lists for 'partially hydrogenated oil' regardless of front-of-pack nutrition rounding.",
        "source_url": "https://www.fda.gov/safety/recalls-market-withdrawals-safety-alerts",
    },
    {
        "notice_id": "rec_cpsc_2026_088",
        "agency": "U.S. CPSC",
        "jurisdiction": "US",
        "type": "recall",
        "date": "2026-10-04",
        "severity": "critical",
        "title": "Child-Resistant Packaging Failure on Concentrated Sodium Hypochlorite Cleaners",
        "affected_ingredients": ["ing_sodium_hypochlorite"],
        "affected_categories": ["household"],
        "summary": "Defective spray lock poses chemical burn and inhalation hazard to young children in the household.",
        "action_advice": "Store out of reach of children immediately and request replacement safety cap.",
        "source_url": "https://www.cpsc.gov/Recalls",
    },
]


def get_recalls_feed(jurisdiction: str | None = None, category: str | None = None) -> List[Dict[str, Any]]:
    results = RECALLS_AND_SAFETY_FEED
    if jurisdiction and jurisdiction.upper() != "ALL":
        j = jurisdiction.upper()
        results = [r for r in results if r["jurisdiction"] in (j, "GLOBAL")]
    if category and category.lower() != "all":
        c = category.lower()
        results = [r for r in results if c in r.get("affected_categories", [])]
    return results
