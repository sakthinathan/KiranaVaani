import os
import tempfile
from fastapi.testclient import TestClient

from backend.core.tts_chunker import (
    MAX_BULBUL_PRO_CHARS,
    chunk_text_for_bulbul,
    validate_bulbul_tags,
)
from backend.database import db_session, init_db
from backend.main import create_app
from backend.models.seed import seed_database


def test_validate_supported_tags():
    text = "<happy>Namaste! [LAUGH] Aapka order confirm ho gaya hai.</happy> <whisper>Discount bhi hai.</whisper> [SIGH]"
    res = validate_bulbul_tags(text)
    assert res.valid is True
    assert res.errors == []
    assert "<happy>" in res.emotion_tags_found
    assert "</happy>" in res.emotion_tags_found
    assert "[LAUGH]" in res.sound_tags_found


def test_reject_unsupported_tags():
    res1 = validate_bulbul_tags("<excited>Hello</excited>")
    assert res1.valid is False
    assert "Unsupported emotion tag" in res1.errors[0]

    res2 = validate_bulbul_tags("Hello [CLAP] world")
    assert res2.valid is False
    assert "Unsupported sound tag" in res2.errors[0]


def test_chunking_exact_500_boundary():
    exact_text = "a" * 500
    chunks = chunk_text_for_bulbul(exact_text)
    assert len(chunks) == 1
    assert len(chunks[0]) == 500


def test_chunking_above_500_preserves_and_closes_emotion_tags():
    s1 = "<happy>Namaste Karthik ji, Sri Murugan Stores ke liye aapka Aashirvaad Atta aur Surf Excel ka order confirm ho gaya hai. "
    body = "Aapka saaman packed ho chuka hai aur dispatch ke liye bilkul taiyaar hai. " * 6
    s2 = "Delivery kal subah 9 baje tak pahunch jayegi, dhanyavaad.</happy>"
    full_text = (s1 + body + s2).strip()
    assert len(full_text) > MAX_BULBUL_PRO_CHARS

    chunks = chunk_text_for_bulbul(full_text)
    assert len(chunks) >= 2
    for ch in chunks:
        assert len(ch) <= MAX_BULBUL_PRO_CHARS
    # First chunk should close <happy> since it wasn't closed before the split
    assert chunks[0].startswith("<happy>")
    assert chunks[0].endswith("</happy>")
    # Next chunk should re-open <happy>
    assert chunks[1].startswith("<happy>")


def test_db_schema_and_seed():
    with tempfile.NamedTemporaryFile(suffix=".db") as tmp:
        init_db(tmp.name)
        with db_session(tmp.name) as conn:
            seed_database(conn)
            tables = {
                r[0]
                for r in conn.execute(
                    "SELECT name FROM sqlite_master WHERE type='table'"
                ).fetchall()
            }
            expected_tables = {
                "stores",
                "distributors",
                "products",
                "orders",
                "order_items",
                "khata",
                "broadcasts",
                "translations",
                "prism_assessments",
                "tts_logs",
                "api_logs",
            }
            assert expected_tables.issubset(tables)
            assert conn.execute("SELECT COUNT(*) FROM products").fetchone()[0] == 30
            assert conn.execute("SELECT COUNT(*) FROM stores").fetchone()[0] == 5
            assert conn.execute("SELECT COUNT(*) FROM distributors").fetchone()[0] == 2


def test_api_health_and_tts_validation(tmp_path, monkeypatch):
    db_file = tmp_path / "test_api.db"
    monkeypatch.setenv("DATABASE_URL", f"sqlite:///{db_file}")
    monkeypatch.setenv("SARVAM_API_KEY", "")
    from backend.config import get_settings
    get_settings.cache_clear()

    app = create_app()
    with TestClient(app) as client:
        r = client.get("/health")
        assert r.status_code == 200
        data = r.json()
        assert data["status"] == "ok"
        assert data["bulbul_model"] == "bulbul:v4-pro"
        assert data["database"]["products_seeded"] == 30

        v = client.get("/api/tts/voices")
        assert v.status_code == 200
        assert len(v.json()["voices"]) >= 5

        bad = client.post(
            "/api/tts/preview-chunks",
            json={"text": "<invalid_tag>Test</invalid_tag>", "language_code": "hi-IN", "speaker": "ritu_hi_customer_warm"},
        )
        assert bad.status_code == 422

        # Without API key, /api/tts must return 403 cleanly
        no_key = client.post(
            "/api/tts",
            json={"text": "Namaste", "language_code": "hi-IN", "speaker": "ritu_hi_customer_warm"},
        )
        assert no_key.status_code == 403
