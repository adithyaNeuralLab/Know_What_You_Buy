"""Personalization & Family Mode Engine.

Tailors warnings, compatibility verdicts, and score advisories for allergies,
dietary choices (vegan, vegetarian, halal, gluten-free), medical conditions
(diabetes, hypertension, celiac, eczema, asthma), pregnancy/lactation, age
groups, skin type, and children in the household.
"""
from __future__ import annotations

from typing import Any, Dict, List

from app.models.schemas import ParsedIngredient, ProductRecord, RiskFlag, UserProfile


def evaluate_personalization(
    product: ProductRecord,
    parsed_ingredients: List[ParsedIngredient],
    profile: UserProfile,
) -> Dict[str, Any]:
    """Generate personalized alerts and a clear compatibility verdict for a user/family profile."""
    alerts: List[RiskFlag] = []
    blockers: List[str] = []
    cautions: List[str] = []

    user_allergies = {a.lower().strip() for a in profile.allergies}
    user_diets = {d.lower().strip() for d in profile.dietary_preferences}
    user_conditions = {c.lower().strip() for c in profile.medical_conditions}
    if profile.is_pregnant_or_lactating:
        user_conditions.add("pregnancy")
    if profile.age_group in ("infant", "child") or profile.children_in_household:
        user_conditions.add("children")

    seen_keys = set()

    for item in parsed_ingredients:
        entry = item.entry
        if not entry:
            continue

        # 1. Personal Allergy Match -> CRITICAL BLOCKER
        for allergen in entry.allergen_groups:
            if allergen.lower() in user_allergies:
                key = f"pers_allergy_{allergen}_{entry.canonical_id}"
                if key not in seen_keys:
                    seen_keys.add(key)
                    blockers.append(f"Allergy Alert: {allergen.title()} ({entry.canonical_name})")
                    alerts.append(
                        RiskFlag(
                            flag_id=key,
                            title=f"YOUR ALLERGY ALERT: Contains {allergen.replace('_', ' ').title()}",
                            flag_type="medical_personalization",
                            severity="critical",
                            ingredient_name=entry.canonical_name,
                            hazard_summary=f"Matches your '{allergen}' allergy profile via {entry.canonical_name}.",
                            exposure_risk_context="Avoid this product and verify cross-contamination statements on the physical label.",
                            evidence_level="strong",
                            regulatory_source="Personal Allergy Profile + Major Allergen KB",
                            citations=[c.to_dict() for c in entry.citations],
                            personalized=True,
                        )
                    )

        # 2. Dietary Preferences (vegan, vegetarian, halal, gluten_free)
        diet_exclusion_map = {
            "vegan": "non_vegan",
            "vegetarian": "non_vegetarian",
            "halal": "non_halal",
            "gluten_free": "contains_gluten",
            "gluten-free": "contains_gluten",
        }
        for diet in user_diets:
            excl_tag = diet_exclusion_map.get(diet)
            if excl_tag and excl_tag in entry.dietary_exclusions:
                key = f"pers_diet_{diet}_{entry.canonical_id}"
                if key not in seen_keys:
                    seen_keys.add(key)
                    blockers.append(f"Not {diet.replace('_', '-').title()}: {entry.canonical_name}")
                    alerts.append(
                        RiskFlag(
                            flag_id=key,
                            title=f"Dietary Conflict ({diet.replace('_', '-').title()}): {entry.canonical_name}",
                            flag_type="dietary",
                            severity="high",
                            ingredient_name=entry.canonical_name,
                            hazard_summary=f"{entry.canonical_name} conflicts with your {diet.replace('_', '-')} preference.",
                            exposure_risk_context=entry.plain_language_summary,
                            evidence_level="strong",
                            regulatory_source="Dietary Classification Engine",
                            citations=[c.to_dict() for c in entry.citations],
                            personalized=True,
                        )
                    )

        # 3. Medical Conditions, Pregnancy, Children
        for cond, note in entry.condition_flags.items():
            if cond in user_conditions:
                key = f"pers_cond_{cond}_{entry.canonical_id}"
                if key not in seen_keys:
                    seen_keys.add(key)
                    is_strict = any(w in note.upper() for w in ("STRICT AVOIDANCE", "AVOID DURING PREGNANCY"))
                    sev = "critical" if is_strict else "high"
                    if is_strict:
                        blockers.append(f"{cond.title()} Precaution: {entry.canonical_name}")
                    else:
                        cautions.append(f"{cond.title()} Note: {entry.canonical_name}")
                    alerts.append(
                        RiskFlag(
                            flag_id=key,
                            title=f"Personalized {cond.title()} Warning: {entry.canonical_name}",
                            flag_type="medical_personalization",
                            severity=sev,
                            ingredient_name=entry.canonical_name,
                            hazard_summary=note,
                            exposure_risk_context=entry.hazard_vs_exposure_note,
                            evidence_level=entry.evidence_level,
                            regulatory_source="Clinical Condition Rules + Regulatory Guidance",
                            citations=[c.to_dict() for c in entry.citations],
                            personalized=True,
                        )
                    )

        # 4. Sensitive / Eczema-prone Skin Type check for Cosmetics & Household
        if product.category in ("cosmetics", "household") and profile.skin_type in ("sensitive", "dry", "acne_prone"):
            if "skin_irritant" in entry.risk_tags or "allergen_fragrance" in entry.risk_tags or "strong_skin_sensitizer" in entry.risk_tags:
                key = f"pers_skin_{entry.canonical_id}"
                if key not in seen_keys:
                    seen_keys.add(key)
                    cautions.append(f"Sensitive Skin Irritant: {entry.canonical_name}")
                    alerts.append(
                        RiskFlag(
                            flag_id=key,
                            title=f"Skin Type Caution ({profile.skin_type.title()} Skin): {entry.canonical_name}",
                            flag_type="medical_personalization",
                            severity="moderate",
                            ingredient_name=entry.canonical_name,
                            hazard_summary=f"{entry.canonical_name} can irritate {profile.skin_type} skin barriers.",
                            exposure_risk_context=entry.hazard_vs_exposure_note,
                            evidence_level=entry.evidence_level,
                            regulatory_source="Dermatology Skin-Type Profile",
                            citations=[c.to_dict() for c in entry.citations],
                            personalized=True,
                        )
                    )

    # 5. Nutrition-level personalized thresholds (Diabetes glycemic load, Hypertension sodium)
    if product.category == "food" and product.nutrition:
        n = product.nutrition
        if "diabetes" in user_conditions:
            if n.total_sugar_g >= 10.0 or (n.glycemic_index_est is not None and n.glycemic_index_est >= 70):
                cautions.append(f"High Glycemic / Sugar Load ({n.total_sugar_g}g sugar, est. GI {n.glycemic_index_est})")
                alerts.append(
                    RiskFlag(
                        flag_id="pers_diabetes_glycemic",
                        title="Diabetes Alert: Elevated Glycemic Load",
                        flag_type="medical_personalization",
                        severity="high",
                        ingredient_name="Carbohydrate & Sugar Profile",
                        hazard_summary=f"Contains {n.total_sugar_g:.1f}g sugar/100g (estimated GI: {n.glycemic_index_est or 'N/A'}) with {n.fiber_g:.1f}g fiber.",
                        exposure_risk_context="May cause rapid post-prandial glucose excursion; pair with fiber/protein or choose a lower-GI swap.",
                        evidence_level="strong",
                        regulatory_source="ADA / WHO Diabetes Nutrition Guidance",
                        personalized=True,
                    )
                )
        if "hypertension" in user_conditions and n.sodium_mg >= 400.0:
            cautions.append(f"Hypertension Alert: {n.sodium_mg:.0f}mg Sodium/100g")
            alerts.append(
                RiskFlag(
                    flag_id="pers_hypertension_sodium",
                    title=f"Hypertension Alert: High Sodium ({n.sodium_mg:.0f}mg/100g)",
                    flag_type="medical_personalization",
                    severity="high",
                    ingredient_name="Sodium",
                    hazard_summary="AHA advises <=1,500 mg/day sodium for individuals managing hypertension.",
                    exposure_risk_context="One 100g serving uses over 25%–45% of your daily blood-pressure sodium budget.",
                    evidence_level="strong",
                    regulatory_source="AHA / WHO Hypertension Guidance",
                    personalized=True,
                )
            )

    compatible = len(blockers) == 0
    if not compatible:
        status = "avoid"
        summary = f"Not compatible with {profile.display_name}'s profile ({len(blockers)} critical blocker(s))."
    elif cautions:
        status = "caution"
        summary = f"Use with moderation for {profile.display_name} ({len(cautions)} personalized note(s))."
    else:
        status = "compatible"
        summary = f"Matches {profile.display_name}'s profile with no personal blockers detected."

    return {
        "profile_id": profile.profile_id,
        "profile_name": profile.display_name,
        "compatible": compatible,
        "compatibility_status": status,
        "summary": summary,
        "blockers": blockers,
        "cautions": cautions,
        "personalized_alerts": [a.to_dict() for a in alerts],
    }
