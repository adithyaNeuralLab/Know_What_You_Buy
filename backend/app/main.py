"""Know What You Buy — FastAPI Application Entry Point (REST API v1)."""
from __future__ import annotations

from pathlib import Path
from typing import Any, Dict, List, Optional

from fastapi import FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

from app.data.knowledge_base import KB_LAST_AUDITED, KB_VERSION, MEDICAL_DISCLAIMER, get_knowledge_base
from app.data.products_catalog import find_product_by_barcode, find_product_by_id, list_all_products
from app.data.recalls_feed import get_recalls_feed
from app.models.schemas import ProductRecord, UserProfile
from app.services.analysis_orchestrator import analyze_product_complete, compare_products
from app.services.barcode_service import lookup_barcode
from app.services.crowdsourcing_service import (
    erase_user_data,
    record_privacy_consent,
    submit_error_report,
    submit_missing_product,
)
from app.services.cumulative_exposure import analyze_shelf_exposure
from app.services.ocr_pipeline import run_ocr_pipeline
from app.services.rag_assistant import answer_grounded_question
from app.api_v2_routes import router as intelligence_v2_router

app = FastAPI(
    title="Know What You Buy — Consumer Health & Product Transparency API",
    version="2.0.0",
    description=(
        "Unified KWYB Intelligence Engine: barcode/OCR/visual scanning, authenticity verification, "
        "WHO/ICMR-NIN/FSSAI nutrition intelligence, NOVA classification, explainable AI scoring with "
        "uncertainty intervals, child safety, smart cart & family profiles, misinformation checking, "
        "scientific evidence explorer, and grounded RAG Q&A."
    ),
)

app.include_router(intelligence_v2_router)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


class ProfileInput(BaseModel):
    profile_id: str = "default"
    display_name: str = "Primary User"
    jurisdiction: str = "IN"
    language: str = "en"
    reading_level: str = "plain"
    age_group: str = "adult"
    allergies: List[str] = Field(default_factory=list)
    dietary_preferences: List[str] = Field(default_factory=list)
    medical_conditions: List[str] = Field(default_factory=list)
    is_pregnant_or_lactating: bool = False
    skin_type: str = "normal"
    children_in_household: bool = False


class BarcodeScanRequest(BaseModel):
    barcode: str
    allow_live_remote: bool = False
    profile: Optional[ProfileInput] = None


class OcrScanRequest(BaseModel):
    raw_ocr_text: str
    product_name: str = "Scanned Label"
    brand: str = "Unknown"
    category: str = "food"
    front_of_pack_claims: List[str] = Field(default_factory=list)
    image_metadata: Optional[Dict[str, Any]] = None
    detected_language: str = "en"
    profile: Optional[ProfileInput] = None


class CompareRequest(BaseModel):
    product_ids: List[str]
    profile: Optional[ProfileInput] = None


class ShelfExposureRequest(BaseModel):
    product_ids: List[str]
    profile: Optional[ProfileInput] = None


class RagAskRequest(BaseModel):
    question: str
    product_id: Optional[str] = None
    barcode: Optional[str] = None
    profile: Optional[ProfileInput] = None


class CrowdsourceRequest(BaseModel):
    barcode: str
    product_name: str
    brand: str
    category: str = "food"
    ingredients_text: str = ""
    front_photo_ref: Optional[str] = None
    back_photo_ref: Optional[str] = None
    barcode_photo_ref: Optional[str] = None


class ErrorReportRequest(BaseModel):
    target_type: str = "product"
    target_id: str
    issue_summary: str
    suggested_citation: Optional[str] = None


class PrivacyConsentRequest(BaseModel):
    user_id: str
    consent_health_processing: bool
    on_device_only: bool = False


def _to_profile(p: Optional[ProfileInput]) -> UserProfile:
    if p is None:
        return UserProfile()
    return UserProfile(**p.model_dump())


@app.get("/health")
def health_check() -> Dict[str, Any]:
    return {
        "status": "ok",
        "service": "know-what-you-buy-api",
        "version": "1.0.0",
        "kb_version": KB_VERSION,
        "kb_last_audited": KB_LAST_AUDITED,
    }


@app.get("/api/v1/products")
def list_products(category: Optional[str] = Query(default=None)) -> Dict[str, Any]:
    items = list_all_products()
    if category and category != "all":
        items = [p for p in items if p.category == category]
    return {"count": len(items), "products": [p.to_dict() for p in items]}


@app.post("/api/v1/scan/barcode")
def scan_barcode(req: BarcodeScanRequest) -> Dict[str, Any]:
    lookup = lookup_barcode(req.barcode, allow_live_remote=req.allow_live_remote)
    if not lookup["found"] or lookup["product"] is None:
        return {
            "lookup": {k: v for k, v in lookup.items() if k != "product"},
            "analysis": None,
            "message": "Product not found in local/Open Facts databases. Please upload a label photo for OCR or submit via Crowdsourcing.",
        }
    analysis = analyze_product_complete(lookup["product"], _to_profile(req.profile))
    return {
        "lookup": {k: v for k, v in lookup.items() if k != "product"},
        "analysis": analysis,
    }


@app.post("/api/v1/scan/ocr")
def scan_label_ocr(req: OcrScanRequest) -> Dict[str, Any]:
    ocr_res = run_ocr_pipeline(
        req.raw_ocr_text,
        image_metadata=req.image_metadata,
        detected_language=req.detected_language,
    )
    temp_product = ProductRecord(
        product_id="ocr_transient",
        barcode="0000000000000",
        name=req.product_name,
        brand=req.brand,
        category=req.category,
        sub_category="general",
        ingredients_raw=ocr_res["repaired_ingredients_text"],
        front_of_pack_claims=req.front_of_pack_claims,
        source="ocr_label_upload",
    )
    analysis = analyze_product_complete(temp_product, _to_profile(req.profile))
    return {"ocr": ocr_res, "analysis": analysis}


@app.post("/api/v1/compare")
def compare_endpoint(req: CompareRequest) -> Dict[str, Any]:
    products = []
    for pid in req.product_ids:
        prod = find_product_by_id(pid) or find_product_by_barcode(pid)
        if prod:
            products.append(prod)
    if len(products) < 2:
        raise HTTPException(status_code=400, detail="Provide at least 2 valid product_ids or barcodes to compare.")
    return compare_products(products, _to_profile(req.profile))


@app.post("/api/v1/shelf/exposure")
def shelf_exposure_endpoint(req: ShelfExposureRequest) -> Dict[str, Any]:
    products = []
    for pid in req.product_ids:
        prod = find_product_by_id(pid) or find_product_by_barcode(pid)
        if prod:
            products.append(prod)
    return analyze_shelf_exposure(products, _to_profile(req.profile))


@app.post("/api/v1/assistant/ask")
def ask_rag_assistant(req: RagAskRequest) -> Dict[str, Any]:
    prod = None
    if req.product_id:
        prod = find_product_by_id(req.product_id)
    elif req.barcode:
        prod = find_product_by_barcode(req.barcode)
    return answer_grounded_question(req.question, product=prod, profile=_to_profile(req.profile))


@app.get("/api/v1/recalls")
def recalls_endpoint(
    jurisdiction: Optional[str] = Query(default="ALL"),
    category: Optional[str] = Query(default="all"),
) -> Dict[str, Any]:
    feed = get_recalls_feed(jurisdiction=jurisdiction, category=category)
    return {"count": len(feed), "notices": feed}


@app.get("/api/v1/kb/ingredients")
def list_kb_ingredients(q: Optional[str] = Query(default=None)) -> Dict[str, Any]:
    entries = get_knowledge_base()
    if q:
        ql = q.lower()
        entries = [
            e for e in entries
            if ql in e.canonical_name.lower()
            or (e.e_number and ql in e.e_number.lower())
            or (e.inci_name and ql in e.inci_name.lower())
            or any(ql in s.lower() for s in e.synonyms)
        ]
    return {
        "kb_version": KB_VERSION,
        "count": len(entries),
        "ingredients": [e.to_dict() for e in entries],
        "disclaimer": MEDICAL_DISCLAIMER,
    }


@app.post("/api/v1/crowdsource/product")
def crowdsource_endpoint(req: CrowdsourceRequest) -> Dict[str, Any]:
    return submit_missing_product(req.model_dump())


@app.post("/api/v1/feedback/error")
def error_report_endpoint(req: ErrorReportRequest) -> Dict[str, Any]:
    return submit_error_report(req.model_dump())


@app.post("/api/v1/privacy/consent")
def privacy_consent_endpoint(req: PrivacyConsentRequest) -> Dict[str, Any]:
    return record_privacy_consent(req.user_id, req.consent_health_processing, req.on_device_only)


@app.delete("/api/v1/privacy/erase/{user_id}")
def privacy_erase_endpoint(user_id: str) -> Dict[str, Any]:
    return erase_user_data(user_id)


@app.post("/api/v1/b2b/score")
def b2b_retailer_score(req: OcrScanRequest) -> Dict[str, Any]:
    """B2B API endpoint for retailers, NGOs, and researchers to score product formulations."""
    prod = ProductRecord(
        product_id="b2b_eval",
        barcode="0000000000000",
        name=req.product_name,
        brand=req.brand,
        category=req.category,
        sub_category="general",
        ingredients_raw=req.raw_ocr_text,
        front_of_pack_claims=req.front_of_pack_claims,
        source="b2b_api",
    )
    return analyze_product_complete(prod, _to_profile(req.profile))


# Mount frontend PWA if present
_FRONTEND_DIR = Path(__file__).resolve().parents[2] / "frontend"
if _FRONTEND_DIR.exists():
    app.mount("/", StaticFiles(directory=str(_FRONTEND_DIR), html=True), name="frontend")
