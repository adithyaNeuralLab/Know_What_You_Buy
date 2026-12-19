#!/usr/bin/env python3
"""Zero-dependency local HTTP server for Know What You Buy (API v1 + Mobile-First PWA).

Use this when running without installing FastAPI/Uvicorn, or use `uvicorn app.main:app`
inside `backend/` for full ASGI production deployment.
"""
from __future__ import annotations

import json
import mimetypes
import sys
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any, Dict
from urllib.parse import parse_qs, urlparse

BACKEND_DIR = Path(__file__).resolve().parent
FRONTEND_DIR = BACKEND_DIR.parent / "frontend"
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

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


def _make_profile(raw: Dict[str, Any] | None) -> UserProfile:
    if not raw:
        return UserProfile()
    allowed = {k: v for k, v in raw.items() if k in UserProfile.__dataclass_fields__}
    return UserProfile(**allowed)


class KwybHandler(BaseHTTPRequestHandler):
    def _send_json(self, payload: Dict[str, Any], status: int = 200) -> None:
        data = json.dumps(payload, ensure_ascii=False).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(data)))
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Access-Control-Allow-Methods", "GET, POST, DELETE, OPTIONS")
        self.send_header("Access-Control-Allow-Headers", "Content-Type")
        self.end_headers()
        self.wfile.write(data)

    def _read_json(self) -> Dict[str, Any]:
        length = int(self.headers.get("Content-Length", "0"))
        if length == 0:
            return {}
        return json.loads(self.rfile.read(length).decode("utf-8"))

    def do_OPTIONS(self) -> None:
        self.send_response(HTTPStatus.NO_CONTENT)
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Access-Control-Allow-Methods", "GET, POST, DELETE, OPTIONS")
        self.send_header("Access-Control-Allow-Headers", "Content-Type")
        self.end_headers()

    def do_GET(self) -> None:
        parsed = urlparse(self.path)
        path = parsed.path
        qs = parse_qs(parsed.query)

        if path == "/health":
            self._send_json({
                "status": "ok",
                "service": "know-what-you-buy-demo-server",
                "kb_version": KB_VERSION,
                "kb_last_audited": KB_LAST_AUDITED,
            })
            return

        if path == "/api/v1/products":
            cat = qs.get("category", [None])[0]
            items = list_all_products()
            if cat and cat != "all":
                items = [p for p in items if p.category == cat]
            self._send_json({"count": len(items), "products": [p.to_dict() for p in items]})
            return

        if path == "/api/v1/recalls":
            jur = qs.get("jurisdiction", ["ALL"])[0]
            cat = qs.get("category", ["all"])[0]
            feed = get_recalls_feed(jurisdiction=jur, category=cat)
            self._send_json({"count": len(feed), "notices": feed})
            return

        if path == "/api/v1/kb/ingredients":
            q = (qs.get("q", [""])[0]).lower()
            entries = get_knowledge_base()
            if q:
                entries = [
                    e for e in entries
                    if q in e.canonical_name.lower()
                    or (e.e_number and q in e.e_number.lower())
                    or any(q in s.lower() for s in e.synonyms)
                ]
            self._send_json({
                "kb_version": KB_VERSION,
                "count": len(entries),
                "ingredients": [e.to_dict() for e in entries],
                "disclaimer": MEDICAL_DISCLAIMER,
            })
            return

        # Serve static frontend files
        rel = "index.html" if path in ("/", "") else path.lstrip("/")
        file_path = (FRONTEND_DIR / rel).resolve()
        if str(file_path).startswith(str(FRONTEND_DIR.resolve())) and file_path.is_file():
            ctype, _ = mimetypes.guess_type(str(file_path))
            data = file_path.read_bytes()
            self.send_response(200)
            self.send_header("Content-Type", ctype or "application/octet-stream")
            self.send_header("Content-Length", str(len(data)))
            self.end_headers()
            self.wfile.write(data)
            return

        self._send_json({"error": "Not found"}, status=404)

    def do_POST(self) -> None:
        path = urlparse(self.path).path
        try:
            body = self._read_json()
        except ValueError:
            self._send_json({"error": "Invalid JSON body"}, status=400)
            return

        if path == "/api/v1/scan/barcode":
            lookup = lookup_barcode(body.get("barcode", ""), allow_live_remote=bool(body.get("allow_live_remote", False)))
            if not lookup["found"] or lookup["product"] is None:
                self._send_json({
                    "lookup": {k: v for k, v in lookup.items() if k != "product"},
                    "analysis": None,
                    "message": "Product not found. Switch to Label Photo OCR or Crowdsource submission.",
                })
                return
            analysis = analyze_product_complete(lookup["product"], _make_profile(body.get("profile")))
            self._send_json({"lookup": {k: v for k, v in lookup.items() if k != "product"}, "analysis": analysis})
            return

        if path == "/api/v1/scan/ocr":
            ocr_res = run_ocr_pipeline(
                body.get("raw_ocr_text", ""),
                image_metadata=body.get("image_metadata"),
                detected_language=body.get("detected_language", "en"),
            )
            prod = ProductRecord(
                product_id="ocr_transient",
                barcode="0000000000000",
                name=body.get("product_name", "Scanned Label"),
                brand=body.get("brand", "Unknown"),
                category=body.get("category", "food"),
                sub_category="general",
                ingredients_raw=ocr_res["repaired_ingredients_text"],
                front_of_pack_claims=body.get("front_of_pack_claims", []),
                source="ocr_label_upload",
            )
            analysis = analyze_product_complete(prod, _make_profile(body.get("profile")))
            self._send_json({"ocr": ocr_res, "analysis": analysis})
            return

        if path == "/api/v1/compare":
            pids = body.get("product_ids", [])
            prods = [p for pid in pids if (p := (find_product_by_id(pid) or find_product_by_barcode(pid)))]
            if len(prods) < 2:
                self._send_json({"error": "Provide at least 2 valid product_ids"}, status=400)
                return
            self._send_json(compare_products(prods, _make_profile(body.get("profile"))))
            return

        if path == "/api/v1/shelf/exposure":
            pids = body.get("product_ids", [])
            prods = [p for pid in pids if (p := (find_product_by_id(pid) or find_product_by_barcode(pid)))]
            self._send_json(analyze_shelf_exposure(prods, _make_profile(body.get("profile"))))
            return

        if path == "/api/v1/assistant/ask":
            prod = None
            if body.get("product_id"):
                prod = find_product_by_id(body["product_id"])
            elif body.get("barcode"):
                prod = find_product_by_barcode(body["barcode"])
            self._send_json(answer_grounded_question(body.get("question", ""), product=prod, profile=_make_profile(body.get("profile"))))
            return

        if path == "/api/v1/crowdsource/product":
            self._send_json(submit_missing_product(body), status=201)
            return

        if path == "/api/v1/feedback/error":
            self._send_json(submit_error_report(body), status=201)
            return

        if path == "/api/v1/privacy/consent":
            self._send_json(record_privacy_consent(body.get("user_id", "anon"), bool(body.get("consent_health_processing", True)), bool(body.get("on_device_only", False))))
            return

        self._send_json({"error": "Endpoint not found"}, status=404)

    def do_DELETE(self) -> None:
        path = urlparse(self.path).path
        if path.startswith("/api/v1/privacy/erase/"):
            uid = path.split("/")[-1]
            self._send_json(erase_user_data(uid))
            return
        self._send_json({"error": "Not found"}, status=404)


def run(host: str = "127.0.0.1", port: int = 8000) -> None:
    server = ThreadingHTTPServer((host, port), KwybHandler)
    print(f"Know What You Buy server listening at http://{host}:{port}")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()


if __name__ == "__main__":
    run()
