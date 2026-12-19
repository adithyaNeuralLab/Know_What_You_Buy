#!/usr/bin/env python3
"""Fetch real open-source benchmark datasets from Open Food Facts, Open Beauty Facts,
Open Products Facts, and OpenAlex for accuracy evaluation of Know What You Buy.

Saves a reproducible snapshot into `benchmarks/open_source_dataset.json` so CI and
local tests can measure accuracy deterministically without live network dependency.
"""
from __future__ import annotations

import json
import time
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path
from typing import Any, Dict, List

ROOT = Path(__file__).resolve().parents[1]
OUT_PATH = ROOT / "benchmarks" / "open_source_dataset.json"
HEADERS = {"User-Agent": "KnowWhatYouBuy-Benchmark/2.0 (https://github.com/adithyaNeuralLab/Know_What_You_Buy)"}


def _get_json(url: str, timeout: float = 15.0) -> Dict[str, Any]:
    req = urllib.request.Request(url, headers=HEADERS)
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return json.loads(resp.read().decode("utf-8"))


def fetch_open_food_facts(limit: int = 45) -> List[Dict[str, Any]]:
    """Fetch diverse real packaged food products (India + International) with ground-truth NOVA, Nutri-Score, and allergens."""
    products: List[Dict[str, Any]] = []
    seen = set()
    queries = [
        "https://world.openfoodfacts.org/cgi/search.pl?action=process&tagtype_0=countries&tag_contains_0=contains&tag_0=india&page_size=35&json=1",
        "https://world.openfoodfacts.org/cgi/search.pl?action=process&sort_by=unique_scans_n&page_size=40&json=1",
    ]
    for url in queries:
        try:
            data = _get_json(url, timeout=20.0)
        except Exception as exc:
            print(f"[WARN] OFF query failed: {exc}")
            continue
        for p in data.get("products", []):
            code = str(p.get("code") or "").strip()
            ing = (p.get("ingredients_text_en") or p.get("ingredients_text") or "").strip()
            name = (p.get("product_name") or "").strip()
            if not code or code in seen or len(ing) < 12 or not name:
                continue
            nutr = p.get("nutriments") or {}
            nova = p.get("nova_group")
            nutriscore = p.get("nutriscore_grade")
            # Keep records that have at least NOVA or Nutri-Score ground truth for rigorous evaluation
            if nova is None and not nutriscore:
                continue
            seen.add(code)
            products.append({
                "source": "open_food_facts",
                "category": "food",
                "barcode": code,
                "name": name,
                "brand": (p.get("brands") or "Unknown").split(",")[0].strip(),
                "countries": p.get("countries_tags") or [],
                "ingredients_text": ing,
                "ground_truth_nova": int(nova) if str(nova).isdigit() else None,
                "ground_truth_nutriscore": str(nutriscore).lower() if nutriscore in ("a", "b", "c", "d", "e") else None,
                "ground_truth_allergens": [
                    a.split(":")[-1].lower() for a in (p.get("allergens_tags") or [])
                ],
                "ground_truth_additives": [
                    a.split(":")[-1].upper() for a in (p.get("additives_tags") or [])
                ],
                "nutrition_100g": {
                    "energy_kcal": float(nutr.get("energy-kcal_100g") or 0),
                    "total_sugar_g": float(nutr.get("sugars_100g") or 0),
                    "added_sugar_g": float(nutr.get("sugars_100g") or 0),
                    "sodium_mg": round(float(nutr.get("sodium_100g") or 0) * 1000.0, 2),
                    "saturated_fat_g": float(nutr.get("saturated-fat_100g") or 0),
                    "trans_fat_g": float(nutr.get("trans-fat_100g") or 0),
                    "fiber_g": float(nutr.get("fiber_100g") or 0),
                    "protein_g": float(nutr.get("proteins_100g") or 0),
                },
            })
            if len(products) >= limit:
                return products
    return products


def fetch_open_beauty_facts(limit: int = 15) -> List[Dict[str, Any]]:
    """Fetch real cosmetic / INCI products from Open Beauty Facts."""
    products: List[Dict[str, Any]] = []
    seen = set()
    url = "https://world.openbeautyfacts.org/cgi/search.pl?action=process&sort_by=unique_scans_n&page_size=40&json=1"
    try:
        data = _get_json(url, timeout=20.0)
        for p in data.get("products", []):
            code = str(p.get("code") or "").strip()
            ing = (p.get("ingredients_text_en") or p.get("ingredients_text") or "").strip()
            name = (p.get("product_name") or "").strip()
            if not code or code in seen or len(ing) < 15 or not name:
                continue
            seen.add(code)
            products.append({
                "source": "open_beauty_facts",
                "category": "cosmetics",
                "barcode": code,
                "name": name,
                "brand": (p.get("brands") or "Unknown").split(",")[0].strip(),
                "ingredients_text": ing,
                "ground_truth_allergens": [
                    a.split(":")[-1].lower() for a in (p.get("allergens_tags") or [])
                ],
            })
            if len(products) >= limit:
                break
    except Exception as exc:
        print(f"[WARN] OBF query failed: {exc}")
    return products


def fetch_open_products_facts(limit: int = 10) -> List[Dict[str, Any]]:
    """Fetch real household / general products from Open Products Facts."""
    products: List[Dict[str, Any]] = []
    seen = set()
    url = "https://world.openproductsfacts.org/cgi/search.pl?action=process&sort_by=unique_scans_n&page_size=40&json=1"
    try:
        data = _get_json(url, timeout=20.0)
        for p in data.get("products", []):
            code = str(p.get("code") or "").strip()
            ing = (p.get("ingredients_text_en") or p.get("ingredients_text") or "").strip()
            name = (p.get("product_name") or "").strip()
            if not code or code in seen or len(ing) < 10 or not name:
                continue
            seen.add(code)
            products.append({
                "source": "open_products_facts",
                "category": "household",
                "barcode": code,
                "name": name,
                "brand": (p.get("brands") or "Unknown").split(",")[0].strip(),
                "ingredients_text": ing,
            })
            if len(products) >= limit:
                break
    except Exception as exc:
        print(f"[WARN] OPF query failed: {exc}")
    return products


def fetch_openalex_literature(terms: List[str]) -> Dict[str, List[Dict[str, Any]]]:
    """Fetch real peer-reviewed paper metadata from OpenAlex open scholarly API."""
    lit: Dict[str, List[Dict[str, Any]]] = {}
    for term in terms:
        q = urllib.parse.quote(f"{term} safety toxicity human")
        url = f"https://api.openalex.org/works?search={q}&per-page=3&sort=cited_by_count:desc"
        try:
            data = _get_json(url, timeout=15.0)
            papers = []
            for w in data.get("results", [])[:3]:
                papers.append({
                    "source": "OpenAlex",
                    "id": w.get("id"),
                    "doi": w.get("doi"),
                    "title": w.get("display_name"),
                    "year": w.get("publication_year"),
                    "cited_by_count": w.get("cited_by_count", 0),
                    "type": w.get("type", "article"),
                })
            lit[term] = papers
            time.sleep(0.15)
        except Exception as exc:
            print(f"[WARN] OpenAlex failed for {term}: {exc}")
            lit[term] = []
    return lit


def main() -> None:
    print("Fetching Open Food Facts...")
    foods = fetch_open_food_facts(limit=45)
    print(f"  -> fetched {len(foods)} food products")

    print("Fetching Open Beauty Facts...")
    cosmetics = fetch_open_beauty_facts(limit=15)
    print(f"  -> fetched {len(cosmetics)} cosmetic products")

    print("Fetching Open Products Facts...")
    household = fetch_open_products_facts(limit=10)
    print(f"  -> fetched {len(household)} household products")

    print("Fetching OpenAlex peer-reviewed literature metadata...")
    literature = fetch_openalex_literature([
        "aspartame", "sodium benzoate", "retinol", "titanium dioxide", "palm oil", "sodium lauryl sulfate"
    ])
    print(f"  -> fetched literature for {len(literature)} ingredients")

    payload = {
        "fetched_at_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "sources": [
            "Open Food Facts (ODbL)",
            "Open Beauty Facts (ODbL)",
            "Open Products Facts (ODbL)",
            "OpenAlex Scholarly Graph (CC0)",
        ],
        "counts": {
            "food": len(foods),
            "cosmetics": len(cosmetics),
            "household": len(household),
            "total_products": len(foods) + len(cosmetics) + len(household),
        },
        "products": foods + cosmetics + household,
        "literature": literature,
    }
    OUT_PATH.parent.mkdir(parents=True, exist_ok=True)
    OUT_PATH.write_text(json.dumps(payload, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"Saved benchmark dataset to {OUT_PATH}")


if __name__ == "__main__":
    main()
