from fastapi.testclient import TestClient

from backend.database import db_session, init_db
from backend.main import create_app
from backend.models.seed import seed_database


def test_production_hides_demo_accounts_and_provisions_evaluator(tmp_path, monkeypatch):
    db_file = tmp_path / "day8_prod.db"
    monkeypatch.setenv("DATABASE_URL", f"sqlite:///{db_file}")
    monkeypatch.setenv("APP_ENV", "production")
    monkeypatch.setenv("AUTH_ENFORCED", "true")
    monkeypatch.setenv("DEMO_MODE", "false")
    monkeypatch.setenv("AUTH_SECRET_KEY", "prod-secret-key-at-least-32-chars-long")
    monkeypatch.setenv("ADMIN_PASSWORD", "ProdStrongAdmin#2026!")
    monkeypatch.setenv("EVALUATOR_PASSWORD", "EvalKirana#2026Strong")
    from backend.config import get_settings
    get_settings.cache_clear()

    init_db(str(db_file))
    with db_session(str(db_file)) as conn:
        seed_database(conn)

    app = create_app()
    with TestClient(app) as client:
        h = client.get("/health")
        assert h.status_code == 200
        assert h.json()["demo_mode"] is False
        assert h.json()["app_env"] == "production"

        # Predictable demo accounts must NOT exist in production
        assert client.post("/api/auth/login", json={"username": "kirana_1", "password": "kirana123"}).status_code == 401
        assert client.post("/api/auth/login", json={"username": "tester_1", "password": "tester123"}).status_code == 401
        assert client.post("/api/auth/demo-login", json={"account_id": "kirana_1"}).status_code == 403

        # Dedicated evaluator_kirana account works with configured EVALUATOR_PASSWORD
        ev = client.post("/api/auth/login", json={"username": "evaluator_kirana", "password": "EvalKirana#2026Strong"})
        assert ev.status_code == 200
        tok = ev.json()["access_token"]
        assert ev.json()["user"]["role"] == "kirana"
        assert ev.json()["user"]["store_id"] == 1

        # Least-privilege: evaluator_kirana cannot access Store #2 or Distributor broadcasts
        assert client.post(
            "/api/orders",
            headers={"Authorization": f"Bearer {tok}"},
            json={
                "store_id": 2,
                "distributor_id": 1,
                "items": [{"sku_code": "FMCG-001", "product_name": "Surf Excel Quick Wash 1kg", "quantity": 1, "unit": "case"}],
                "confirmed": True,
            },
        ).status_code == 403
        assert client.get("/api/broadcasts", headers={"Authorization": f"Bearer {tok}"}).status_code == 403
