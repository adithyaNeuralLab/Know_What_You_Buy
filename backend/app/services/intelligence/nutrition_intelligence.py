"""Intelligent Nutrition Intelligence Module.

Extracts full macro & micronutrient panels from label text or structured inputs
and benchmarks them against WHO, ICMR-NIN (Indian RDA), and FSSAI daily limits.
"""
from __future__ import annotations

import re
from typing import Any, Dict, List, Optional

from app.models.schemas import NutritionFacts

# Reference Adult Daily Values (2,000 kcal benchmark)
REFERENCE_STANDARDS: Dict[str, Dict[str, Dict[str, Any]]] = {
    "WHO": {
        "energy_kcal": {"limit": 2000.0, "unit": "kcal", "direction": "target"},
        "added_sugar_g": {"limit": 25.0, "unit": "g", "direction": "max", "note": "WHO conditional ideal <5% energy (max 50g)"},
        "total_sugar_g": {"limit": 50.0, "unit": "g", "direction": "max"},
        "sodium_mg": {"limit": 2000.0, "unit": "mg", "direction": "max"},
        "saturated_fat_g": {"limit": 20.0, "unit": "g", "direction": "max"},
        "trans_fat_g": {"limit": 2.0, "unit": "g", "direction": "max", "note": "WHO REPLACE <1% energy (~0g industrial trans fat)"},
        "fiber_g": {"limit": 25.0, "unit": "g", "direction": "min"},
        "protein_g": {"limit": 50.0, "unit": "g", "direction": "min"},
        "cholesterol_mg": {"limit": 300.0, "unit": "mg", "direction": "max"},
    },
    "ICMR_NIN": {
        "energy_kcal": {"limit": 2110.0, "unit": "kcal", "direction": "target", "note": "ICMR-NIN 2020 Sedentary Indian Adult Reference"},
        "protein_g": {"limit": 54.0, "unit": "g", "direction": "min", "note": "ICMR-NIN RDA ~0.83g/kg"},
        "carbohydrates_g": {"limit": 130.0, "unit": "g", "direction": "min"},
        "total_fat_g": {"limit": 60.0, "unit": "g", "direction": "max"},
        "saturated_fat_g": {"limit": 20.0, "unit": "g", "direction": "max"},
        "added_sugar_g": {"limit": 25.0, "unit": "g", "direction": "max", "note": "ICMR-NIN 2024 Dietary Guidelines for Indians"},
        "sodium_mg": {"limit": 2000.0, "unit": "mg", "direction": "max", "note": "<5g salt/day"},
        "fiber_g": {"limit": 30.0, "unit": "g", "direction": "min"},
        "calcium_mg": {"limit": 1000.0, "unit": "mg", "direction": "min"},
        "iron_mg": {"limit": 19.0, "unit": "mg", "direction": "min"},
        "vitamin_c_mg": {"limit": 80.0, "unit": "mg", "direction": "min"},
        "vitamin_d_mcg": {"limit": 15.0, "unit": "mcg", "direction": "min"},
        "vitamin_b12_mcg": {"limit": 2.2, "unit": "mcg", "direction": "min"},
    },
    "FSSAI": {
        "energy_kcal": {"limit": 2000.0, "unit": "kcal", "direction": "target"},
        "total_fat_g": {"limit": 67.0, "unit": "g", "direction": "max"},
        "saturated_fat_g": {"limit": 22.0, "unit": "g", "direction": "max"},
        "trans_fat_g": {"limit": 2.0, "unit": "g", "direction": "max"},
        "added_sugar_g": {"limit": 50.0, "unit": "g", "direction": "max"},
        "sodium_mg": {"limit": 2000.0, "unit": "mg", "direction": "max"},
    },
}

NUTRITION_PATTERNS = {
    "energy_kcal": r"(?:energy|calories)\s*[:\-]?\s*(\d+(?:\.\d+)?)\s*(?:kcal|cal)",
    "protein_g": r"protein\s*[:\-]?\s*(\d+(?:\.\d+)?)\s*g",
    "carbohydrates_g": r"(?:total\s*)?carbohydrates?\s*[:\-]?\s*(\d+(?:\.\d+)?)\s*g",
    "total_fat_g": r"total\s*fat\s*[:\-]?\s*(\d+(?:\.\d+)?)\s*g",
    "saturated_fat_g": r"saturated\s*fat\s*[:\-]?\s*(\d+(?:\.\d+)?)\s*g",
    "trans_fat_g": r"trans\s*fat\s*[:\-]?\s*(\d+(?:\.\d+)?)\s*g",
    "total_sugar_g": r"(?:total\s*)?sugars?\s*[:\-]?\s*(\d+(?:\.\d+)?)\s*g",
    "added_sugar_g": r"added\s*sugars?\s*[:\-]?\s*(\d+(?:\.\d+)?)\s*g",
    "sodium_mg": r"sodium\s*[:\-]?\s*(\d+(?:\.\d+)?)\s*mg",
    "cholesterol_mg": r"cholesterol\s*[:\-]?\s*(\d+(?:\.\d+)?)\s*mg",
    "fiber_g": r"(?:dietary\s*)?fib(?:er|re)\s*[:\-]?\s*(\d+(?:\.\d+)?)\s*g",
    "calcium_mg": r"calcium\s*[:\-]?\s*(\d+(?:\.\d+)?)\s*mg",
    "iron_mg": r"iron\s*[:\-]?\s*(\d+(?:\.\d+)?)\s*mg",
    "vitamin_c_mg": r"vitamin\s*c\s*[:\-]?\s*(\d+(?:\.\d+)?)\s*mg",
    "vitamin_d_mcg": r"vitamin\s*d\s*[:\-]?\s*(\d+(?:\.\d+)?)\s*(?:mcg|µg|ug)",
    "vitamin_b12_mcg": r"vitamin\s*b12\s*[:\-]?\s*(\d+(?:\.\d+)?)\s*(?:mcg|µg|ug)",
}


def extract_nutrition_from_text(label_text: str) -> Dict[str, float]:
    """Parse nutrition panel numbers from raw OCR / label text."""
    extracted: Dict[str, float] = {}
    for key, pat in NUTRITION_PATTERNS.items():
        m = re.search(pat, label_text, flags=re.IGNORECASE)
        if m:
            extracted[key] = float(m.group(1))
    return extracted


def analyze_nutrition_intelligence(
    nutrition: Optional[NutritionFacts] = None,
    raw_label_text: Optional[str] = None,
    extra_micronutrients: Optional[Dict[str, float]] = None,
    serving_grams: float = 100.0,
) -> Dict[str, Any]:
    """Compare extracted/structured nutrition metrics against WHO, ICMR-NIN, and FSSAI guidelines."""
    values: Dict[str, float] = {}
    if raw_label_text:
        values.update(extract_nutrition_from_text(raw_label_text))
    if nutrition:
        values.update({
            "energy_kcal": nutrition.energy_kcal,
            "protein_g": nutrition.protein_g,
            "total_sugar_g": nutrition.total_sugar_g,
            "added_sugar_g": nutrition.added_sugar_g,
            "sodium_mg": nutrition.sodium_mg,
            "saturated_fat_g": nutrition.saturated_fat_g,
            "trans_fat_g": nutrition.trans_fat_g,
            "fiber_g": nutrition.fiber_g,
        })
    if extra_micronutrients:
        values.update(extra_micronutrients)

    scale = serving_grams / 100.0
    scaled_values = {k: round(v * scale, 2) for k, v in values.items()}

    comparisons: Dict[str, List[Dict[str, Any]]] = {}
    highlights: List[str] = []

    for authority, rules in REFERENCE_STANDARDS.items():
        rows = []
        for nutrient, meta in rules.items():
            if nutrient not in scaled_values:
                continue
            val = scaled_values[nutrient]
            limit = meta["limit"]
            pct = round((val / limit) * 100.0, 1) if limit > 0 else 0.0
            status = "normal"
            if meta["direction"] == "max":
                if pct >= 30.0:
                    status = "high_concern"
                elif pct >= 15.0:
                    status = "moderate"
                else:
                    status = "low_good"
            elif meta["direction"] == "min":
                status = "beneficial_high" if pct >= 20.0 else "modest"
            rows.append({
                "nutrient": nutrient,
                "value": val,
                "unit": meta["unit"],
                "daily_reference": limit,
                "pct_daily_value": pct,
                "status": status,
                "note": meta.get("note", ""),
            })
        comparisons[authority] = rows

    # Generate concise WHO/ICMR-NIN highlights
    if scaled_values.get("added_sugar_g", 0) >= 12.5:
        highlights.append(
            f"Added sugar ({scaled_values['added_sugar_g']}g) uses {round(scaled_values['added_sugar_g']/25*100)}% of the WHO/ICMR-NIN 25g ideal daily cap."
        )
    if scaled_values.get("sodium_mg", 0) >= 400:
        highlights.append(
            f"Sodium ({scaled_values['sodium_mg']}mg) uses {round(scaled_values['sodium_mg']/2000*100)}% of the WHO/FSSAI 2,000mg daily limit."
        )
    if scaled_values.get("fiber_g", 0) >= 6.0:
        highlights.append(
            f"Good fiber contribution ({scaled_values['fiber_g']}g, {round(scaled_values['fiber_g']/30*100)}% of ICMR-NIN 30g target)."
        )

    return {
        "serving_grams": serving_grams,
        "nutrients_per_serving": scaled_values,
        "authority_comparisons": comparisons,
        "highlights": highlights,
        "standards_referenced": ["WHO Dietary Guidelines", "ICMR-NIN 2020/2024 RDA (India)", "FSSAI Labelling Standards"],
    }
