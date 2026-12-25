import base64
from types import SimpleNamespace
from unittest.mock import MagicMock

import pytest
from fastapi.testclient import TestClient

from backend.database import db_session, init_db
from backend.main import create_app
from backend.models.seed import seed_database


@pytest.fixture()
def secure_app(tmp_path, monkeypatch):
    db_file = tmp_path / "day6_secure.db"
    storage_dir = tmp_path / "storage"
    monkeypatch.setenv("DATABASE_URL", f"sqlite:///{db_file}")
    monkeypatch.setenv("STORAGE_DIR", str(storage_dir))
    monkeypatch.setenv("SARVAM_API_KEY", "test-key-for-mocked-clients")
    monkeypatch.setenv("AUTH_ENFORCED", "true")
    monkeypatch.setenv("DEMO_MODE", "true")
    monkeypatch.setenv("APP_ENV", "development")
    monkeypatch.setenv("AUTH_SECRET_KEY", "day6-test-secret-key-32-chars-min")
    monkeypatch.setenv("ADMIN_PASSWORD", "Day6StrongAdmin#2026")
    from backend.config import get_settings
    get_settings.cache_clear()
    init_db(str(db_file))
    with db_session(str(db_file)) as conn:
        seed_database(conn)
    return create_app(), str(db_file)


def test_admin_demo_login_blocked_and_logout_revokes_token(secure_app):
    app, _ = secure_app
    with TestClient(app) as client:
        # Unrestricted admin demo-login must be blocked
        r_admin_demo = client.post("/api/auth/demo-login", json={"account_id": "admin"})
        assert r_admin_demo.status_code == 403

        # Wrong password rejected
        assert client.post(
            "/api/auth/login",
            json={"username": "admin", "password": "wrong-password"},
        ).status_code == 401

        # Valid admin credential login succeeds
        login_res = client.post(
            "/api/auth/login",
            json={"username": "admin", "password": "Day6StrongAdmin#2026"},
        )
        assert login_res.status_code == 200
        tok = login_res.json()["access_token"]
        assert client.get("/api/auth/me", headers={"Authorization": f"Bearer {tok}"}).status_code == 200

        # Logout revokes token
        assert client.post("/api/auth/logout", headers={"Authorization": f"Bearer {tok}"}).status_code == 200
        assert client.get("/api/auth/me", headers={"Authorization": f"Bearer {tok}"}).status_code == 401


def test_demo_login_disabled_in_production(tmp_path, monkeypatch):
    db_file = tmp_path / "day6_prod.db"
    monkeypatch.setenv("DATABASE_URL", f"sqlite:///{db_file}")
    monkeypatch.setenv("APP_ENV", "production")
    monkeypatch.setenv("DEMO_MODE", "false")
    monkeypatch.setenv("AUTH_SECRET_KEY", "prod-secret-key-at-least-32-chars-long")
    monkeypatch.setenv("ADMIN_PASSWORD", "ProdStrongAdmin#2026!")
    from backend.config import get_settings
    get_settings.cache_clear()
    init_db(str(db_file))
    with db_session(str(db_file)) as conn:
        seed_database(conn)

    app = create_app()
    with TestClient(app) as client:
        assert client.post("/api/auth/demo-login", json={"account_id": "kirana_1"}).status_code == 403


def test_two_shops_and_two_distributors_isolation(secure_app, monkeypatch):
    fake_wav = base64.b64encode(b"RIFFfakewav").decode("ascii")
    mock_client = MagicMock()
    mock_client.text_to_speech.convert.return_value = SimpleNamespace(
        request_id="iso_tts_1", audios=[fake_wav], warnings=[]
    )
    mock_client.text.translate.return_value = SimpleNamespace(
        request_id="iso_mayura_1", translated_text="Translated note"
    )
    monkeypatch.setattr("backend.services.bulbul.get_sarvam_client", lambda: mock_client)
    monkeypatch.setattr("backend.services.mayura.get_sarvam_client", lambda: mock_client)

    app, _ = secure_app
    with TestClient(app) as client:
        k1 = client.post("/api/auth/demo-login", json={"account_id": "kirana_1"}).json()["access_token"]
        k2 = client.post("/api/auth/demo-login", json={"account_id": "kirana_2"}).json()["access_token"]
        d1 = client.post("/api/auth/demo-login", json={"account_id": "distributor_1"}).json()["access_token"]
        d2 = client.post("/api/auth/demo-login", json={"account_id": "distributor_2"}).json()["access_token"]
        t1 = client.post("/api/auth/demo-login", json={"account_id": "tester_1"}).json()["access_token"]

        # Tester cannot access business records
        assert client.get("/api/orders", headers={"Authorization": f"Bearer {t1}"}).status_code == 403
        assert client.get("/api/warehouse/tickets", headers={"Authorization": f"Bearer {t1}"}).status_code == 403
        assert client.get("/api/catalog/stores", headers={"Authorization": f"Bearer {t1}"}).status_code == 403

        # kirana_1 cannot create an order for store_id=2
        assert client.post(
            "/api/orders",
            headers={"Authorization": f"Bearer {k1}"},
            json={
                "store_id": 2,
                "distributor_id": 1,
                "items": [{"sku_code": "FMCG-001", "product_name": "Surf Excel Quick Wash 1kg", "quantity": 1, "unit": "case"}],
                "confirmed": True,
            },
        ).status_code == 403

        # kirana_1 creates order for store 1 (assigned to distributor 1)
        o1 = client.post(
            "/api/orders",
            headers={"Authorization": f"Bearer {k1}"},
            json={
                "store_id": 1,
                "distributor_id": 1,
                "items": [{"sku_code": "FMCG-001", "product_name": "Surf Excel Quick Wash 1kg", "quantity": 1, "unit": "case"}],
                "confirmed": True,
            },
        )
        assert o1.status_code == 200
        o1_id = o1.json()["id"]

        # kirana_2 cannot view kirana_1's order
        assert client.get(f"/api/orders/{o1_id}", headers={"Authorization": f"Bearer {k2}"}).status_code == 403

        # Create warehouse ticket for o1 (distributor 1)
        tkt = client.post(
            "/api/warehouse/tickets",
            headers={"Authorization": f"Bearer {k1}"},
            json={"order_id": o1_id, "target_language": "hi-IN", "translate_notes": True},
        )
        assert tkt.status_code == 200
        tkt_id = tkt.json()["id"]

        # distributor_2 cannot view or act on distributor_1's ticket
        assert client.get(f"/api/warehouse/tickets/{tkt_id}", headers={"Authorization": f"Bearer {d2}"}).status_code == 403
        assert client.put(
            f"/api/warehouse/tickets/{tkt_id}/status",
            headers={"Authorization": f"Bearer {d2}"},
            json={"status": "ACCEPTED", "distributor_id": 2},
        ).status_code == 403

        # distributor_1 can accept and reply
        reply = client.post(
            f"/api/warehouse/tickets/{tkt_id}/response",
            headers={"Authorization": f"Bearer {d1}"},
            json={
                "distributor_id": 1,
                "action": "accept",
                "response_text": "Accepted for dispatch.",
                "translate_to_store_lang": True,
                "generate_audio": True,
            },
        )
        assert reply.status_code == 200
        assert reply.json()["status"] == "ACCEPTED"

        # kirana_1 can view their own ticket; kirana_2 cannot
        assert client.get(f"/api/warehouse/tickets/{tkt_id}", headers={"Authorization": f"Bearer {k1}"}).status_code == 200
        assert client.get(f"/api/warehouse/tickets/{tkt_id}", headers={"Authorization": f"Bearer {k2}"}).status_code == 403

        # kirana_1 cannot access distributor broadcast studio
        assert client.get("/api/broadcasts", headers={"Authorization": f"Bearer {k1}"}).status_code == 403


def test_migrations_and_language_matrix(secure_app):
    app, db_path = secure_app
    # Re-running init_db must be idempotent
    init_db(db_path)
    with db_session(db_path) as conn:
        versions = [r[0] for r in conn.execute("SELECT version FROM schema_migrations ORDER BY version").fetchall()]
        assert versions == [1, 2, 3, 4, 5]

    with TestClient(app) as client:
        langs = client.get("/api/catalog/languages")
        assert langs.status_code == 200
        items = langs.json()["languages"]
        assert len(items) == 11
        hi = next(x for x in items if x["code"] == "hi-IN")
        bn = next(x for x in items if x["code"] == "bn-IN")
        ml = next(x for x in items if x["code"] == "ml-IN")
        assert hi["bulbul_v4_pro"] is True
        assert bn["mayura_translate"] is True
        assert bn["bulbul_v4_pro"] is True
        assert ml["mayura_translate"] is True
        assert ml["bulbul_v4_pro"] is False
