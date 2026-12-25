from fastapi.testclient import TestClient

from backend.database import db_session, init_db
from backend.main import create_app
from backend.models.seed import seed_database


def test_evaluator_provisioned_on_already_populated_production_db(tmp_path, monkeypatch):
    db_file = tmp_path / "stab_populated.db"
    monkeypatch.setenv("DATABASE_URL", f"sqlite:///{db_file}")
    monkeypatch.setenv("APP_ENV", "production")
    monkeypatch.setenv("AUTH_ENFORCED", "true")
    monkeypatch.setenv("DEMO_MODE", "false")
    monkeypatch.setenv("AUTH_SECRET_KEY", "prod-secret-key-at-least-32-chars-long")
    monkeypatch.setenv("ADMIN_PASSWORD", "ProdStrongAdmin#2026!")
    monkeypatch.delenv("EVALUATOR_PASSWORD", raising=False)
    monkeypatch.delenv("EVALUATOR_DIST_PASSWORD", raising=False)
    from backend.config import get_settings
    get_settings.cache_clear()

    # Boot 1: Only admin is created
    init_db(str(db_file))
    with db_session(str(db_file)) as conn:
        seed_database(conn)
        assert conn.execute("SELECT COUNT(*) FROM users").fetchone()[0] == 1

    # Boot 2: Database already has users; now add EVALUATOR_PASSWORD and EVALUATOR_DIST_PASSWORD
    monkeypatch.setenv("EVALUATOR_PASSWORD", "EvalKirana#2026Strong")
    monkeypatch.setenv("EVALUATOR_DIST_PASSWORD", "EvalDist#2026Strong!")
    with db_session(str(db_file)) as conn:
        seed_database(conn)
        rows = conn.execute("SELECT username, role, store_id, distributor_id FROM users ORDER BY username").fetchall()
        assert len(rows) == 3
        by_name = {r["username"]: dict(r) for r in rows}
        assert by_name["evaluator_kirana"]["role"] == "kirana"
        assert by_name["evaluator_kirana"]["store_id"] == 1
        assert by_name["evaluator_dist"]["role"] == "distributor"
        assert by_name["evaluator_dist"]["distributor_id"] == 1

    # Boot 3: Idempotent (no duplicates)
    with db_session(str(db_file)) as conn:
        seed_database(conn)
        assert conn.execute("SELECT COUNT(*) FROM users").fetchone()[0] == 3


def test_password_rotation_invalidates_existing_sessions(tmp_path, monkeypatch):
    db_file = tmp_path / "stab_rotation.db"
    monkeypatch.setenv("DATABASE_URL", f"sqlite:///{db_file}")
    monkeypatch.setenv("APP_ENV", "production")
    monkeypatch.setenv("AUTH_ENFORCED", "true")
    monkeypatch.setenv("DEMO_MODE", "false")
    monkeypatch.setenv("AUTH_SECRET_KEY", "prod-secret-key-at-least-32-chars-long")
    monkeypatch.setenv("ADMIN_PASSWORD", "InitialAdmin#2026!")
    monkeypatch.setenv("EVALUATOR_PASSWORD", "InitialEval#2026!")
    from backend.config import get_settings
    get_settings.cache_clear()

    init_db(str(db_file))
    with db_session(str(db_file)) as conn:
        seed_database(conn)

    app = create_app()
    with TestClient(app) as client:
        admin_tok = client.post("/api/auth/login", json={"username": "admin", "password": "InitialAdmin#2026!"}).json()["access_token"]
        eval_tok = client.post("/api/auth/login", json={"username": "evaluator_kirana", "password": "InitialEval#2026!"}).json()["access_token"]

        # Unchanged restart keeps tokens valid
        with db_session(str(db_file)) as conn:
            seed_database(conn)
        assert client.get("/api/auth/me", headers={"Authorization": f"Bearer {admin_tok}"}).status_code == 200
        assert client.get("/api/auth/me", headers={"Authorization": f"Bearer {eval_tok}"}).status_code == 200

        # Rotate both passwords -> old passwords and old tokens must be rejected
        monkeypatch.setenv("ADMIN_PASSWORD", "RotatedAdmin#2026New!")
        monkeypatch.setenv("EVALUATOR_PASSWORD", "RotatedEval#2026New!")
        with db_session(str(db_file)) as conn:
            seed_database(conn)

        assert client.get("/api/auth/me", headers={"Authorization": f"Bearer {admin_tok}"}).status_code == 401
        assert client.get("/api/auth/me", headers={"Authorization": f"Bearer {eval_tok}"}).status_code == 401
        assert client.post("/api/auth/login", json={"username": "admin", "password": "InitialAdmin#2026!"}).status_code == 401
        assert client.post("/api/auth/login", json={"username": "evaluator_kirana", "password": "InitialEval#2026!"}).status_code == 401

        # New passwords succeed
        new_admin = client.post("/api/auth/login", json={"username": "admin", "password": "RotatedAdmin#2026New!"})
        new_eval = client.post("/api/auth/login", json={"username": "evaluator_kirana", "password": "RotatedEval#2026New!"})
        assert new_admin.status_code == 200
        assert new_eval.status_code == 200
        assert client.get("/api/auth/me", headers={"Authorization": f"Bearer {new_eval.json()['access_token']}"}).status_code == 200
