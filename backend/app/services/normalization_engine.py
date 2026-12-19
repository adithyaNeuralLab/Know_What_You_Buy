"""Ingredient Normalization Engine.

Maps synonyms, trade names, INCI cosmetic names, E-numbers/INS codes, and CAS numbers
to canonical Knowledge Base entries, recursively parses nested ingredients and
percentages, and tracks descending-order-by-weight rank.
"""
from __future__ import annotations

import difflib
import re
from typing import Dict, List, Optional, Tuple

from app.data.knowledge_base import get_knowledge_base
from app.models.schemas import IngredientEntry, ParsedIngredient


class NormalizationIndex:
    """In-memory multi-key canonical lookup index."""

    def __init__(self) -> None:
        self.exact_map: Dict[str, Tuple[IngredientEntry, str]] = {}
        self.e_number_map: Dict[str, IngredientEntry] = {}
        self.cas_map: Dict[str, IngredientEntry] = {}
        self.inci_map: Dict[str, IngredientEntry] = {}
        self._build()

    def _build(self) -> None:
        for entry in get_knowledge_base():
            self.exact_map[entry.canonical_name.lower()] = (entry, "exact")
            if entry.inci_name:
                self.inci_map[entry.inci_name.lower()] = entry
                self.exact_map[entry.inci_name.lower()] = (entry, "inci")
            if entry.e_number:
                code = entry.e_number.lower().replace(" ", "")
                self.e_number_map[code] = entry
                # Also index INS equivalent (e.g., E211 -> ins211, 211)
                num_only = re.sub(r"^e", "", code)
                self.e_number_map[f"ins{num_only}"] = entry
                self.e_number_map[num_only] = entry
            if entry.cas_number:
                self.cas_map[entry.cas_number.strip()] = entry
            for syn in entry.synonyms:
                self.exact_map[syn.lower().strip()] = (entry, "synonym")

    def resolve(self, raw_name: str) -> Tuple[Optional[IngredientEntry], float, str]:
        # Strip Open Food Facts markdown allergen emphasis markers (_wheat_, *milk*) and whitespace
        cleaned = re.sub(r"[_*`~]", "", raw_name)
        cleaned = re.sub(r"\s+", " ", cleaned).strip().strip(".;:*")
        low = cleaned.lower()

        # 1. CAS number lookup
        cas_match = re.search(r"\b\d{2,7}-\d{2}-\d\b", cleaned)
        if cas_match and cas_match.group(0) in self.cas_map:
            return self.cas_map[cas_match.group(0)], 1.0, "cas"

        # 2. Exact / Synonym / INCI lookup
        if low in self.exact_map:
            entry, via = self.exact_map[low]
            return entry, 1.0, via

        # 3. E-number / INS-number lookup (e.g., "Sodium Benzoate (E211)" or "INS 102")
        e_match = re.search(r"\b(?:e|ins)[\s\-]?(\d{3,4}[a-z]?)\b", low)
        if e_match:
            key = f"e{e_match.group(1)}"
            if key in self.e_number_map:
                return self.e_number_map[key], 0.98, "e_number"
            if e_match.group(1) in self.e_number_map:
                return self.e_number_map[e_match.group(1)], 0.96, "e_number"

        # 4. Strip trailing qualifiers like "powder", "extract" or parenthetical notes and retry
        stripped_parens = re.sub(r"\([^)]*\)", "", low).strip()
        if stripped_parens and stripped_parens in self.exact_map:
            entry, via = self.exact_map[stripped_parens]
            return entry, 0.97, via

        # 5. Substring / contained synonym check for multi-word descriptive labels
        for key, (entry, via) in self.exact_map.items():
            if len(key) >= 4 and re.search(rf"\b{re.escape(key)}\b", stripped_parens or low):
                return entry, 0.92, f"contained_{via}"

        # 6. Fuzzy matching fallback with chemical suffix guard (-ate vs -ite vs -ide)
        keys = list(self.exact_map.keys())
        target = stripped_parens or low
        if len(target) >= 6:
            matches = difflib.get_close_matches(target, keys, n=3, cutoff=0.88)
            for m in matches:
                # Guard against dangerous chemical ion confusions (sulfate != sulfite, nitrate != nitrite)
                if (target.endswith("ates") or target.endswith("ate")) and (m.endswith("ites") or m.endswith("ite")):
                    continue
                if (target.endswith("ites") or target.endswith("ite")) and (m.endswith("ates") or m.endswith("ate")):
                    continue
                entry, _ = self.exact_map[m]
                ratio = difflib.SequenceMatcher(None, target, m).ratio()
                return entry, round(ratio, 3), "fuzzy"

        return None, 0.0, "unknown"


_INDEX = NormalizationIndex()


def _split_top_level(text: str) -> List[str]:
    """Split ingredient string by commas/semicolons outside parentheses/brackets."""
    parts: List[str] = []
    buf: List[str] = []
    depth = 0
    for ch in text:
        if ch in "([":
            depth += 1
            buf.append(ch)
        elif ch in ")]":
            depth = max(0, depth - 1)
            buf.append(ch)
        elif ch in ",;" and depth == 0:
            item = "".join(buf).strip()
            if item:
                parts.append(item)
            buf = []
        else:
            buf.append(ch)
    tail = "".join(buf).strip()
    if tail:
        parts.append(tail)
    return parts


def _extract_percentage(text: str) -> Tuple[str, Optional[float]]:
    """Extract numeric percentage like '(42%)' or '4.5%' from an ingredient phrase."""
    match = re.search(r"\(?(\d+(?:\.\d+)?)\s*%\)?", text)
    if not match:
        return text, None
    pct = float(match.group(1))
    cleaned = (text[: match.start()] + text[match.end() :]).strip()
    cleaned = re.sub(r"\(\s*\)", "", cleaned).strip()
    return cleaned, pct


def parse_and_normalize_ingredients(ingredients_raw: str) -> List[ParsedIngredient]:
    """Parse nested ingredient lists, preserve descending weight rank, and normalize to KB."""
    if not ingredients_raw or not ingredients_raw.strip():
        return []

    # Strip leading "Ingredients:" and markdown emphasis markers
    body = re.sub(r"[_*]", "", ingredients_raw.strip())
    body = re.sub(r"^\s*(?:ingredients|ingr[eé]dients|ingredientes|zutaten|inci|composition)\s*[:\-]\s*", "", body, flags=re.IGNORECASE)
    # Strip trailing cross-contamination ("May contain..." / "Peut contenir...") clauses so they aren't parsed as primary ingredients
    body = re.split(
        r"\b(?:may\s+contain|peut\s+contenir|traces\s+of|traces\s+de|puede\s+contener|kann\s+spuren\s+enthalten)\b",
        body,
        maxsplit=1,
        flags=re.IGNORECASE,
    )[0].strip(" .;,:")

    parsed: List[ParsedIngredient] = []
    top_items = _split_top_level(body)

    def _process_item(item_text: str, rank: int, parent: Optional[str] = None) -> None:
        item_clean, pct = _extract_percentage(item_text)
        # Check if parentheses contain a nested sub-ingredient list (multiple items separated by comma)
        nested_match = re.match(r"^([^(\[]+?)\s*[\(\[](.+?)[\)\]]\s*$", item_clean)
        if nested_match:
            head = nested_match.group(1).strip()
            inner = nested_match.group(2).strip()
            # Determine if inner is a code/synonym (e.g., "(E211)" or "(Maida)") vs nested list
            inner_parts = _split_top_level(inner)
            is_nested_list = len(inner_parts) >= 2
            if is_nested_list:
                entry, conf, via = _INDEX.resolve(head)
                parsed.append(
                    ParsedIngredient(
                        raw_text=item_text,
                        normalized_name=entry.canonical_name if entry else head,
                        canonical_id=entry.canonical_id if entry else None,
                        rank_position=rank,
                        percentage=pct,
                        parent_ingredient=parent,
                        match_confidence=conf,
                        matched_via=via,
                        entry=entry,
                    )
                )
                for sub_item in inner_parts:
                    _process_item(sub_item, rank=rank, parent=entry.canonical_name if entry else head)
                return

        # Standard single ingredient (may include inline code like "Tartrazine (E102)")
        entry, conf, via = _INDEX.resolve(item_clean)
        display_name = entry.canonical_name if entry else re.sub(r"\s+", " ", item_clean).strip()
        parsed.append(
            ParsedIngredient(
                raw_text=item_text,
                normalized_name=display_name,
                canonical_id=entry.canonical_id if entry else None,
                rank_position=rank,
                percentage=pct,
                parent_ingredient=parent,
                match_confidence=conf,
                matched_via=via,
                entry=entry,
            )
        )

    for idx, raw_item in enumerate(top_items, start=1):
        _process_item(raw_item, rank=idx, parent=None)

    return parsed
