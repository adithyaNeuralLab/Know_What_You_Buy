"""Advanced Ingredient Relationship Graph.

Models typed relationships between ingredients, functional roles, regulatory
authorities, health conditions, interactions, safer substitutes, and citations.
"""
from __future__ import annotations

from typing import Any, Dict, List, Optional, Set

from app.data.knowledge_base import get_knowledge_base
from app.services.risk_engine import INGREDIENT_INTERACTIONS

SUBSTITUTE_EDGES = [
    ("ing_sugar", "ing_stevia", "Zero-glycemic plant sweetener alternative"),
    ("ing_hfcs", "ing_stevia", "Avoids liquid free fructose load"),
    ("ing_maltodextrin", "ing_whole_oats", "Lower glycemic fiber-rich carbohydrate"),
    ("ing_oxybenzone", "ing_zinc_oxide", "FDA GRASE reef-safe mineral UV filter"),
    ("ing_sls", "ing_coco_glucoside", "Gentle biodegradable non-ionic surfactant"),
    ("ing_sodium_hypochlorite", "ing_citric_acid", "Non-corrosive low-VOC household descaler"),
    ("ing_retinol", "ing_niacinamide", "Pregnancy-safe barrier & tone cosmetic active"),
]


def build_ingredient_graph(focus_ingredient_ids: Optional[List[str]] = None) -> Dict[str, Any]:
    """Build full or focused subgraph of ingredients, roles, interactions, regulations, and substitutes."""
    kb = get_knowledge_base()
    focus: Optional[Set[str]] = set(focus_ingredient_ids) if focus_ingredient_ids else None

    nodes: Dict[str, Dict[str, Any]] = {}
    edges: List[Dict[str, Any]] = []

    def _add_node(nid: str, label: str, ntype: str, meta: Optional[Dict[str, Any]] = None) -> None:
        if nid not in nodes:
            nodes[nid] = {"id": nid, "label": label, "type": ntype, "meta": meta or {}}

    for entry in kb:
        if focus and entry.canonical_id not in focus:
            continue
        _add_node(
            entry.canonical_id,
            entry.canonical_name,
            "ingredient",
            {
                "category": entry.category,
                "e_number": entry.e_number,
                "cas_number": entry.cas_number,
                "inci_name": entry.inci_name,
                "evidence_level": entry.evidence_level,
                "nova_marker": entry.nova_marker,
            },
        )
        # Function node
        fn_id = f"fn_{entry.function.lower().replace(' ', '_')[:32]}"
        _add_node(fn_id, entry.function, "function")
        edges.append({"source": entry.canonical_id, "target": fn_id, "relation": "HAS_FUNCTION"})

        # Regulatory status nodes
        for reg in entry.regulatory_statuses:
            reg_id = f"auth_{reg.jurisdiction}"
            _add_node(reg_id, f"Authority: {reg.jurisdiction}", "authority")
            edges.append({
                "source": entry.canonical_id,
                "target": reg_id,
                "relation": f"REGULATED_{reg.status.upper()}",
                "max_limit": reg.max_limit,
                "notes": reg.notes,
            })

        # Condition nodes
        for cond, note in entry.condition_flags.items():
            cid = f"cond_{cond}"
            _add_node(cid, cond.title(), "health_condition")
            edges.append({
                "source": entry.canonical_id,
                "target": cid,
                "relation": "AFFECTS_CONDITION",
                "guidance": note,
            })

        # Evidence citation nodes
        for idx, c in enumerate(entry.citations):
            ev_id = f"ev_{entry.canonical_id}_{idx}"
            _add_node(ev_id, f"{c.authority} ({c.year})", "evidence", {"title": c.title, "url": c.url})
            edges.append({"source": entry.canonical_id, "target": ev_id, "relation": "SUPPORTED_BY"})

    # Interaction edges
    for rule in INGREDIENT_INTERACTIONS:
        if focus and not (rule["ing_a"] in focus or rule["ing_b"] in focus):
            continue
        edges.append({
            "source": rule["ing_a"],
            "target": rule["ing_b"],
            "relation": "INTERACTS_WITH",
            "severity": rule["severity"],
            "title": rule["title"],
        })

    # Safer substitute edges
    for src, dst, rationale in SUBSTITUTE_EDGES:
        if focus and not (src in focus or dst in focus):
            continue
        edges.append({
            "source": src,
            "target": dst,
            "relation": "SAFER_SUBSTITUTE",
            "rationale": rationale,
        })

    return {
        "node_count": len(nodes),
        "edge_count": len(edges),
        "nodes": list(nodes.values()),
        "edges": edges,
    }
