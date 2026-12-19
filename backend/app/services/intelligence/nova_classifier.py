"""Documented Food Processing Classification Engine (NOVA Groups 1-4).

Implements explicit, auditable Monteiro / FAO NOVA classification criteria:
- Group 1: Unprocessed or minimally processed foods
- Group 2: Processed culinary ingredients (oils, butter, sugar, salt, honey)
- Group 3: Processed foods (Group 1 + Group 2 culinary preservation/seasoning)
- Group 4: Ultra-processed foods (industrial cosmetic additives, emulsifiers,
  flavorings, colorants, non-sugar sweeteners, protein isolates, maltodextrin,
  HFCS, hydrogenated/interesterified fats, modified starches)
"""
from __future__ import annotations

import re
from typing import Any, Dict, List

from app.models.schemas import ParsedIngredient

# Documented NOVA Group 4 lexical markers (works across English, French, Spanish, German, Indian labels)
NOVA_4_REGEX_PATTERNS = [
    r"\b(?:e|ins)[\s\-]?(?:1\d\d|2\d\d|322|33[0-9]|4\d\d|5\d\d|62\d|95\d|96\d)\b",
    r"\b(?:flavour|flavor|aroma|ar[oô]me|natural\s+flavour|artificial\s+flavour|flavouring|aromatizante)s?\b",
    r"\b(?:emulsifier|stabilizer|stabiliser|thickener|gelling\s+agent|humectant|acidity\s+regulator|raising\s+agent|antioxidant|preservative|colour|color|dye|sweetener)\b",
    r"\b(?:lecithin|l[eé]cithine|mono[\-\s]?and\s+diglycerides|polysorbate|carrageenan|xanthan|guar\s+gum|pectin|modified\s+starch|maltodextrin|dextrose|glucose[\-\s]?fructose|corn\s+syrup|invert\s+sugar|high[\-\s]?fructose)\b",
    r"\b(?:aspartame|sucralose|acesulfame|saccharin|sorbitol|xylitol|maltitol|erythritol|steviol|stevia)\b",
    r"\b(?:whey\s+powder|milk\s+protein|soy\s+protein\s+isolate|hydrolysed|hydrolyzed|gluten|hydrogenated|palm\s+fat|vanaspati|shortening|yeast\s+extract|monosodium\s+glutamate|msg)\b",
    r"\b(?:benzoate|sorbate|nitrite|nitrate|sulfite|sulphite|propionate|bha|bht|tbhq|tartrazine|caramel\s+colour|titanium\s+dioxide)\b",
]

NOVA_2_CULINARY_REGEX = r"\b(?:sugar|sucre|az[uú]car|salt|sel|sal|oil|huile|aceite|butter|beurre|ghee|honey|miel|vinegar|vinaigre|starch|amidon)\b"

NOVA_DESCRIPTIONS = {
    1: "Unprocessed or Minimally Processed Food — whole edible parts of plants/animals with no added culinary fats, sugars, salt, or industrial additives.",
    2: "Processed Culinary Ingredient — substances extracted directly from nature or Group 1 foods (e.g., oils, butter, salt, sugar) used for home cooking.",
    3: "Processed Food — Group 1 whole foods preserved or enhanced with Group 2 culinary ingredients (salt, oil, sugar) via simple cooking/fermentation.",
    4: "Ultra-Processed Food — industrial formulation containing cosmetic additives (emulsifiers, flavorings, colors, sweeteners) or chemically modified extracts (maltodextrin, HFCS, protein isolates).",
}


def classify_nova_processing(
    ingredients_raw: str,
    parsed_ingredients: List[ParsedIngredient],
) -> Dict[str, Any]:
    """Classify a food product into NOVA Group 1-4 with explicit triggering evidence."""
    raw = (ingredients_raw or "").strip()
    low = raw.lower()
    upf_triggers: List[str] = []
    culinary_triggers: List[str] = []

    # Check KB-backed NOVA 4 markers
    for p in parsed_ingredients:
        if p.entry:
            if p.entry.nova_marker == 4:
                upf_triggers.append(f"KB-NOVA4:{p.entry.canonical_name}")
            elif p.entry.nova_marker == 2:
                culinary_triggers.append(f"KB-NOVA2:{p.entry.canonical_name}")

    # Check documented NOVA 4 lexical patterns across multilingual labels
    for pat in NOVA_4_REGEX_PATTERNS:
        for m in re.finditer(pat, low, flags=re.IGNORECASE):
            token = m.group(0).strip()
            tag = f"Marker:{token}"
            if tag not in upf_triggers:
                upf_triggers.append(tag)

    for m in re.finditer(NOVA_2_CULINARY_REGEX, low, flags=re.IGNORECASE):
        token = m.group(0).strip()
        tag = f"Culinary:{token}"
        if tag not in culinary_triggers:
            culinary_triggers.append(tag)

    # Decision tree aligned with Monteiro/FAO NOVA rules
    top_count = max(1, len({p.rank_position for p in parsed_ingredients}) or len([x for x in raw.split(",") if x.strip()]))

    # Special minimally processed NOVA Group 1 recognizers (mineral water ion lists & plain fermented dairy)
    is_mineral_water = bool(re.search(r"\b(?:eau\s+de\s+source|eau\s+min[eé]rale|mineral\s+water|bicarbonates|mg/l)\b", low))
    is_plain_dairy = bool(re.search(r"\b(?:yogurt|yaourt|ferments\s+lactiques|semi[\-\s]?skimmed\s+milk|fresh\s+pasteurised.*milk)\b", low)) and not upf_triggers and not culinary_triggers

    if is_mineral_water and not upf_triggers:
        nova_group = 1
        confidence = 0.92
    elif is_plain_dairy:
        nova_group = 1
        confidence = 0.90
    elif upf_triggers:
        nova_group = 4
        confidence = 0.94 if len(upf_triggers) >= 2 else 0.86
    elif top_count == 1 and culinary_triggers:
        nova_group = 2
        confidence = 0.88
    elif culinary_triggers and top_count >= 2:
        nova_group = 3
        confidence = 0.85
    elif top_count <= 2 and not culinary_triggers:
        nova_group = 1
        confidence = 0.87
    else:
        nova_group = 3
        confidence = 0.72

    return {
        "nova_group": nova_group,
        "label": f"NOVA Group {nova_group}",
        "description": NOVA_DESCRIPTIONS[nova_group],
        "confidence": confidence,
        "upf_markers_detected": upf_triggers[:12],
        "culinary_markers_detected": culinary_triggers[:8],
        "ingredient_count": top_count,
    }
