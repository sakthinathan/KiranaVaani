import io
import json
import os
from types import SimpleNamespace
from unittest.mock import MagicMock

import pytest
from fastapi.testclient import TestClient

from backend.core.order_engine import resolve_order_items
from backend.core.order_parser import parse_order_text_deterministic
from backend.core.pricing import calculate_line_pricing, calculate_order_totals
from backend.core.sku_matcher import load_catalog, match_sku
from backend.core.unit_converter import convert_to_base_units
from backend.database import db_session, init_db
from backend.main import create_app
from backend.models.seed import seed_database


@pytest.fixture()
def temp_db(tmp_path, monkeypatch):
    db_file = tmp_path / "day2_test.db"
    monkeypatch.setenv("DATABASE_URL", f"sqlite:///{db_file}")
    monkeypatch.setenv("SARVAM_API_KEY", "test-key-for-mocked-clients")
    from backend.config import get_settings
    get_settings.cache_clear()
    init_db(str(db_file))
    with db_session(str(db_file)) as conn:
        seed_database(conn)
    return str(db_file)


def test_sku_alias_matching(temp_db):
    with db_session(temp_db) as conn:
        catalog = load_catalog(conn)
        p1, status1, _, _ = match_sku("சர்ப் எக்செல்", catalog)
        assert status1 == "matched"
        assert p1["sku_code"] == "FMCG-001"

        p2, status2, _, _ = match_sku("पारले जी", catalog)
        assert status2 == "matched"
        assert p2["sku_code"] == "FMCG-002"

        p3, status3, _, _ = match_sku("ignored", catalog, explicit_sku_code="FMCG-005")
        assert status3 == "matched"
        assert p3["sku_code"] == "FMCG-005"


def test_unit_conversions_and_missing_pack():
    units, rev, _ = convert_to_base_units(2, "case", "packet", units_per_case=12, units_per_box=12)
    assert units == 24 and rev is False

    units2, rev2, _ = convert_to_base_units(3, "box", "packet", units_per_case=24, units_per_box=12)
    assert units2 == 36 and rev2 is False

    units3, rev3, reason = convert_to_base_units(2, "case", "packet", units_per_case=None, units_per_box=12)
    assert units3 == 0 and rev3 is True and "Missing units_per_case" in reason


def test_gst_calculations():
    line1 = calculate_line_pricing(normalized_units=24, unit_price=195.0, gst_rate=18.0)
    assert line1["line_subtotal"] == 4680.0
    assert line1["line_gst"] == 842.4
    assert line1["line_total"] == 5522.4

    line2 = calculate_line_pricing(normalized_units=10, unit_price=28.0, gst_rate=0.0)
    assert line2["line_gst"] == 0.0
    assert line2["line_total"] == 280.0

    totals = calculate_order_totals([line1, line2])
    assert totals["subtotal"] == 4960.0
    assert totals["gst_total"] == 842.4
    assert totals["grand_total"] == 5802.4


def test_unknown_sku_and_missing_quantity_require_review(temp_db):
    with db_session(temp_db) as conn:
        res_unknown = resolve_order_items(
            conn=conn,
            items_input=[{"product_name": "XYZ NonExistent Detergent 9kg", "quantity": 2, "unit": "packet"}],
        )
        assert res_unknown["needs_manual_review"] is True
        assert res_unknown["workflow_status"] == "NEEDS_REVIEW"
        assert res_unknown["items"][0]["match_status"] == "unmatched"

        res_missing_qty = resolve_order_items(
            conn=conn,
            items_input=[{"product_name": "Surf Excel 1kg", "quantity": None, "unit": "case"}],
        )
        assert res_missing_qty["needs_manual_review"] is True
        assert res_missing_qty["items"][0]["match_status"] == "missing_quantity"


def test_deterministic_parser():
    parsed = parse_order_text_deterministic("2 case Surf Excel 1kg, 5 box Parle-G, Tata Salt 1kg")
    assert len(parsed) == 3
    assert parsed[0]["quantity"] == 2.0 and parsed[0]["unit"] == "case"
    assert parsed[2]["quantity"] is None  # Never invents missing quantity


def test_order_crud_idempotency_and_confirmation_guard(temp_db):
    app = create_app()
    with TestClient(app) as client:
        # Cannot confirm an order with unmatched SKU
        bad_confirm = client.post(
            "/api/orders",
            json={
                "store_id": 1,
                "distributor_id": 1,
                "items": [{"product_name": "Unknown Item 999", "quantity": 2, "unit": "packet"}],
                "confirmed": True,
            },
        )
        assert bad_confirm.status_code == 422

        # Create valid confirmed order with idempotency_key
        payload = {
            "store_id": 1,
            "distributor_id": 1,
            "source_type": "manual",
            "source_language": "ta-IN",
            "items": [
                {"sku_code": "FMCG-001", "product_name": "Surf Excel Quick Wash 1kg", "quantity": 1, "unit": "case"},
                {"sku_code": "FMCG-005", "product_name": "Tata Salt Vacuum Evaporated 1kg", "quantity": 5, "unit": "packet"},
            ],
            "confirmed": True,
            "idempotency_key": "idem-test-001",
        }
        r1 = client.post("/api/orders", json=payload)
        assert r1.status_code == 200
        o1 = r1.json()
        assert o1["status"] == "CONFIRMED"

        # Duplicate submission returns same order
        r2 = client.post("/api/orders", json=payload)
        assert r2.status_code == 200
        assert r2.json()["id"] == o1["id"]
        assert r2.json()["duplicate_prevented"] is True

        # Update order items via PUT
        upd = client.put(
            f"/api/orders/{o1['id']}",
            json={
                "items": [
                    {"sku_code": "FMCG-001", "product_name": "Surf Excel Quick Wash 1kg", "quantity": 2, "unit": "case"}
                ],
                "confirmed": True,
            },
        )
        assert upd.status_code == 200
        assert upd.json()["grand_total"] == 5522.4


def test_mocked_document_ai_extract(temp_db, monkeypatch):
    mock_client = MagicMock()
    mock_client.doc_ai.extract.return_value = SimpleNamespace(job_id="job_doc_123", status="pending")
    mock_client.doc_ai.get_status.return_value = SimpleNamespace(job_id="job_doc_123", status="completed")
    mock_client.doc_ai.get_results.return_value = SimpleNamespace(
        result={
            "items": [
                {"raw_text": "Surf Excel 1kg - 2 case", "product_name": "Surf Excel 1kg", "quantity": 2, "unit": "case", "confidence": 0.94},
                {"raw_text": "Parle-G", "product_name": "Parle-G", "quantity": None, "unit": "box", "confidence": 0.72},
            ],
            "notes": ["Deliver before 10 AM"],
        }
    )
    monkeypatch.setattr("backend.services.document_ai.get_sarvam_client", lambda: mock_client)

    app = create_app()
    with TestClient(app) as client:
        resp = client.post(
            "/api/documents/extract",
            files={"file": ("chit.jpg", b"fake-jpeg-bytes", "image/jpeg")},
            data={"source_language": "ta-IN", "source_type": "handwritten"},
        )
        assert resp.status_code == 200
        data = resp.json()
        assert data["job_id"] == "job_doc_123"
        assert len(data["items"]) == 2
        assert data["items"][1]["needs_review"] is True
        assert data["requires_review"] is True


def test_mocked_saaras_transcribe(temp_db, monkeypatch):
    mock_client = MagicMock()
    mock_client.speech_to_text.transcribe.return_value = SimpleNamespace(
        request_id="stt_req_456",
        transcript="Two packets Surf Excel one kg, three boxes Parle G",
        language_code="ta-IN",
        language_probability=0.91,
    )
    monkeypatch.setattr("backend.services.saaras.get_sarvam_client", lambda: mock_client)

    app = create_app()
    with TestClient(app) as client:
        resp = client.post(
            "/api/audio/transcribe",
            files={"file": ("order.wav", b"RIFFfakewav", "audio/wav")},
            data={"language_code": "ta-IN", "mode": "codemix"},
        )
        assert resp.status_code == 200
        data = resp.json()
        assert data["request_id"] == "stt_req_456"
        assert "Surf Excel" in data["transcript"]


def test_mocked_sarvam_105b_resolve(temp_db, monkeypatch):
    mock_client = MagicMock()
    mock_client.chat.completions.return_value = SimpleNamespace(
        id="chat_105b_789",
        choices=[
            SimpleNamespace(
                message=SimpleNamespace(
                    content=json.dumps(
                        {
                            "items": [
                                {"raw_text": "2 case Surf Excel", "product_name": "Surf Excel Quick Wash 1kg", "quantity": 2, "unit": "case", "ambiguous": False}
                            ],
                            "native_summary": "2 केस सर्फ एक्सेल 1 किलो",
                        }
                    )
                )
            )
        ],
    )
    monkeypatch.setattr("backend.services.sarvam_105b.get_sarvam_client", lambda: mock_client)

    app = create_app()
    with TestClient(app) as client:
        resp = client.post(
            "/api/orders/resolve",
            json={
                "store_id": 1,
                "source_language": "hi-IN",
                "raw_text": "2 case Surf Excel bhej do",
                "use_sarvam_105b": True,
            },
        )
        assert resp.status_code == 200
        data = resp.json()
        assert data["llm_model_used"] == "sarvam-105b"
        assert data["llm_request_id"] == "chat_105b_789"
        assert data["grand_total"] == 5522.4


@pytest.mark.skipif(
    not os.getenv("SARVAM_API_KEY") or os.getenv("SARVAM_API_KEY") == "your_sarvam_api_key_here",
    reason="Live SARVAM_API_KEY not configured",
)
def test_live_sarvam_105b_smoke(temp_db):
    from backend.services.sarvam_105b import interpret_order_with_sarvam_105b
    with db_session(temp_db) as conn:
        catalog = load_catalog(conn)
        res = interpret_order_with_sarvam_105b("2 case Surf Excel 1kg", catalog, "hi-IN")
        assert len(res["items"]) >= 1
