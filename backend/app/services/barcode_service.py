"""Barcode validation (EAN-8, EAN-13, UPC-A) and Open Facts multi-database lookup."""
from __future__ import annotations

import json
import time
import urllib.error
import urllib.request
from typing import Any, Dict, Optional, Tuple

from app.data.products_catalog import find_product_by_barcode
from app.models.schemas import NutritionFacts, ProductRecord

OPEN_FACTS_ENDPOINTS = [
    ("open_food_facts", "food", "https://world.openfoodfacts.org/api/v2/product/{barcode}.json"),
    ("open_beauty_facts", "cosmetics", "https://world.openbeautyfacts.org/api/v2/product/{barcode}.json"),
    ("open_products_facts", "household", "https://world.openproductsfacts.org/api/v2/product/{barcode}.json"),
]


def validate_gtin_checksum(barcode: str) -> Tuple[bool, str]:
    """Validate EAN-8, UPC-A (12), EAN-13 (13), or GTIN-14 check digit."""
    digits = "".join(ch for ch in barcode if ch.isdigit())
    if len(digits) not in (8, 12, 13, 14):
        return False, f"Unsupported barcode length ({len(digits)}). Expected EAN-8, UPC-A (12), EAN-13, or GTIN-14."

    nums = [int(d) for d in digits]
    check_digit = nums[-1]
    body = nums[:-1]

    # Standard GS1 modulo-10 weighting from rightmost body digit (alternating 3, 1)
    total = 0
    for idx, val in enumerate(reversed(body)):
        weight = 3 if idx % 2 == 0 else 1
        total += val * weight
    expected = (10 - (total % 10)) % 10

    fmt_map = {8: "EAN-8", 12: "UPC-A", 13: "EAN-13", 14: "GTIN-14"}
    fmt = fmt_map[len(digits)]
    if expected != check_digit:
        return False, f"Invalid {fmt} checksum (expected check digit {expected}, got {check_digit})."
    return True, fmt


def _fetch_open_facts(barcode: str, timeout_s: float = 2.0) -> Optional[ProductRecord]:
    """Query Open Food Facts, Open Beauty Facts, and Open Products Facts within SLA budget."""
    headers = {"User-Agent": "KnowWhatYouBuy/1.0 (+https://github.com/adithyaNeuralLab/Know_What_You_Buy)"}
    for source_name, category, template in OPEN_FACTS_ENDPOINTS:
        url = template.format(barcode=barcode)
        req = urllib.request.Request(url, headers=headers)
        try:
            with urllib.request.urlopen(req, timeout=timeout_s) as resp:
                if resp.status != 200:
                    continue
                payload = json.loads(resp.read().decode("utf-8"))
                if payload.get("status") != 1 or not payload.get("product"):
                    continue
                prod = payload["product"]
                ingredients = (
                    prod.get("ingredients_text_en")
                    or prod.get("ingredients_text")
                    or ""
                )
                nutr = prod.get("nutriments") or {}
                nutrition = None
                if category == "food" and nutr:
                    nutrition = NutritionFacts(
                        energy_kcal=float(nutr.get("energy-kcal_100g", 0) or 0),
                        total_sugar_g=float(nutr.get("sugars_100g", 0) or 0),
                        added_sugar_g=float(nutr.get("sugars_100g", 0) or 0),
                        sodium_mg=float(nutr.get("sodium_100g", 0) or 0) * 1000.0,
                        saturated_fat_g=float(nutr.get("saturated-fat_100g", 0) or 0),
                        trans_fat_g=float(nutr.get("trans-fat_100g", 0) or 0),
                        fiber_g=float(nutr.get("fiber_100g", 0) or 0),
                        protein_g=float(nutr.get("proteins_100g", 0) or 0),
                    )
                return ProductRecord(
                    product_id=f"{source_name}_{barcode}",
                    barcode=barcode,
                    name=prod.get("product_name") or f"Product {barcode}",
                    brand=prod.get("brands") or "Unknown Brand",
                    category=category,
                    sub_category=(prod.get("categories_tags") or ["general"])[0].replace("en:", ""),
                    ingredients_raw=ingredients,
                    nutrition=nutrition,
                    source=source_name,
                    image_url=prod.get("image_front_url"),
                )
        except (urllib.error.URLError, TimeoutError, ValueError, OSError):
            continue
    return None


def lookup_barcode(barcode: str, allow_live_remote: bool = False) -> Dict[str, Any]:
    """Resolve a barcode against local offline cache first, then optional Open Facts APIs."""
    start = time.perf_counter()
    cleaned = "".join(ch for ch in barcode if ch.isdigit())
    valid_checksum, format_or_err = validate_gtin_checksum(cleaned)

    # Always check local verified/offline cache first (<5ms)
    product = find_product_by_barcode(cleaned)
    cache_hit = product is not None

    if product is None and allow_live_remote and valid_checksum:
        product = _fetch_open_facts(cleaned, timeout_s=1.8)

    elapsed_ms = round((time.perf_counter() - start) * 1000.0, 2)
    return {
        "barcode": cleaned,
        "checksum_valid": valid_checksum,
        "format": format_or_err if valid_checksum else "unknown",
        "checksum_note": None if valid_checksum else format_or_err,
        "found": product is not None,
        "cache_hit": cache_hit,
        "latency_ms": elapsed_ms,
        "sla_target_ms": 3000,
        "fallback_action": None if product else "prompt_label_photo_ocr_and_crowdsource",
        "product": product,
    }
