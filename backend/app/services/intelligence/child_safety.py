"""Scientifically Grounded Child-Safety Assessment Module.

Evaluates age-specific food, cosmetic, and household safety for infants & children
('0-12m', '1-3y', '4-8y', '9-12y') anchored strictly to AAP, WHO, FSSAI, and
EU SCCS pediatric restrictions without unsupported medical claims.
"""
from __future__ import annotations

from typing import Any, Dict, List

from app.models.schemas import ParsedIngredient, ProductRecord


def assess_child_safety(
    product: ProductRecord,
    parsed_ingredients: List[ParsedIngredient],
    age_band: str = "1-3y",  # 0-12m, 1-3y, 4-8y, 9-12y
) -> Dict[str, Any]:
    """Produce an age-band pediatric safety assessment with authoritative citations."""
    flags: List[Dict[str, str]] = []
    cids = {p.canonical_id for p in parsed_ingredients if p.canonical_id}
    raw_low = product.ingredients_raw.lower()

    # 1. Infant (<12m) honey / botulism & whole-nut choking hazard
    if age_band == "0-12m":
        if "honey" in raw_low or "miel" in raw_low:
            flags.append({
                "severity": "critical",
                "category": "infant_botulism",
                "title": "Unsafe Under 12 Months: Honey",
                "detail": "WHO/AAP prohibit honey for infants under 12 months due to Clostridium botulinum spore risk.",
                "source": "WHO / AAP Infant Feeding Guidelines",
            })
    if age_band in ("0-12m", "1-3y"):
        if any(w in raw_low for w in ("whole peanut", "roasted peanut", "hazelnut", "almond", "popcorn", "whole nut")):
            flags.append({
                "severity": "high",
                "category": "choking_hazard",
                "title": "Pediatric Choking Hazard: Whole/Hard Nuts",
                "detail": "Whole nuts pose a mechanical choking risk for children under 4 years; offer only finely ground or smooth nut butter if non-allergic.",
                "source": "AAP Choking Prevention Guidance",
            })

    # 2. Food sugar, caffeine, synthetic dyes & preservatives
    if product.category == "food":
        if "ing_caffeine" in cids:
            flags.append({
                "severity": "critical",
                "category": "stimulant",
                "title": "Contains Caffeine — Not Recommended for Children",
                "detail": "FSSAI and AAP advise against caffeinated beverages/energy drinks for children and adolescents.",
                "source": "FSSAI / AAP",
            })
        if "ing_tartrazine" in cids:
            flags.append({
                "severity": "moderate",
                "category": "synthetic_dye",
                "title": "Synthetic Azo Dye (Tartrazine / E102)",
                "detail": "EU requires warning label: 'may have an adverse effect on activity and attention in children'.",
                "source": "EU Regulation 1333/2008 (Southampton Six)",
            })
        if "ing_aspartame" in cids:
            flags.append({
                "severity": "high",
                "category": "artificial_sweetener",
                "title": "Contains Aspartame (E951)",
                "detail": "FSSAI mandates 'Not recommended for children' labeling on products containing intense sweeteners.",
                "source": "FSSAI Sweetener Labelling Regulations",
            })
        if product.nutrition:
            sugar_cap = 0.0 if age_band == "0-12m" else (10.0 if age_band == "1-3y" else 15.0)
            if product.nutrition.added_sugar_g > sugar_cap:
                flags.append({
                    "severity": "high",
                    "category": "excess_sugar",
                    "title": f"Excessive Added Sugar for Age {age_band} ({product.nutrition.added_sugar_g:.1f}g/100g)",
                    "detail": "WHO/AAP recommend zero added sugars under age 2 and strictly minimal free sugars in early childhood.",
                    "source": "WHO / AAP / ICMR-NIN",
                })

    # 3. Pediatric cosmetic & household restrictions
    if product.category == "cosmetics":
        if "ing_salicylic_acid" in cids and age_band in ("0-12m", "1-3y"):
            flags.append({
                "severity": "critical",
                "category": "regulatory_pediatric_ban",
                "title": "EU Restricted Under 3 Years: Salicylic Acid",
                "detail": "EU CosIng prohibits salicylic acid in cosmetic products for children under 3 years of age.",
                "source": "EU Regulation 1223/2009 Annex III",
            })
        if "ing_butylparaben" in cids and age_band in ("0-12m", "1-3y"):
            flags.append({
                "severity": "critical",
                "category": "regulatory_pediatric_ban",
                "title": "EU Prohibited in Infant Diaper-Area Leave-Ons: Butylparaben",
                "detail": "Banned in EU leave-on nappy-area cosmetics for children under 3 due to endocrine safety margins.",
                "source": "EU SCCS / REACH",
            })
        if "ing_retinol" in cids:
            flags.append({
                "severity": "high",
                "category": "age_inappropriate_active",
                "title": "Age-Inappropriate Active: Retinol",
                "detail": "Adult anti-aging retinoids irritate thin pediatric skin barriers and are not appropriate for children without dermatologist prescription.",
                "source": "Pediatric Dermatology Consensus / EU 2024/996",
            })
        if "ing_parfum" in cids or "ing_sls" in cids or "ing_methylisothiazolinone" in cids:
            flags.append({
                "severity": "moderate",
                "category": "pediatric_skin_irritant",
                "title": "Potentially Irritating Cosmetic Ingredient(s)",
                "detail": "Undisclosed fragrance, SLS, or isothiazolinone preservatives increase risk of contact dermatitis in young skin.",
                "source": "Pediatric Dermatology Consensus",
            })

    if product.category == "household" and ("ing_sodium_hypochlorite" in cids or "ing_ammonia" in cids):
        flags.append({
            "severity": "critical",
            "category": "household_poison_hazard",
            "title": "Child-Lock Storage Required: Corrosive / Fume Cleaner",
            "detail": "High accidental ingestion and respiratory irritation hazard; store strictly out of reach of children.",
            "source": "CPSC / Poison Control Safety Guidelines",
        })

    suitable = not any(f["severity"] in ("critical", "high") for f in flags)
    verdict = "suitable_with_normal_supervision" if not flags else ("caution_review_flags" if suitable else "not_recommended_for_age_band")

    return {
        "age_band": age_band,
        "suitable": suitable,
        "verdict": verdict,
        "flag_count": len(flags),
        "flags": flags,
        "disclaimer": "Educational pediatric safety screening based on WHO, AAP, FSSAI, and EU CosIng rules; not medical advice.",
    }
