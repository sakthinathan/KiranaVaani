import base64
import json
from types import SimpleNamespace
from unittest.mock import MagicMock

import pytest
from fastapi.testclient import TestClient

from backend.database import db_session, init_db
from backend.main import create_app
from backend.models.seed import seed_database


@pytest.fixture()
def temp_db_auth(tmp_path, monkeypatch):
    db_file = tmp_path / "day5_auth.db"
    monkeypatch.setenv("DATABASE_URL", f"sqlite:///{db_file}")
    monkeypatch.setenv("SARVAM_API_KEY", "test-key-for-mocked-clients")
    monkeypatch.setenv("AUTH_ENFORCED", "true")
    monkeypatch.setenv("AUTH_SECRET_KEY", "test-secret-key-for-day5")
    monkeypatch.setenv("ADMIN_PASSWORD", "TestAdmin@2026Strong")
    from backend.config import get_settings
    get_settings.cache_clear()
    init_db(str(db_file))
    with db_session(str(db_file)) as conn:
        seed_database(conn)
    return str(db_file)


def test_auth_enforcement_ownership_and_correlation_id(temp_db_auth, monkeypatch):
    fake_wav = base64.b64encode(b"RIFFfakewav").decode("ascii")
    mock_client = MagicMock()
    mock_client.text_to_speech.convert.return_value = SimpleNamespace(
        request_id="auth_tts_1",
        audios=[fake_wav],
        warnings=[],
    )
    monkeypatch.setattr("backend.services.bulbul.get_sarvam_client", lambda: mock_client)

    app = create_app()
    with TestClient(app) as client:
        # Unauthenticated private route -> 401
        r_unauth = client.get("/api/lab/sessions")
        assert r_unauth.status_code == 401
        assert "X-Correlation-ID" in r_unauth.headers

        # Login as tester_1 and distributor_1
        t_tok = client.post("/api/auth/demo-login", json={"account_id": "tester_1"}).json()["access_token"]
        d_tok = client.post("/api/auth/demo-login", json={"account_id": "distributor_1"}).json()["access_token"]

        # tester_1 creates a session
        created = client.post(
            "/api/lab/sessions",
            headers={"Authorization": f"Bearer {t_tok}", "X-Correlation-ID": "corr-day5-123"},
            json={
                "test_name": "Owned Session",
                "language_code": "hi-IN",
                "speaker": "ritu_hi_customer_warm",
                "script_text": "नमस्ते",
                "takes_count": 1,
            },
        )
        assert created.status_code == 200
        assert created.headers["X-Correlation-ID"] == "corr-day5-123"
        sid = created.json()["id"]
        audio_url = created.json()["takes"][0]["audio_urls"][0]

        # Audio file requires auth, works with ?token=
        assert client.get(audio_url).status_code == 401
        assert client.get(f"{audio_url}?token={t_tok}").status_code == 200

        # distributor_1 cannot access or delete tester_1's session
        assert client.get(
            f"/api/lab/sessions/{sid}",
            headers={"Authorization": f"Bearer {d_tok}"},
        ).status_code == 403
        assert client.delete(
            f"/api/lab/sessions/{sid}",
            headers={"Authorization": f"Bearer {d_tok}"},
        ).status_code == 403

        # tester_1 can export with ?token=
        exp = client.get(f"/api/lab/sessions/{sid}/export?token={t_tok}")
        assert exp.status_code == 200


def test_lab_partial_failure_preserves_successful_takes(temp_db_auth, monkeypatch):
    fake_wav = base64.b64encode(b"RIFFfakewav").decode("ascii")
    calls = {"count": 0}

    def _flaky_tts(**kwargs):
        calls["count"] += 1
        if calls["count"] == 1:
            return SimpleNamespace(request_id="ok_take_1", audios=[fake_wav], warnings=[])
        raise RuntimeError("Simulated unexpected crash on take 2")

    mock_client = MagicMock()
    mock_client.text_to_speech.convert.side_effect = _flaky_tts
    monkeypatch.setattr("backend.services.bulbul.get_sarvam_client", lambda: mock_client)

    app = create_app()
    with TestClient(app) as client:
        tok = client.post("/api/auth/demo-login", json={"account_id": "tester_1"}).json()["access_token"]
        res = client.post(
            "/api/lab/sessions",
            headers={"Authorization": f"Bearer {tok}"},
            json={
                "test_name": "Partial Failure Test",
                "language_code": "hi-IN",
                "speaker": "ritu_hi_customer_warm",
                "script_text": "नमस्ते",
                "takes_count": 2,
            },
        )
        assert res.status_code == 200
        data = res.json()
        assert data["status"] == "completed"
        assert data["takes"][0]["status"] == "completed"
        assert data["takes"][0]["request_ids"] == ["ok_take_1"]
        assert data["takes"][1]["status"] == "failed"
        assert data["takes"][1]["http_status"] == 500


def test_full_end_to_end_kirana_to_distributor_workflow(temp_db_auth, monkeypatch):
    fake_wav = base64.b64encode(b"RIFFfakewav").decode("ascii")
    mock_client = MagicMock()
    mock_client.speech_to_text.transcribe.return_value = SimpleNamespace(
        request_id="e2e_stt_1",
        transcript="2 case Surf Excel 1kg, 5 box Parle-G",
        language_code="ta-IN",
        language_probability=0.95,
    )
    mock_client.chat.completions.return_value = SimpleNamespace(
        id="e2e_105b_1",
        choices=[
            SimpleNamespace(
                message=SimpleNamespace(
                    content=json.dumps(
                        {
                            "items": [
                                {"raw_text": "2 case Surf Excel 1kg", "product_name": "Surf Excel Quick Wash 1kg", "quantity": 2, "unit": "case", "ambiguous": False},
                                {"raw_text": "5 box Parle-G", "product_name": "Parle-G Gold Biscuits 200g", "quantity": 5, "unit": "box", "ambiguous": False},
                            ],
                            "native_summary": "2 கேஸ் Surf Excel 1kg, 5 பாக்ஸ் Parle-G",
                        }
                    )
                )
            )
        ],
    )
    mock_client.text_to_speech.convert.return_value = SimpleNamespace(
        request_id="e2e_bulbul_1",
        audios=[fake_wav],
        warnings=[],
    )
    mock_client.decisions.create.return_value = SimpleNamespace(
        model_dump=lambda: {
            "model": "sarvam-prism",
            "answers": {
                "credit_risk": {"type": "choice", "choice": "high", "confidence": 0.89, "probabilities": {"low": 0.02, "medium": 0.09, "high": 0.89}},
                "order_urgency": {"type": "noul", "noul": 0.45},
            },
        }
    )
    mock_client.text.translate.return_value = SimpleNamespace(
        request_id="e2e_mayura_1",
        translated_text="स्टोर: कावेरी सुपर मार्ट | 24x Surf Excel 1kg (KVTOKEN0END)",
    )
    monkeypatch.setattr("backend.services.saaras.get_sarvam_client", lambda: mock_client)
    monkeypatch.setattr("backend.services.sarvam_105b.get_sarvam_client", lambda: mock_client)
    monkeypatch.setattr("backend.services.bulbul.get_sarvam_client", lambda: mock_client)
    monkeypatch.setattr("backend.services.prism.get_sarvam_client", lambda: mock_client)
    monkeypatch.setattr("backend.services.mayura.get_sarvam_client", lambda: mock_client)

    app = create_app()
    with TestClient(app) as client:
        tok = client.post(
            "/api/auth/login",
            json={"username": "admin", "password": "TestAdmin@2026Strong"},
        ).json()["access_token"]
        headers = {"Authorization": f"Bearer {tok}"}

        # 1. Saaras transcribes voice order
        stt = client.post(
            "/api/audio/transcribe",
            headers=headers,
            files={"file": ("order.wav", b"RIFFfakewav", "audio/wav")},
            data={"language_code": "ta-IN", "mode": "codemix"},
        )
        assert stt.status_code == 200
        transcript = stt.json()["transcript"]

        # 2. Sarvam 105B + deterministic engine resolves SKUs & GST
        resolved = client.post(
            "/api/orders/resolve",
            headers=headers,
            json={"store_id": 2, "source_language": "ta-IN", "raw_text": transcript, "use_sarvam_105b": True},
        )
        assert resolved.status_code == 200
        res_data = resolved.json()
        assert res_data["workflow_status"] == "READY_FOR_CONFIRMATION"

        # 3. User explicitly confirms order
        order = client.post(
            "/api/orders",
            headers=headers,
            json={
                "store_id": 2,
                "distributor_id": 1,
                "source_type": "voice",
                "source_language": "ta-IN",
                "raw_input_text": transcript,
                "items": [
                    {"sku_code": i["sku_code"], "product_name": i["product_name"], "quantity": i["quantity"], "unit": i["unit"]}
                    for i in res_data["items"]
                ],
                "confirmed": True,
                "idempotency_key": "e2e-day5-001",
            },
        )
        assert order.status_code == 200
        order_id = order.json()["id"]

        # 4. Bulbul generates confirmation audio
        tts = client.post(
            "/api/tts",
            headers=headers,
            json={"text": "<happy>உங்கள் ஆர்டர் உறுதி செய்யப்பட்டது.</happy>", "language_code": "ta-IN", "speaker": "gokul_ta_narration"},
        )
        assert tts.status_code == 200

        # 5. Prism assesses credit & urgency (store 2 is high-risk -> requires_human_review=True)
        prism = client.post(
            "/api/prism/assess",
            headers=headers,
            json={"store_id": 2, "order_id": order_id, "order_amount": order.json()["grand_total"]},
        )
        assert prism.status_code == 200
        assert prism.json()["requires_human_review"] is True

        # 6. Warehouse ticket created & translated via Mayura
        tkt = client.post(
            "/api/warehouse/tickets",
            headers=headers,
            json={"order_id": order_id, "target_language": "hi-IN", "translate_notes": True, "run_prism": False},
        )
        assert tkt.status_code == 200
        tkt_id = tkt.json()["id"]
        assert tkt.json()["status"] == "PENDING_REVIEW"

        # 7. Distributor reviews, replies, and generates Bulbul voice reply
        reply = client.post(
            f"/api/warehouse/tickets/{tkt_id}/response",
            headers=headers,
            json={
                "distributor_id": 1,
                "action": "accept",
                "response_text": "Order accepted, please clear overdue balance soon.",
                "translate_to_store_lang": True,
                "generate_audio": True,
            },
        )
        assert reply.status_code == 200
        assert reply.json()["status"] == "ACCEPTED"
        assert reply.json()["responses"][0]["tts_request_id"] == "e2e_bulbul_1"
