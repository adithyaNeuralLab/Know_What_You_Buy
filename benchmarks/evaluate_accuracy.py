#!/usr/bin/env python3
"""Benchmark & Accuracy Evaluator for Know What You Buy on Real Open-Source Data.

Evaluates:
1. Ingredient Normalization Coverage across real Open Food/Beauty/Products Facts labels
2. Allergen Detection Recall & Precision against Open Food Facts `allergens_tags`
3. NOVA Processing Group Exact & Within-1 Accuracy against Open Food Facts `nova_group`
4. Nutri-Score Grade Concordance (Spearman rank correlation & direction alignment) against Open Food Facts `nutriscore_grade`
5. OCR Noise-Injection Recovery Accuracy (synthetic realistic OCR corruptions on real labels)
6. Latency (mean & p95 ms per product)
"""
from __future__ import annotations

import json
import math
import random
import sys
import time
from pathlib import Path
from typing import Any, Dict, List, Tuple

ROOT = Path(__file__).resolve().parents[1]
BACKEND_DIR = ROOT / "backend"
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app.models.schemas import NutritionFacts, ProductRecord
from app.services.normalization_engine import parse_and_normalize_ingredients
from app.services.ocr_pipeline import run_ocr_pipeline
from app.services.risk_engine import analyze_product_risks
from app.services.scoring_engine import compute_health_score

DATASET_PATH = ROOT / "benchmarks" / "open_source_dataset.json"

ALLERGEN_CANONICAL_MAP = {
    "gluten": "wheat",
    "wheat": "wheat",
    "milk": "milk",
    "lactose": "milk",
    "soybeans": "soy",
    "soy": "soy",
    "soya": "soy",
    "peanuts": "peanut",
    "peanut": "peanut",
    "nuts": "tree_nut",
    "tree-nuts": "tree_nut",
    "eggs": "egg",
    "egg": "egg",
    "fish": "fish",
    "crustaceans": "shellfish",
    "sesame-seeds": "sesame",
    "sesame": "sesame",
    "sulphur-dioxide-and-sulphites": "sulfites",
    "mustard": "mustard",
}

GRADE_TO_NUM = {"a": 5, "b": 4, "c": 3, "d": 2, "e": 1}


def _spearman_rank(xs: List[float], ys: List[float]) -> float:
    n = len(xs)
    if n < 3:
        return 0.0

    def _ranks(vals: List[float]) -> List[float]:
        indexed = sorted(enumerate(vals), key=lambda t: t[1])
        ranks = [0.0] * n
        i = 0
        while i < n:
            j = i
            while j + 1 < n and indexed[j + 1][1] == indexed[i][1]:
                j += 1
            avg_rank = (i + j) / 2.0 + 1.0
            for k in range(i, j + 1):
                ranks[indexed[k][0]] = avg_rank
            i = j + 1
        return ranks

    rx = _ranks(xs)
    ry = _ranks(ys)
    mx = sum(rx) / n
    my = sum(ry) / n
    num = sum((a - mx) * (b - my) for a, b in zip(rx, ry))
    den_x = math.sqrt(sum((a - mx) ** 2 for a in rx))
    den_y = math.sqrt(sum((b - my) ** 2 for b in ry))
    if den_x == 0 or den_y == 0:
        return 0.0
    return num / (den_x * den_y)


def _inject_ocr_noise(text: str, seed: int = 42) -> str:
    """Simulate realistic phone-camera OCR noise (0/o, l/1, hyphen wraps, nutrition tail)."""
    rng = random.Random(seed)
    noisy = text.replace("Sodium Benzoate", "S0dium Benz0ate")
    noisy = noisy.replace("Maltodextrin", "Malt0dextrin")
    noisy = noisy.replace("E211", "E2ll")
    if len(noisy) > 30 and rng.random() > 0.3:
        noisy = f"FRESH PACK!\nIngredients: {noisy}\nNutrition Facts per 100g: Energy 380 kcal. Best before 9 months."
    else:
        noisy = f"Ingredients: {noisy}"
    return noisy


def evaluate_dataset(dataset_path: Path = DATASET_PATH) -> Dict[str, Any]:
    data = json.loads(dataset_path.read_text(encoding="utf-8"))
    products = data.get("products", [])

    total_tokens = 0
    matched_tokens = 0
    unmapped_freq: Dict[str, int] = {}

    allergen_tp = 0
    allergen_fn = 0
    allergen_fp = 0

    nova_total = 0
    nova_exact = 0
    nova_within_1 = 0
    nova_confusion: Dict[str, int] = {}

    nutri_gt_nums: List[float] = []
    nutri_pred_scores: List[float] = []
    nutri_grade_within_1 = 0

    ocr_recovered_ratio_sum = 0.0
    ocr_tested = 0

    latencies_ms: List[float] = []

    for idx, item in enumerate(products):
        t0 = time.perf_counter()
        nutr_raw = item.get("nutrition_100g")
        nutrition = NutritionFacts(**nutr_raw) if nutr_raw else None
        rec = ProductRecord(
            product_id=f"bench_{idx}",
            barcode=item["barcode"],
            name=item["name"],
            brand=item.get("brand", "Unknown"),
            category=item.get("category", "food"),
            sub_category="general",
            ingredients_raw=item.get("ingredients_text", ""),
            nutrition=nutrition,
            source=item.get("source", "open_source"),
        )

        parsed = parse_and_normalize_ingredients(rec.ingredients_raw)
        risk_flags, allergens_pred = analyze_product_risks(rec, parsed, jurisdiction="EU")
        score_info = compute_health_score(rec, parsed, risk_flags)
        latencies_ms.append((time.perf_counter() - t0) * 1000.0)

        # 1. Normalization coverage
        for p in parsed:
            total_tokens += 1
            if p.entry is not None:
                matched_tokens += 1
            else:
                key = p.normalized_name.lower().strip()
                if len(key) >= 3:
                    unmapped_freq[key] = unmapped_freq.get(key, 0) + 1

        # 2. Allergen evaluation (when ground truth exists)
        gt_allergens_raw = item.get("ground_truth_allergens") or []
        gt_allergens = {ALLERGEN_CANONICAL_MAP[a] for a in gt_allergens_raw if a in ALLERGEN_CANONICAL_MAP}
        pred_allergens = {ALLERGEN_CANONICAL_MAP.get(a, a) for a in allergens_pred}
        if gt_allergens:
            tp = len(gt_allergens & pred_allergens)
            fn = len(gt_allergens - pred_allergens)
            fp = len(pred_allergens - gt_allergens)
            allergen_tp += tp
            allergen_fn += fn
            allergen_fp += fp

        # 3. NOVA classification accuracy (for food products with ground truth)
        gt_nova = item.get("ground_truth_nova")
        pred_nova = score_info.get("nova_group")
        if gt_nova is not None and pred_nova is not None:
            nova_total += 1
            if pred_nova == gt_nova:
                nova_exact += 1
            if abs(pred_nova - gt_nova) <= 1:
                nova_within_1 += 1
            pair = f"gt{gt_nova}->pred{pred_nova}"
            nova_confusion[pair] = nova_confusion.get(pair, 0) + 1

        # 4. Nutri-Score concordance
        gt_ns = item.get("ground_truth_nutriscore")
        if gt_ns in GRADE_TO_NUM and rec.category == "food":
            gt_num = float(GRADE_TO_NUM[gt_ns])
            pred_letter = score_info["letter_grade"].lower()
            pred_num = float(GRADE_TO_NUM.get(pred_letter, 3))
            nutri_gt_nums.append(gt_num)
            nutri_pred_scores.append(float(score_info["score"]))
            if abs(gt_num - pred_num) <= 1:
                nutri_grade_within_1 += 1

        # 5. OCR noise recovery check on subset
        if idx < 25 and rec.ingredients_raw:
            noisy = _inject_ocr_noise(rec.ingredients_raw, seed=idx)
            ocr_out = run_ocr_pipeline(noisy)
            ocr_parsed = parse_and_normalize_ingredients(ocr_out["repaired_ingredients_text"])
            clean_ids = {p.canonical_id for p in parsed if p.canonical_id}
            ocr_ids = {p.canonical_id for p in ocr_parsed if p.canonical_id}
            if clean_ids:
                ocr_recovered_ratio_sum += len(clean_ids & ocr_ids) / len(clean_ids)
                ocr_tested += 1

    latencies_sorted = sorted(latencies_ms)
    p95_ms = latencies_sorted[int(len(latencies_sorted) * 0.95)] if latencies_sorted else 0.0
    mean_ms = sum(latencies_ms) / max(1, len(latencies_ms))

    allergen_recall = allergen_tp / max(1, allergen_tp + allergen_fn)
    allergen_precision = allergen_tp / max(1, allergen_tp + allergen_fp)
    allergen_f1 = (
        2 * allergen_precision * allergen_recall / max(1e-9, allergen_precision + allergen_recall)
    )

    spearman = _spearman_rank(nutri_gt_nums, nutri_pred_scores)
    top_unmapped = sorted(unmapped_freq.items(), key=lambda kv: kv[1], reverse=True)[:25]

    return {
        "products_evaluated": len(products),
        "normalization": {
            "total_ingredient_tokens": total_tokens,
            "matched_tokens": matched_tokens,
            "coverage_pct": round((matched_tokens / max(1, total_tokens)) * 100.0, 2),
            "top_unmapped_tokens": top_unmapped,
        },
        "allergen_detection": {
            "tp": allergen_tp,
            "fn": allergen_fn,
            "fp": allergen_fp,
            "recall_pct": round(allergen_recall * 100.0, 2),
            "precision_pct": round(allergen_precision * 100.0, 2),
            "f1_pct": round(allergen_f1 * 100.0, 2),
        },
        "nova_classification": {
            "evaluated": nova_total,
            "exact_accuracy_pct": round((nova_exact / max(1, nova_total)) * 100.0, 2),
            "within_1_accuracy_pct": round((nova_within_1 / max(1, nova_total)) * 100.0, 2),
            "confusion": nova_confusion,
        },
        "nutriscore_concordance": {
            "evaluated": len(nutri_gt_nums),
            "spearman_rho": round(spearman, 3),
            "grade_within_1_pct": round((nutri_grade_within_1 / max(1, len(nutri_gt_nums))) * 100.0, 2),
        },
        "ocr_recovery": {
            "evaluated": ocr_tested,
            "canonical_recovery_pct": round((ocr_recovered_ratio_sum / max(1, ocr_tested)) * 100.0, 2),
        },
        "performance": {
            "mean_latency_ms": round(mean_ms, 2),
            "p95_latency_ms": round(p95_ms, 2),
        },
    }


if __name__ == "__main__":
    report = evaluate_dataset()
    print(json.dumps(report, indent=2))
