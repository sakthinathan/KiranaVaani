import base64
from types import SimpleNamespace
from unittest.mock import MagicMock

import pytest
from fastapi.testclient import TestClient

from backend.core.voice_validator import validate_pro_voice_language
from backend.database import db_session, init_db
from backend.main import create_app
from backend.models.seed import seed_database
from backend.services.lab_service import run_chunking_stress_suite
from backend.utils.error_handler import SarvamServiceError


@pytest.fixture()
def temp_db(tmp_path, monkeypatch):
    db_file = tmp_path / "day4_test.db"
    monkeypatch.setenv("DATABASE_URL", f"sqlite:///{db_file}")
    monkeypatch.setenv("SARVAM_API_KEY", "test-key-for-mocked-clients")
    from backend.config import get_settings
    get_settings.cache_clear()
    init_db(str(db_file))
    with db_session(str(db_file)) as conn:
        seed_database(conn)
    return str(db_file)


def test_pro_voice_validator():
    validate_pro_voice_language("gokul_ta_narration", "ta-IN")
    validate_pro_voice_language("ritu_hi_customer_warm", "hi-IN")
    validate_pro_voice_language("ishita_enhi_customer_expressive", "en-IN")
    validate_pro_voice_language("ishita_enhi_customer_expressive", "hi-IN")

    # Flash-only Tamil voices excluded from Pro must raise 422
    with pytest.raises(SarvamServiceError) as exc1:
        validate_pro_voice_language("nila_ta_customer", "ta-IN")
    assert exc1.value.status_code == 422

    # Language mismatch must raise 422
    with pytest.raises(SarvamServiceError) as exc2:
        validate_pro_voice_language("ishita_hi_ads_informal", "ta-IN")
    assert exc2.value.status_code == 422


def test_chunking_stress_suite():
    suite = run_chunking_stress_suite("<happy>வணக்கம்! [LAUGH] Surf Excel 1kg.</happy>")
    assert suite["suite_passed"] is True
    assert len(suite["results"]) == 7
    for r in suite["results"]:
        assert r["within_500_limit"] is True


def test_lab_session_lifecycle_rating_export_and_delete(temp_db, monkeypatch):
    fake_wav = base64.b64encode(b"RIFFfakewavdata").decode("ascii")
    counter = {"n": 0}

    def _fake_convert(**kwargs):
        counter["n"] += 1
        return SimpleNamespace(
            request_id=f"lab_req_{counter['n']}",
            audios=[fake_wav],
            warnings=["Minor pause"] if counter["n"] == 2 else [],
        )

    mock_client = MagicMock()
    mock_client.text_to_speech.convert.side_effect = _fake_convert
    monkeypatch.setattr("backend.services.bulbul.get_sarvam_client", lambda: mock_client)

    app = create_app()
    with TestClient(app) as client:
        # Create 2-take session
        res = client.post(
            "/api/lab/sessions",
            json={
                "test_name": "Surf Excel Pronunciation Test",
                "test_category": "pronunciation",
                "language_code": "hi-IN",
                "speaker": "ritu_hi_customer_warm",
                "script_text": "<happy>दो केस Surf Excel 1kg तुरंत भेजें।</happy>",
                "takes_count": 2,
                "output_format": "wav",
            },
        )
        assert res.status_code == 200
        session = res.json()
        sid = session["id"]
        assert len(session["takes"]) == 2
        assert session["takes"][0]["request_ids"] == ["lab_req_1"]
        assert session["takes"][1]["request_ids"] == ["lab_req_2"]

        # Rate Take 1 and mark preferred (Take 2 stays unrated)
        rated = client.post(
            f"/api/lab/sessions/{sid}/rate",
            json={
                "take_number": 1,
                "pronunciation_score": 5,
                "naturalness_score": 4,
                "emotion_score": 5,
                "brand_score": 5,
                "overall_score": 5,
                "listened": True,
                "mark_preferred": True,
            },
        )
        assert rated.status_code == 200
        assert rated.json()["preferred_take"] == 1

        # Add comment & structured feedback
        fb = client.post(
            f"/api/lab/sessions/{sid}/comments",
            json={
                "take_number": 1,
                "comment": "Clear Surf Excel pronunciation.",
                "expected_behavior": "Natural brand emphasis",
                "observed_behavior": "Pronounced clearly",
                "severity": "low",
            },
        )
        assert fb.status_code == 200

        # Export Markdown report
        exp = client.get(f"/api/lab/sessions/{sid}/export")
        assert exp.status_code == 200
        md = exp.text
        assert "Sarvam Bulbul v4 Pro — Beta Tester Feedback Report" in md
        assert "lab_req_1" in md
        assert "Manually Rated" in md
        assert "Generated Only (Not Yet Listened)" in md
        assert "Clear Surf Excel pronunciation." in md

        # List & Delete session
        listed = client.get("/api/lab/sessions")
        assert listed.status_code == 200
        assert any(s["id"] == sid for s in listed.json()["sessions"])

        deleted = client.delete(f"/api/lab/sessions/{sid}")
        assert deleted.status_code == 200
        assert client.get(f"/api/lab/sessions/{sid}").status_code == 404


def test_lab_session_missing_credentials(tmp_path, monkeypatch):
    db_file = tmp_path / "day4_nokey.db"
    monkeypatch.setenv("DATABASE_URL", f"sqlite:///{db_file}")
    monkeypatch.setenv("SARVAM_API_KEY", "")
    from backend.config import get_settings
    get_settings.cache_clear()

    app = create_app()
    with TestClient(app) as client:
        res = client.post(
            "/api/lab/sessions",
            json={
                "test_name": "No Key Test",
                "language_code": "hi-IN",
                "speaker": "ritu_hi_customer_warm",
                "script_text": "नमस्ते",
                "takes_count": 1,
            },
        )
        assert res.status_code == 200
        assert res.json()["status"] == "failed"
        assert res.json()["takes"][0]["http_status"] == 403


def test_integrations_registry_endpoint(temp_db):
    app = create_app()
    with TestClient(app) as client:
        r = client.get("/api/integrations")
        assert r.status_code == 200
        data = r.json()
        assert data["total_count"] == 11
        statuses = {p["id"]: p["status"] for p in data["products"]}
        assert statuses["bulbul_v4_pro"] == "LIVE_VERIFIED"
        assert statuses["dictate"] == "DISCOVERY"
        assert statuses["voice_agents"] == "PLANNED"
        assert statuses["cowork"] == "PLANNED"
        assert statuses["token_factory"] == "PLANNED"
