"""KWYB Intelligence v2 Router (FastAPI) — Unified Decision-Support Endpoints."""
from __future__ import annotations

from typing import Any, Dict, List, Optional

from fastapi import APIRouter, HTTPException, Query
from pydantic import BaseModel, Field

from app.data.products_catalog import find_product_by_barcode, find_product_by_id
from app.models.schemas import UserProfile
from app.services.intelligence.authenticity_verifier import verify_product_authenticity
from app.services.intelligence.community_verification import get_revision_history, submit_community_correction
from app.services.intelligence.daily_consumption_tracker import track_daily_consumption
from app.services.intelligence.ecosystem_analytics import (
    build_offline_regional_sync_pack,
    compute_public_transparency_leaderboard,
    compute_research_analytics,
)
from app.services.intelligence.evidence_explorer import explore_scientific_evidence
from app.services.intelligence.expiry_batch_tracker import evaluate_batch_and_expiry
from app.services.intelligence.family_shopping import evaluate_family_shopping_list
from app.services.intelligence.formulation_tracker import detect_formulation_changes
from app.services.intelligence.ingredient_graph import build_ingredient_graph
from app.services.intelligence.kwyb_intelligence_engine import run_kwyb_intelligence_engine
from app.services.intelligence.misinformation_detector import check_claim_for_misinformation
from app.services.intelligence.portion_estimator import estimate_portion_nutrition
from app.services.intelligence.price_intelligence import analyze_price_intelligence
from app.services.intelligence.regional_intelligence import query_regional_products
from app.services.intelligence.shopping_cart_analyzer import analyze_smart_shopping_cart
from app.services.intelligence.visual_search import visual_search_product
from app.services.intelligence.voice_assistant import answer_voice_shopping_query

router = APIRouter(prefix="/api/v2/intelligence", tags=["KWYB Intelligence Engine v2"])


class UnifiedAnalyzeRequest(BaseModel):
    product_id_or_barcode: str
    batch_number: Optional[str] = None
    mfg_date: Optional[str] = None
    expiry_date: Optional[str] = None
    fssai_license: Optional[str] = None
    net_weight_g: float = 100.0
    profile: Optional[Dict[str, Any]] = None


class AuthenticityRequest(BaseModel):
    barcode: str
    batch_number: Optional[str] = None
    mfg_date: Optional[str] = None
    expiry_date: Optional[str] = None
    fssai_license: Optional[str] = None
    claimed_country_of_origin: Optional[str] = None
    qr_payload: Optional[str] = None
    visual_fingerprint: Optional[str] = None
    reference_visual_fingerprint: Optional[str] = None


class CartAnalyzeRequest(BaseModel):
    product_ids: List[str]
    budget_inr: Optional[float] = None
    profile: Optional[Dict[str, Any]] = None


class FamilyListRequest(BaseModel):
    product_ids: List[str]
    family_members: List[Dict[str, Any]]


class FormulationDiffRequest(BaseModel):
    historical_snapshot: Dict[str, Any]
    current_snapshot: Dict[str, Any]


class MisinformationRequest(BaseModel):
    claim_text: str


class VisualSearchRequest(BaseModel):
    packaging_text: str = ""
    detected_logos: List[str] = Field(default_factory=list)
    dominant_colors: List[str] = Field(default_factory=list)
    category_hint: Optional[str] = None


class VoiceQueryRequest(BaseModel):
    utterance: str
    product_id: Optional[str] = None
    language: str = "en"
    profile: Optional[Dict[str, Any]] = None


class CommunityCorrectionRequest(BaseModel):
    product_id: str
    contributor_id: str
    field_name: str
    proposed_value: Any
    image_evidence_uri: Optional[str] = None
    ocr_match_confidence: float = 0.0
    note: str = ""


class DailyIntakeRequest(BaseModel):
    items: List[Dict[str, Any]]  # [{"product_id": "...", "consumed_g": 60, "meal": "breakfast"}]
    body_weight_kg: float = 65.0
    profile: Optional[Dict[str, Any]] = None


def _to_profile(raw: Optional[Dict[str, Any]]) -> UserProfile:
    if not raw:
        return UserProfile()
    allowed = {k: v for k, v in raw.items() if k in UserProfile.__dataclass_fields__}
    return UserProfile(**allowed)


@router.post("/analyze")
def unified_analyze(req: UnifiedAnalyzeRequest) -> Dict[str, Any]:
    prod = find_product_by_id(req.product_id_or_barcode) or find_product_by_barcode(req.product_id_or_barcode)
    if not prod:
        raise HTTPException(status_code=404, detail="Product not found.")
    return run_kwyb_intelligence_engine(
        prod,
        profile=_to_profile(req.profile),
        batch_number=req.batch_number,
        mfg_date=req.mfg_date,
        expiry_date=req.expiry_date,
        fssai_license=req.fssai_license,
        net_weight_g=req.net_weight_g,
    )


@router.post("/authenticity/verify")
def authenticity_verify(req: AuthenticityRequest) -> Dict[str, Any]:
    return verify_product_authenticity(**req.model_dump())


@router.post("/cart/analyze")
def cart_analyze(req: CartAnalyzeRequest) -> Dict[str, Any]:
    prods = [p for pid in req.product_ids if (p := (find_product_by_id(pid) or find_product_by_barcode(pid)))]
    return analyze_smart_shopping_cart(prods, profile=_to_profile(req.profile), budget_inr=req.budget_inr)


@router.post("/family/shopping-list")
def family_list(req: FamilyListRequest) -> Dict[str, Any]:
    prods = [p for pid in req.product_ids if (p := (find_product_by_id(pid) or find_product_by_barcode(pid)))]
    members = [_to_profile(m) for m in req.family_members]
    return evaluate_family_shopping_list(prods, members)


@router.post("/intake/daily")
def daily_intake(req: DailyIntakeRequest) -> Dict[str, Any]:
    entries = []
    for item in req.items:
        prod = find_product_by_id(item.get("product_id", "")) or find_product_by_barcode(item.get("product_id", ""))
        if prod:
            entries.append({"product": prod, "consumed_g": item.get("consumed_g", 50.0), "meal": item.get("meal", "snack")})
    return track_daily_consumption(entries, _to_profile(req.profile), body_weight_kg=req.body_weight_kg)


@router.post("/formulation/diff")
def formulation_diff(req: FormulationDiffRequest) -> Dict[str, Any]:
    return detect_formulation_changes(req.historical_snapshot, req.current_snapshot)


@router.get("/graph")
def ingredient_graph(ingredients: Optional[str] = Query(default=None)) -> Dict[str, Any]:
    ids = [i.strip() for i in ingredients.split(",") if i.strip()] if ingredients else None
    return build_ingredient_graph(focus_ingredient_ids=ids)


@router.get("/evidence")
def evidence_lookup(q: str = Query(...), live: bool = Query(default=False)) -> Dict[str, Any]:
    return explore_scientific_evidence(q, allow_live_openalex=live)


@router.post("/misinformation/check")
def myth_check(req: MisinformationRequest) -> Dict[str, Any]:
    return check_claim_for_misinformation(req.claim_text)


@router.post("/visual-search")
def visual_search(req: VisualSearchRequest) -> Dict[str, Any]:
    return visual_search_product(
        packaging_text=req.packaging_text,
        detected_logos=req.detected_logos,
        dominant_colors=req.dominant_colors,
        category_hint=req.category_hint,
    )


@router.post("/voice/ask")
def voice_ask(req: VoiceQueryRequest) -> Dict[str, Any]:
    prod = find_product_by_id(req.product_id) if req.product_id else None
    return answer_voice_shopping_query(req.utterance, product=prod, profile=_to_profile(req.profile), language=req.language)


@router.get("/regional")
def regional_query(
    state: Optional[str] = Query(default=None),
    category: Optional[str] = Query(default=None),
    q: Optional[str] = Query(default=None),
) -> Dict[str, Any]:
    return query_regional_products(state_code=state, category=category, query=q)


@router.get("/leaderboard")
def public_leaderboard(jurisdiction: str = Query(default="IN")) -> Dict[str, Any]:
    return compute_public_transparency_leaderboard(jurisdiction=jurisdiction)


@router.get("/research/analytics")
def research_analytics() -> Dict[str, Any]:
    return compute_research_analytics()


@router.get("/offline-sync")
def offline_sync(region: str = Query(default="IN")) -> Dict[str, Any]:
    return build_offline_regional_sync_pack(region=region)


@router.post("/community/correct")
def community_correct(req: CommunityCorrectionRequest) -> Dict[str, Any]:
    return submit_community_correction(**req.model_dump())


@router.get("/community/revisions/{product_id}")
def community_revisions(product_id: str) -> Dict[str, Any]:
    return {"product_id": product_id, "revisions": get_revision_history(product_id)}
