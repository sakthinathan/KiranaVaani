from types import SimpleNamespace
from unittest.mock import MagicMock

import pytest
from fastapi.testclient import TestClient

from backend.core.decision_router import route_decision
from backend.database import db_session, init_db
from backend.main import create_app
from backend.models.seed import seed_database


@pytest.fixture()
def temp_db(tmp_path, monkeypatch):
    db_file = tmp_path / "day3_test.db"
    monkeypatch.setenv("DATABASE_URL", f"sqlite:///{db_file}")
    monkeypatch.setenv("SARVAM_API_KEY", "test-key-for-mocked-clients")
    from backend.config import get_settings
    get_settings.cache_clear()
    init_db(str(db_file))
    with db_session(str(db_file)) as conn:
        seed_database(conn)
    return str(db_file)


def test_decision_router_rules():
    high = route_decision("high", 0.88, 0.2, 44500.0, 50000.0, 24, False)
    assert high["recommended_strategy"] == "polite_firm_payment_reminder"
    assert high["recommended_voice"] == "roopa_hi_recovery"
    assert high["requires_human_review"] is True

    vip = route_decision("low", 0.05, 0.2, 8200.0, 60000.0, 0, True)
    assert vip["recommended_strategy"] == "vip_festive_promotion"
    assert vip["recommended_voice"] == "ishita_hi_ads_informal"
    assert vip["requires_human_review"] is False

    urgent = route_decision("low", 0.05, 0.82, 5000.0, 50000.0, 0, False, urgent_requested=True)
    assert urgent["recommended_strategy"] == "priority_warehouse_dispatch"
    assert urgent["urgency_classification"] == "high"


def test_prism_missing_credentials_and_invalid_store(tmp_path, monkeypatch):
    db_file = tmp_path / "day3_nokey.db"
    monkeypatch.setenv("DATABASE_URL", f"sqlite:///{db_file}")
    monkeypatch.setenv("SARVAM_API_KEY", "")
    from backend.config import get_settings
    get_settings.cache_clear()

    app = create_app()
    with TestClient(app) as client:
        r = client.post("/api/prism/assess", json={"store_id": 1, "order_amount": 5000})
        assert r.status_code == 403

        r404 = client.post("/api/prism/assess", json={"store_id": 999, "order_amount": 5000})
        assert r404.status_code == 404


def test_mocked_prism_assess_and_retrieve(temp_db, monkeypatch):
    mock_client = MagicMock()
    mock_client.decisions.create.return_value = SimpleNamespace(
        model_dump=lambda: {
            "model": "sarvam-prism",
            "answers": {
                "credit_risk": {"type": "choice", "choice": "high", "confidence": 0.85, "probabilities": {"low": 0.05, "medium": 0.1, "high": 0.85}},
                "order_urgency": {"type": "noul", "noul": 0.35},
            },
        }
    )
    monkeypatch.setattr("backend.services.prism.get_sarvam_client", lambda: mock_client)

    app = create_app()
    with TestClient(app) as client:
        r = client.post("/api/prism/assess", json={"store_id": 2, "order_id": 1, "order_amount": 8055.8})
        assert r.status_code == 200
        data = r.json()
        assert data["credit_risk"]["probability"] == 0.85
        assert data["urgency"]["probability"] == 0.35
        assert data["recommended_strategy"] == "polite_firm_payment_reminder"
        assert data["requires_human_review"] is True

        g = client.get("/api/prism/assessments/1")
        assert g.status_code == 200
        assert len(g.json()["assessments"]) == 1


def test_mayura_validation_and_code_preservation(temp_db, monkeypatch):
    mock_client = MagicMock()
    mock_client.text.translate.return_value = SimpleNamespace(
        request_id="mayura_req_1",
        translated_text="स्टोर: श्री मुरुगन स्टोर्स | 24x सर्फ एक्सेल 1kg (KVTOKEN0END) ऑर्डर KVTOKEN1END",
    )
    monkeypatch.setattr("backend.services.mayura.get_sarvam_client", lambda: mock_client)

    app = create_app()
    with TestClient(app) as client:
        bad = client.post(
            "/api/translate",
            json={"text": "Hello", "source_language": "fr-FR", "target_language": "hi-IN"},
        )
        assert bad.status_code == 400

        ok = client.post(
            "/api/translate",
            json={
                "text": "Store: Sri Murugan Stores | 24x Surf Excel 1kg (FMCG-001) Order ORD-2026-0001",
                "source_language": "ta-IN",
                "target_language": "hi-IN",
                "order_id": 1,
            },
        )
        assert ok.status_code == 200
        data = ok.json()
        assert "FMCG-001" in data["translated_text"]
        assert "ORD-2026-0001" in data["translated_text"]
        assert data["request_id"] == "mayura_req_1"

        hist = client.get("/api/translations/1")
        assert hist.status_code == 200
        assert len(hist.json()["translations"]) == 1


def test_warehouse_ticket_lifecycle_and_security(temp_db, monkeypatch):
    mock_client = MagicMock()
    mock_client.text.translate.return_value = SimpleNamespace(
        request_id="mayura_tkt_1",
        translated_text="24x Surf Excel 1kg (KVTOKEN0END) तैयार रखें",
    )
    monkeypatch.setattr("backend.services.mayura.get_sarvam_client", lambda: mock_client)

    app = create_app()
    with TestClient(app) as client:
        created = client.post(
            "/api/warehouse/tickets",
            json={"order_id": 1, "target_language": "hi-IN", "translate_notes": True, "run_prism": False},
        )
        assert created.status_code == 200
        tkt = created.json()
        t_id = tkt["id"]
        assert tkt["status"] == "TRANSLATED"
        assert len(tkt["items"]) == 2

        # Cross-distributor access blocked
        forbidden = client.put(
            f"/api/warehouse/tickets/{t_id}/status",
            json={"status": "ACCEPTED", "distributor_id": 2},
        )
        assert forbidden.status_code == 403

        # Invalid jump from TRANSLATED -> COMPLETED
        invalid = client.put(
            f"/api/warehouse/tickets/{t_id}/status",
            json={"status": "COMPLETED", "distributor_id": 1},
        )
        assert invalid.status_code == 422

        # Valid reply + status transitions
        reply = client.post(
            f"/api/warehouse/tickets/{t_id}/response",
            json={
                "distributor_id": 1,
                "action": "accept",
                "response_text": "Order accepted, dispatching tomorrow morning.",
                "translate_to_store_lang": True,
                "generate_audio": False,
            },
        )
        assert reply.status_code == 200
        assert reply.json()["status"] == "ACCEPTED"
        assert len(reply.json()["responses"]) == 1

        disp = client.put(
            f"/api/warehouse/tickets/{t_id}/status",
            json={"status": "DISPATCHED", "distributor_id": 1},
        )
        assert disp.status_code == 200
        assert disp.json()["status"] == "DISPATCHED"


def test_broadcast_persistence_and_language_check(temp_db, monkeypatch):
    import base64
    fake_wav = base64.b64encode(b"RIFFfakewavbytes").decode("ascii")
    mock_client = MagicMock()
    mock_client.text_to_speech.convert.return_value = SimpleNamespace(
        request_id="bulbul_bcast_1",
        audios=[fake_wav],
        warnings=[],
    )
    monkeypatch.setattr("backend.services.bulbul.get_sarvam_client", lambda: mock_client)

    app = create_app()
    with TestClient(app) as client:
        # Incompatible speaker for ta-IN
        bad = client.post(
            "/api/broadcasts",
            json={
                "title": "Mismatch",
                "scenario": "festive",
                "language_code": "ta-IN",
                "speaker": "ishita_hi_ads_informal",
                "script_text": "வணக்கம்",
            },
        )
        assert bad.status_code == 422

        ok = client.post(
            "/api/broadcasts",
            json={
                "title": "Diwali Offer",
                "scenario": "festive",
                "store_id": 3,
                "language_code": "hi-IN",
                "speaker": "ishita_hi_ads_informal",
                "script_text": "<happy>नमस्ते! दिवाली ऑफर शुरू हो गया है।</happy>",
            },
        )
        assert ok.status_code == 200
        b = ok.json()
        assert b["title"] == "Diwali Offer"
        assert len(b["audio_urls"]) == 1
        assert b["request_ids"] == ["bulbul_bcast_1"]

        listed = client.get("/api/broadcasts")
        assert listed.status_code == 200
        assert len(listed.json()["broadcasts"]) == 1

        single = client.get(f"/api/broadcasts/{b['id']}")
        assert single.status_code == 200
        assert single.json()["audio_urls"] == b["audio_urls"]
