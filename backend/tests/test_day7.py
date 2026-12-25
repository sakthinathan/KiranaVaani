from types import SimpleNamespace
from unittest.mock import MagicMock

import pytest
from fastapi.testclient import TestClient

from backend.core.language_matrix import LANGUAGE_CAPABILITY_MATRIX
from backend.database import db_session, init_db
from backend.main import create_app
from backend.models.seed import _hash_password, seed_database


def test_production_startup_blocks_missing_or_default_admin_password(tmp_path, monkeypatch):
    db_file = tmp_path / "day7_prod_fail.db"
    monkeypatch.setenv("DATABASE_URL", f"sqlite:///{db_file}")
    monkeypatch.setenv("APP_ENV", "production")
    monkeypatch.setenv("AUTH_SECRET_KEY", "prod-secret-key-at-least-32-chars-long")
    monkeypatch.setenv("ADMIN_PASSWORD", "Admin@Kirana2026")
    monkeypatch.delenv("ADMIN_DEMO_PASSWORD", raising=False)
    from backend.config import get_settings
    get_settings.cache_clear()
    init_db(str(db_file))

    with pytest.raises(RuntimeError, match="strong ADMIN_PASSWORD"):
        with db_session(str(db_file)) as conn:
            seed_database(conn)


def test_production_rotates_legacy_default_admin_password(tmp_path, monkeypatch):
    db_file = tmp_path / "day7_rotate.db"
    monkeypatch.setenv("DATABASE_URL", f"sqlite:///{db_file}")
    monkeypatch.setenv("APP_ENV", "development")
    monkeypatch.setenv("AUTH_SECRET_KEY", "prod-secret-key-at-least-32-chars-long")
    from backend.config import get_settings
    get_settings.cache_clear()
    init_db(str(db_file))

    # Simulate legacy DB where admin had the old fallback password
    with db_session(str(db_file)) as conn:
        seed_database(conn)
        conn.execute(
            "INSERT OR REPLACE INTO users (username, password_hash, role, store_id, distributor_id) VALUES (?, ?, 'admin', 1, 1)",
            ("admin", _hash_password("Admin@Kirana2026")),
        )

    # Boot in production with strong ADMIN_PASSWORD -> old fallback must be rotated & rejected
    monkeypatch.setenv("APP_ENV", "production")
    monkeypatch.setenv("ADMIN_PASSWORD", "RotatedStrongAdmin#2026!")
    get_settings.cache_clear()
    with db_session(str(db_file)) as conn:
        seed_database(conn)

    app = create_app()
    with TestClient(app) as client:
        assert client.post("/api/auth/login", json={"username": "admin", "password": "Admin@Kirana2026"}).status_code == 401
        assert client.post("/api/auth/login", json={"username": "admin", "password": "RotatedStrongAdmin#2026!"}).status_code == 200


def test_ten_plus_languages_translation_and_sku_preservation(tmp_path, monkeypatch):
    db_file = tmp_path / "day7_langs.db"
    monkeypatch.setenv("DATABASE_URL", f"sqlite:///{db_file}")
    monkeypatch.setenv("SARVAM_API_KEY", "test-key-for-mocked-clients")
    monkeypatch.setenv("AUTH_ENFORCED", "true")
    monkeypatch.setenv("DEMO_MODE", "true")
    monkeypatch.setenv("APP_ENV", "development")
    monkeypatch.setenv("AUTH_SECRET_KEY", "day7-test-secret-key-32-chars-min")
    monkeypatch.setenv("ADMIN_PASSWORD", "Day7StrongAdmin#2026")
    from backend.config import get_settings
    get_settings.cache_clear()
    init_db(str(db_file))
    with db_session(str(db_file)) as conn:
        seed_database(conn)

    mock_client = MagicMock()
    mock_client.text.translate.return_value = SimpleNamespace(
        request_id="lang_req_1",
        translated_text="2 case Surf Excel (KVTOKEN0END) 5 box Parle-G (KVTOKEN1END)",
    )
    monkeypatch.setattr("backend.services.mayura.get_sarvam_client", lambda: mock_client)

    app = create_app()
    with TestClient(app) as client:
        tok = client.post("/api/auth/demo-login", json={"account_id": "kirana_1"}).json()["access_token"]
        headers = {"Authorization": f"Bearer {tok}"}

        assert len(LANGUAGE_CAPABILITY_MATRIX) >= 10
        for lang in LANGUAGE_CAPABILITY_MATRIX:
            res = client.post(
                "/api/translate",
                headers=headers,
                json={
                    "text": "2 case Surf Excel (FMCG-001) 5 box Parle-G (FMCG-002)",
                    "source_language": "en-IN",
                    "target_language": lang["code"],
                },
            )
            assert res.status_code == 200
            out = res.json()["translated_text"]
            assert "FMCG-001" in out and "FMCG-002" in out
