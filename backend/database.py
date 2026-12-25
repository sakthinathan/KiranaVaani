import sqlite3
from contextlib import contextmanager
from typing import Generator
from backend.config import get_settings


SCHEMA_SQL = """
PRAGMA foreign_keys = ON;

CREATE TABLE IF NOT EXISTS stores (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    store_code TEXT UNIQUE NOT NULL,
    name TEXT NOT NULL,
    owner_name TEXT NOT NULL,
    phone TEXT NOT NULL,
    city TEXT NOT NULL,
    state TEXT NOT NULL,
    preferred_language TEXT NOT NULL DEFAULT 'hi-IN',
    credit_limit REAL NOT NULL DEFAULT 50000.0,
    outstanding_balance REAL NOT NULL DEFAULT 0.0,
    is_vip INTEGER NOT NULL DEFAULT 0,
    payment_terms_days INTEGER NOT NULL DEFAULT 15,
    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS distributors (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    distributor_code TEXT UNIQUE NOT NULL,
    name TEXT NOT NULL,
    contact_person TEXT NOT NULL,
    phone TEXT NOT NULL,
    city TEXT NOT NULL,
    preferred_language TEXT NOT NULL DEFAULT 'hi-IN',
    gstin TEXT NOT NULL,
    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS products (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    sku_code TEXT UNIQUE NOT NULL,
    name TEXT NOT NULL,
    brand TEXT NOT NULL,
    category TEXT NOT NULL,
    pack_size TEXT NOT NULL,
    base_unit TEXT NOT NULL,
    units_per_case INTEGER NOT NULL DEFAULT 12,
    units_per_box INTEGER NOT NULL DEFAULT 12,
    gst_rate REAL NOT NULL DEFAULT 18.0,
    unit_price REAL NOT NULL,
    stock_qty INTEGER NOT NULL DEFAULT 500,
    aliases TEXT NOT NULL DEFAULT '',
    is_sample_price INTEGER NOT NULL DEFAULT 1,
    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS orders (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    order_number TEXT UNIQUE NOT NULL,
    store_id INTEGER NOT NULL,
    distributor_id INTEGER NOT NULL,
    source_type TEXT NOT NULL DEFAULT 'manual',
    source_language TEXT NOT NULL DEFAULT 'hi-IN',
    raw_input_text TEXT,
    status TEXT NOT NULL DEFAULT 'pending_review',
    subtotal REAL NOT NULL DEFAULT 0.0,
    gst_total REAL NOT NULL DEFAULT 0.0,
    grand_total REAL NOT NULL DEFAULT 0.0,
    needs_manual_review INTEGER NOT NULL DEFAULT 0,
    review_reason TEXT,
    warehouse_ticket_text TEXT,
    warehouse_ticket_translated TEXT,
    warehouse_target_language TEXT,
    confirmation_audio_url TEXT,
    confirmation_tts_request_id TEXT,
    idempotency_key TEXT UNIQUE,
    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (store_id) REFERENCES stores(id),
    FOREIGN KEY (distributor_id) REFERENCES distributors(id)
);

CREATE TABLE IF NOT EXISTS order_items (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    order_id INTEGER NOT NULL,
    product_id INTEGER,
    sku_code TEXT,
    product_name TEXT NOT NULL,
    raw_text TEXT,
    quantity REAL NOT NULL,
    unit TEXT NOT NULL,
    normalized_units INTEGER NOT NULL DEFAULT 0,
    unit_price REAL NOT NULL DEFAULT 0.0,
    gst_rate REAL NOT NULL DEFAULT 0.0,
    line_subtotal REAL NOT NULL DEFAULT 0.0,
    line_gst REAL NOT NULL DEFAULT 0.0,
    line_total REAL NOT NULL DEFAULT 0.0,
    confidence REAL,
    match_status TEXT NOT NULL DEFAULT 'matched',
    FOREIGN KEY (order_id) REFERENCES orders(id) ON DELETE CASCADE,
    FOREIGN KEY (product_id) REFERENCES products(id)
);

CREATE TABLE IF NOT EXISTS khata (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    store_id INTEGER NOT NULL,
    order_id INTEGER,
    entry_type TEXT NOT NULL,
    amount REAL NOT NULL,
    balance_after REAL NOT NULL,
    due_date TEXT,
    days_overdue INTEGER NOT NULL DEFAULT 0,
    notes TEXT,
    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (store_id) REFERENCES stores(id),
    FOREIGN KEY (order_id) REFERENCES orders(id)
);

CREATE TABLE IF NOT EXISTS broadcasts (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    scenario TEXT NOT NULL,
    store_id INTEGER,
    language_code TEXT NOT NULL,
    speaker TEXT NOT NULL,
    emotion TEXT,
    script_text TEXT NOT NULL,
    chunk_count INTEGER NOT NULL DEFAULT 1,
    audio_urls TEXT NOT NULL DEFAULT '[]',
    request_ids TEXT NOT NULL DEFAULT '[]',
    warnings TEXT NOT NULL DEFAULT '[]',
    total_latency_ms REAL NOT NULL DEFAULT 0.0,
    status TEXT NOT NULL DEFAULT 'completed',
    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (store_id) REFERENCES stores(id)
);

CREATE TABLE IF NOT EXISTS translations (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    order_id INTEGER,
    source_language TEXT NOT NULL,
    target_language TEXT NOT NULL,
    source_text TEXT NOT NULL,
    translated_text TEXT NOT NULL,
    model_used TEXT NOT NULL,
    request_id TEXT,
    latency_ms REAL,
    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (order_id) REFERENCES orders(id)
);

CREATE TABLE IF NOT EXISTS prism_assessments (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    order_id INTEGER,
    store_id INTEGER NOT NULL,
    credit_risk_prob REAL,
    urgency_prob REAL,
    risk_classification TEXT NOT NULL,
    recommended_tone TEXT NOT NULL,
    explanation TEXT NOT NULL,
    human_review_required INTEGER NOT NULL DEFAULT 0,
    model_used TEXT NOT NULL,
    request_id TEXT,
    raw_response TEXT,
    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (order_id) REFERENCES orders(id),
    FOREIGN KEY (store_id) REFERENCES stores(id)
);

CREATE TABLE IF NOT EXISTS tts_logs (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    context_type TEXT NOT NULL DEFAULT 'lab',
    model TEXT NOT NULL,
    language_code TEXT NOT NULL,
    speaker TEXT NOT NULL,
    text_input TEXT NOT NULL,
    char_count INTEGER NOT NULL,
    chunk_index INTEGER NOT NULL DEFAULT 0,
    chunk_count INTEGER NOT NULL DEFAULT 1,
    dict_id TEXT,
    output_format TEXT NOT NULL DEFAULT 'wav',
    take_number INTEGER NOT NULL DEFAULT 1,
    request_id TEXT,
    http_status INTEGER,
    warnings TEXT,
    latency_ms REAL,
    error_message TEXT,
    audio_path TEXT,
    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS api_logs (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    service_name TEXT NOT NULL,
    endpoint TEXT NOT NULL,
    model TEXT,
    request_id TEXT,
    http_status INTEGER,
    latency_ms REAL,
    status TEXT NOT NULL,
    error_message TEXT,
    metadata TEXT,
    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS warehouse_tickets (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    ticket_number TEXT UNIQUE NOT NULL,
    order_id INTEGER NOT NULL,
    store_id INTEGER NOT NULL,
    distributor_id INTEGER NOT NULL,
    store_language TEXT NOT NULL,
    target_language TEXT NOT NULL DEFAULT 'hi-IN',
    total_order_value REAL NOT NULL DEFAULT 0.0,
    original_notes TEXT,
    translated_notes TEXT,
    credit_status TEXT NOT NULL DEFAULT 'pending',
    urgency_level TEXT NOT NULL DEFAULT 'normal',
    status TEXT NOT NULL DEFAULT 'CREATED',
    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (order_id) REFERENCES orders(id) ON DELETE CASCADE,
    FOREIGN KEY (store_id) REFERENCES stores(id),
    FOREIGN KEY (distributor_id) REFERENCES distributors(id)
);

CREATE TABLE IF NOT EXISTS warehouse_ticket_items (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    ticket_id INTEGER NOT NULL,
    sku_code TEXT,
    product_name TEXT NOT NULL,
    quantity REAL NOT NULL,
    unit TEXT NOT NULL,
    normalized_units INTEGER NOT NULL DEFAULT 0,
    FOREIGN KEY (ticket_id) REFERENCES warehouse_tickets(id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS distributor_responses (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    ticket_id INTEGER NOT NULL,
    distributor_id INTEGER NOT NULL,
    action TEXT NOT NULL,
    response_text TEXT NOT NULL,
    translated_response_text TEXT,
    target_language TEXT,
    audio_url TEXT,
    tts_request_id TEXT,
    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (ticket_id) REFERENCES warehouse_tickets(id) ON DELETE CASCADE,
    FOREIGN KEY (distributor_id) REFERENCES distributors(id)
);

CREATE INDEX IF NOT EXISTS idx_warehouse_tickets_order ON warehouse_tickets(order_id);
CREATE INDEX IF NOT EXISTS idx_warehouse_tickets_status ON warehouse_tickets(status);
CREATE INDEX IF NOT EXISTS idx_prism_order ON prism_assessments(order_id);
CREATE INDEX IF NOT EXISTS idx_translations_order ON translations(order_id);

CREATE TABLE IF NOT EXISTS lab_sessions (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    session_code TEXT UNIQUE NOT NULL,
    test_name TEXT NOT NULL,
    test_category TEXT NOT NULL DEFAULT 'general',
    model TEXT NOT NULL DEFAULT 'bulbul:v4-pro',
    language_code TEXT NOT NULL,
    speaker TEXT NOT NULL,
    script_text TEXT NOT NULL,
    emotion_tags TEXT NOT NULL DEFAULT '[]',
    sound_tags TEXT NOT NULL DEFAULT '[]',
    dict_id TEXT,
    takes_count INTEGER NOT NULL DEFAULT 2,
    chunk_count INTEGER NOT NULL DEFAULT 1,
    preferred_take INTEGER,
    owner_id TEXT NOT NULL DEFAULT 'admin',
    status TEXT NOT NULL DEFAULT 'completed',
    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS lab_takes (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    session_id INTEGER NOT NULL,
    take_number INTEGER NOT NULL,
    request_ids TEXT NOT NULL DEFAULT '[]',
    audio_urls TEXT NOT NULL DEFAULT '[]',
    warnings TEXT NOT NULL DEFAULT '[]',
    http_status INTEGER NOT NULL DEFAULT 200,
    total_latency_ms REAL NOT NULL DEFAULT 0.0,
    chunk_latencies TEXT NOT NULL DEFAULT '[]',
    chunk_count INTEGER NOT NULL DEFAULT 1,
    error_message TEXT,
    status TEXT NOT NULL DEFAULT 'completed',
    pronunciation_score INTEGER,
    naturalness_score INTEGER,
    emotion_score INTEGER,
    brand_score INTEGER,
    overall_score INTEGER,
    comment TEXT,
    listened INTEGER NOT NULL DEFAULT 0,
    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (session_id) REFERENCES lab_sessions(id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS lab_feedback (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    session_id INTEGER NOT NULL,
    expected_behavior TEXT NOT NULL,
    observed_behavior TEXT NOT NULL,
    repro_steps TEXT,
    suggested_improvement TEXT,
    severity TEXT NOT NULL DEFAULT 'medium',
    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (session_id) REFERENCES lab_sessions(id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS users (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    username TEXT UNIQUE NOT NULL,
    password_hash TEXT NOT NULL,
    role TEXT NOT NULL,
    store_id INTEGER,
    distributor_id INTEGER,
    token_version INTEGER NOT NULL DEFAULT 1,
    is_active INTEGER NOT NULL DEFAULT 1,
    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (store_id) REFERENCES stores(id),
    FOREIGN KEY (distributor_id) REFERENCES distributors(id)
);

CREATE TABLE IF NOT EXISTS revoked_tokens (
    jti TEXT PRIMARY KEY,
    revoked_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS uploaded_assets (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    filename TEXT UNIQUE NOT NULL,
    asset_type TEXT NOT NULL,
    owner_id TEXT NOT NULL,
    store_id INTEGER,
    distributor_id INTEGER,
    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS schema_migrations (
    version INTEGER PRIMARY KEY,
    name TEXT NOT NULL,
    applied_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
);
"""


def get_connection(db_path: str | None = None) -> sqlite3.Connection:
    path = db_path or get_settings().sqlite_path
    conn = sqlite3.connect(path, check_same_thread=False, timeout=15.0)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON;")
    conn.execute("PRAGMA journal_mode = WAL;")
    return conn


@contextmanager
def db_session(db_path: str | None = None) -> Generator[sqlite3.Connection, None, None]:
    conn = get_connection(db_path)
    try:
        yield conn
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


def _apply_migrations(conn: sqlite3.Connection) -> None:
    applied = {r[0] for r in conn.execute("SELECT version FROM schema_migrations").fetchall()}

    if 1 not in applied:
        cols = {r[1] for r in conn.execute("PRAGMA table_info(orders)").fetchall()}
        if "idempotency_key" not in cols:
            conn.execute("ALTER TABLE orders ADD COLUMN idempotency_key TEXT")
            conn.execute("CREATE UNIQUE INDEX IF NOT EXISTS idx_orders_idempotency ON orders(idempotency_key)")
        conn.execute("INSERT INTO schema_migrations (version, name) VALUES (1, 'orders_idempotency_key')")

    if 2 not in applied:
        b_cols = {r[1] for r in conn.execute("PRAGMA table_info(broadcasts)").fetchall()}
        if "title" not in b_cols:
            conn.execute("ALTER TABLE broadcasts ADD COLUMN title TEXT")
        if "translated_script" not in b_cols:
            conn.execute("ALTER TABLE broadcasts ADD COLUMN translated_script TEXT")
        if "distributor_id" not in b_cols:
            conn.execute("ALTER TABLE broadcasts ADD COLUMN distributor_id INTEGER DEFAULT 1")
        conn.execute("INSERT INTO schema_migrations (version, name) VALUES (2, 'broadcasts_metadata_and_tenant')")

    if 3 not in applied:
        l_cols = {r[1] for r in conn.execute("PRAGMA table_info(lab_sessions)").fetchall()}
        if "owner_id" not in l_cols:
            conn.execute("ALTER TABLE lab_sessions ADD COLUMN owner_id TEXT NOT NULL DEFAULT 'admin'")
        conn.execute("INSERT INTO schema_migrations (version, name) VALUES (3, 'lab_sessions_owner_id')")

    if 4 not in applied:
        conn.execute("CREATE INDEX IF NOT EXISTS idx_orders_store ON orders(store_id)")
        conn.execute("CREATE INDEX IF NOT EXISTS idx_orders_distributor ON orders(distributor_id)")
        conn.execute("CREATE INDEX IF NOT EXISTS idx_assets_filename ON uploaded_assets(filename)")
        conn.execute("INSERT INTO schema_migrations (version, name) VALUES (4, 'multi_tenant_indexes')")

    if 5 not in applied:
        u_cols = {r[1] for r in conn.execute("PRAGMA table_info(users)").fetchall()}
        if "token_version" not in u_cols:
            conn.execute("ALTER TABLE users ADD COLUMN token_version INTEGER NOT NULL DEFAULT 1")
        conn.execute("INSERT INTO schema_migrations (version, name) VALUES (5, 'users_token_version')")


def init_db(db_path: str | None = None) -> None:
    with db_session(db_path) as conn:
        conn.executescript(SCHEMA_SQL)
        _apply_migrations(conn)
