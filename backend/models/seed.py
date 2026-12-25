import hashlib
import os
import sqlite3
from typing import List, Tuple
from backend.config import get_settings

FORBIDDEN_DEFAULT_ADMIN_PASSWORDS = {"Admin@Kirana2026", "admin", "password", "123456"}


def _hash_password(password: str) -> str:
    salt = os.urandom(16).hex()
    dk = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt.encode("utf-8"), 100_000).hex()
    return f"pbkdf2_sha256${salt}${dk}"

SAMPLE_STORES: List[Tuple] = [
    ("STR-TN-001", "Sri Murugan Stores", "Karthik Sundaram", "+91-98401-11223", "Chennai", "Tamil Nadu", "ta-IN", 75000.0, 12500.0, 1, 15),
    ("STR-TN-002", "Kaveri Super Mart", "Meenakshi Rajan", "+91-98402-33445", "Madurai", "Tamil Nadu", "ta-IN", 50000.0, 44500.0, 0, 15),
    ("STR-UP-003", "Gupta Kirana Bhandar", "Rajesh Gupta", "+91-98111-55667", "Lucknow", "Uttar Pradesh", "hi-IN", 60000.0, 8200.0, 1, 21),
    ("STR-RJ-004", "Mahalaxmi Provision Store", "Suresh Sharma", "+91-98290-77889", "Jaipur", "Rajasthan", "hi-IN", 40000.0, 38500.0, 0, 10),
    ("STR-MH-005", "Annapurna General Stores", "Priya Deshmukh", "+91-98201-99001", "Pune", "Maharashtra", "hi-IN", 55000.0, 18000.0, 0, 15),
]

SAMPLE_DISTRIBUTORS: List[Tuple] = [
    ("DIST-TN-01", "Cauvery FMCG Distributors", "Senthil Kumar", "+91-94440-10001", "Chennai", "ta-IN", "33AABCU9603R1ZM"),
    ("DIST-NORTH-02", "Shree Ganesh Wholesale Agency", "Vikram Agarwal", "+91-98100-20002", "Delhi", "hi-IN", "07AAACB5343E1Z2"),
]

# 30 realistic FMCG SKUs (sample demo prices, not actual market prices)
SAMPLE_PRODUCTS: List[Tuple] = [
    ("FMCG-001", "Surf Excel Quick Wash 1kg", "Surf Excel", "Detergent", "1kg", "packet", 12, 12, 18.0, 195.0, 450, "surf excel,surf,detergent,சர்ப் எக்செல்,सर्फ एक्सेल"),
    ("FMCG-002", "Parle-G Gold Biscuits 200g", "Parle-G", "Biscuits", "200g", "packet", 24, 12, 18.0, 20.0, 1200, "parle g,parle-g,parle,பார்லே ஜி,पारले जी"),
    ("FMCG-003", "Britannia Good Day Cashew 100g", "Britannia", "Biscuits", "100g", "packet", 24, 12, 18.0, 25.0, 900, "good day,britannia good day,குட் டே,गुड डे"),
    ("FMCG-004", "Aashirvaad Shudh Chakki Atta 5kg", "Aashirvaad", "Staples", "5kg", "bag", 6, 6, 5.0, 245.0, 320, "aashirvaad,atta,wheat flour,ஆசீர்வாத் ஆட்டா,आशीर्वाद आटा"),
    ("FMCG-005", "Tata Salt Vacuum Evaporated 1kg", "Tata Salt", "Staples", "1kg", "packet", 25, 25, 0.0, 28.0, 1500, "tata salt,salt,நமக்,உப்பு,टाटा नमक"),
    ("FMCG-006", "Bru Instant Coffee 100g", "Bru", "Beverages", "100g", "jar", 12, 12, 18.0, 185.0, 280, "bru,bru coffee,coffee,ப்ரூ காபி,ब्रू कॉफी"),
    ("FMCG-007", "Maggi 2-Minute Masala Noodles 70g", "Maggi", "Noodles", "70g", "packet", 48, 24, 18.0, 14.0, 2000, "maggi,noodles,மேகி,मैगी"),
    ("FMCG-008", "Colgate Strong Teeth 200g", "Colgate", "Oral Care", "200g", "tube", 24, 12, 18.0, 110.0, 650, "colgate,toothpaste,கோல்கேட்,कोलगेट"),
    ("FMCG-009", "Vim Dishwash Bar 200g", "Vim", "Home Care", "200g", "bar", 36, 12, 18.0, 20.0, 1100, "vim,vim bar,dishwash,விம் பார்,विम बार"),
    ("FMCG-010", "Fortune Sunlite Sunflower Oil 1L", "Fortune", "Edible Oil", "1L", "pouch", 12, 12, 5.0, 145.0, 500, "fortune oil,sunflower oil,fortune,பார்ச்சூன் எண்ணெய்,फॉर्च्यून तेल"),
    ("FMCG-011", "Tata Tea Gold 250g", "Tata Tea", "Beverages", "250g", "packet", 20, 10, 5.0, 155.0, 420, "tata tea,tea,chai,டீ,चाय"),
    ("FMCG-012", "Lux Soft Glow Soap 100g", "Lux", "Personal Care", "100g", "piece", 48, 12, 18.0, 35.0, 950, "lux,lux soap,soap,லக்ஸ் சோப்,लक्स साबुन"),
    ("FMCG-013", "Lifebuoy Total Soap 125g", "Lifebuoy", "Personal Care", "125g", "piece", 48, 12, 18.0, 38.0, 880, "lifebuoy,லைஃப்பாய்,लाइफबॉय"),
    ("FMCG-014", "Dettol Antiseptic Liquid 250ml", "Dettol", "Personal Care", "250ml", "bottle", 12, 6, 18.0, 130.0, 340, "dettol,டெட்டால்,डेटॉल"),
    ("FMCG-015", "Harpic Power Plus Toilet Cleaner 500ml", "Harpic", "Home Care", "500ml", "bottle", 12, 6, 18.0, 98.0, 400, "harpic,ஹார்பிக்,हार्पिक"),
    ("FMCG-016", "Lizol Disinfectant Floor Cleaner 500ml", "Lizol", "Home Care", "500ml", "bottle", 12, 6, 18.0, 115.0, 360, "lizol,லைசால்,लाइजॉल"),
    ("FMCG-017", "Clinic Plus Strong & Long Shampoo 175ml", "Clinic Plus", "Personal Care", "175ml", "bottle", 24, 12, 18.0, 118.0, 410, "clinic plus,shampoo,கிளினிக் பிளஸ்,क्लिनिक प्लस"),
    ("FMCG-018", "Head & Shoulders Cool Menthol 180ml", "Head & Shoulders", "Personal Care", "180ml", "bottle", 24, 12, 18.0, 195.0, 290, "head and shoulders,ஹெட் அண்ட் ஷோல்டர்ஸ்,हेड एंड शोल्डर्स"),
    ("FMCG-019", "Parachute Pure Coconut Oil 200ml", "Parachute", "Personal Care", "200ml", "bottle", 24, 12, 18.0, 92.0, 520, "parachute,coconut oil,பாராசூட் எண்ணெய்,पैराशूट तेल"),
    ("FMCG-020", "Dabur Honey 250g", "Dabur", "Health Foods", "250g", "jar", 12, 6, 5.0, 125.0, 300, "dabur honey,honey,தேன்,डाबर शहद"),
    ("FMCG-021", "Kissan Fresh Tomato Ketchup 500g", "Kissan", "Condiments", "500g", "bottle", 12, 6, 12.0, 115.0, 380, "kissan,ketchup,sauce,கிசான் சாஸ்,किसान केचप"),
    ("FMCG-022", "Amul Butter Pasteurised 100g", "Amul", "Dairy", "100g", "packet", 20, 10, 12.0, 56.0, 450, "amul butter,butter,அமுல் வெண்ணெய்,अमूल मक्खन"),
    ("FMCG-023", "Britannia Marie Gold 250g", "Britannia", "Biscuits", "250g", "packet", 24, 12, 18.0, 35.0, 780, "marie gold,marie,மேரி கோல்ட்,मैरी गोल्ड"),
    ("FMCG-024", "Sunfeast Dark Fantasy Choco Fills 75g", "Sunfeast", "Biscuits", "75g", "packet", 24, 12, 18.0, 40.0, 620, "dark fantasy,sunfeast,டார்க் பேண்டஸி,डार्क फैंटेसी"),
    ("FMCG-025", "Haldiram Aloo Bhujia 200g", "Haldiram", "Snacks", "200g", "packet", 20, 10, 12.0, 55.0, 540, "aloo bhujia,haldiram,bhujia,ஆலு புஜியா,आलू भुजिया"),
    ("FMCG-026", "Lay's Classic Salted Chips 50g", "Lay's", "Snacks", "50g", "packet", 36, 12, 12.0, 20.0, 1100, "lays,chips,லேஸ் சிப்ஸ்,लेज़ चिप्स"),
    ("FMCG-027", "Red Label Natural Care Tea 250g", "Brooke Bond", "Beverages", "250g", "packet", 20, 10, 5.0, 148.0, 390, "red label,brooke bond,ரெட் லேபிள்,रेड लेबल"),
    ("FMCG-028", "Horlicks Classic Malt 500g", "Horlicks", "Beverages", "500g", "jar", 12, 6, 18.0, 265.0, 250, "horlicks,ஹார்லிக்ஸ்,हॉर्लिक्स"),
    ("FMCG-029", "Tide Plus Extra Power 1kg", "Tide", "Detergent", "1kg", "packet", 12, 12, 18.0, 138.0, 480, "tide,tide plus,டைட்,टाइड"),
    ("FMCG-030", "Saffola Gold Blended Oil 1L", "Saffola", "Edible Oil", "1L", "pouch", 12, 12, 5.0, 175.0, 410, "saffola,saffola gold,சபோலா எண்ணெய்,सफोला तेल"),
]


def seed_database(conn: sqlite3.Connection) -> None:
    cur = conn.cursor()

    existing_products = cur.execute("SELECT COUNT(*) FROM products").fetchone()[0]
    if existing_products == 0:
        cur.executemany(
            """
            INSERT INTO products (
                sku_code, name, brand, category, pack_size, base_unit,
                units_per_case, units_per_box, gst_rate, unit_price, stock_qty, aliases
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            SAMPLE_PRODUCTS,
        )

    existing_stores = cur.execute("SELECT COUNT(*) FROM stores").fetchone()[0]
    if existing_stores == 0:
        cur.executemany(
            """
            INSERT INTO stores (
                store_code, name, owner_name, phone, city, state,
                preferred_language, credit_limit, outstanding_balance, is_vip, payment_terms_days
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            SAMPLE_STORES,
        )

    existing_dist = cur.execute("SELECT COUNT(*) FROM distributors").fetchone()[0]
    if existing_dist == 0:
        cur.executemany(
            """
            INSERT INTO distributors (
                distributor_code, name, contact_person, phone, city, preferred_language, gstin
            ) VALUES (?, ?, ?, ?, ?, ?, ?)
            """,
            SAMPLE_DISTRIBUTORS,
        )

    existing_orders = cur.execute("SELECT COUNT(*) FROM orders").fetchone()[0]
    if existing_orders == 0:
        cur.execute(
            """
            INSERT INTO orders (
                order_number, store_id, distributor_id, source_type, source_language,
                raw_input_text, status, subtotal, gst_total, grand_total,
                needs_manual_review, warehouse_ticket_text
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                "ORD-2026-0001",
                1,
                1,
                "voice",
                "ta-IN",
                "2 case Surf Excel 1kg, 5 box Parle-G, 3 bag Aashirvaad Atta 5kg",
                "confirmed",
                7010.0,
                1045.8,
                8055.8,
                0,
                "Store: Sri Murugan Stores | 24x Surf Excel 1kg, 60x Parle-G 200g, 18x Aashirvaad Atta 5kg",
            ),
        )
        order_id = cur.lastrowid
        cur.executemany(
            """
            INSERT INTO order_items (
                order_id, product_id, sku_code, product_name, raw_text,
                quantity, unit, normalized_units, unit_price, gst_rate,
                line_subtotal, line_gst, line_total, confidence, match_status
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            [
                (order_id, 1, "FMCG-001", "Surf Excel Quick Wash 1kg", "2 case Surf Excel 1kg", 2, "case", 24, 195.0, 18.0, 4680.0, 842.4, 5522.4, 0.98, "matched"),
                (order_id, 2, "FMCG-002", "Parle-G Gold Biscuits 200g", "5 box Parle-G", 5, "box", 60, 20.0, 18.0, 1200.0, 216.0, 1416.0, 0.96, "matched"),
            ],
        )

    existing_khata = cur.execute("SELECT COUNT(*) FROM khata").fetchone()[0]
    if existing_khata == 0:
        cur.executemany(
            """
            INSERT INTO khata (store_id, order_id, entry_type, amount, balance_after, due_date, days_overdue, notes)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """,
            [
                (1, 1, "invoice", 12500.0, 12500.0, "2027-01-05", 0, "Regular monthly replenishment — VIP store"),
                (2, None, "invoice", 44500.0, 44500.0, "2026-12-01", 24, "Overdue balance near credit limit (89% utilized)"),
                (3, None, "payment", -15000.0, 8200.0, "2027-01-10", 0, "NEFT payment received on time"),
                (4, None, "invoice", 38500.0, 38500.0, "2026-11-28", 27, "High credit utilization (96%) — overdue 27 days"),
                (5, None, "invoice", 18000.0, 18000.0, "2026-12-28", 0, "Current invoice within credit terms"),
            ],
        )

    settings = get_settings()
    admin_pw = (os.getenv("ADMIN_PASSWORD") or os.getenv("ADMIN_DEMO_PASSWORD") or "").strip()
    eval_pw = (os.getenv("EVALUATOR_PASSWORD") or "").strip()
    eval_dist_pw = (os.getenv("EVALUATOR_DIST_PASSWORD") or "").strip()

    if settings.is_production:
        if settings.auth_secret_key == "dev-only-kiranavaani-secret-change-in-prod" or len(settings.auth_secret_key) < 16:
            raise RuntimeError("Production startup blocked: AUTH_SECRET_KEY must be explicitly configured (>=16 chars).")
        if not admin_pw or admin_pw in FORBIDDEN_DEFAULT_ADMIN_PASSWORDS or len(admin_pw) < 12:
            raise RuntimeError("Production startup blocked: strong ADMIN_PASSWORD (>=12 chars, non-default) must be set.")
        if eval_pw and (eval_pw in FORBIDDEN_DEFAULT_ADMIN_PASSWORDS or len(eval_pw) < 12):
            raise RuntimeError("Production startup blocked: EVALUATOR_PASSWORD must be >=12 chars and non-default.")
        if eval_dist_pw and (eval_dist_pw in FORBIDDEN_DEFAULT_ADMIN_PASSWORDS or len(eval_dist_pw) < 12):
            raise RuntimeError("Production startup blocked: EVALUATOR_DIST_PASSWORD must be >=12 chars and non-default.")

    from backend.core.auth import verify_password
    from backend.utils.logger import get_logger
    seed_logger = get_logger(__name__)

    def _provision_or_rotate_managed_user(
        username: str,
        raw_password: str,
        role: str,
        store_id: int | None,
        distributor_id: int | None,
    ) -> None:
        if not raw_password:
            return
        row = cur.execute(
            "SELECT id, password_hash, token_version FROM users WHERE username = ?",
            (username,),
        ).fetchone()
        if row is None:
            cur.execute(
                """
                INSERT INTO users (username, password_hash, role, store_id, distributor_id, token_version)
                VALUES (?, ?, ?, ?, ?, 1)
                """,
                (username, _hash_password(raw_password), role, store_id, distributor_id),
            )
            seed_logger.info("Provisioned managed account '%s' (role=%s)", username, role)
        elif settings.is_production and not verify_password(raw_password, row["password_hash"]):
            # Password changed in production env -> rotate hash and bump token_version to invalidate old sessions
            new_tv = int(row["token_version"]) + 1
            cur.execute(
                "UPDATE users SET password_hash = ?, token_version = ? WHERE id = ?",
                (_hash_password(raw_password), new_tv, row["id"]),
            )
            seed_logger.info("Rotated password and invalidated sessions for '%s' (token_version=%d)", username, new_tv)

    if settings.is_production:
        # In production: provision/rotate managed accounts safely even if users table already has rows
        _provision_or_rotate_managed_user("admin", admin_pw, "admin", 1, 1)
        _provision_or_rotate_managed_user("evaluator_kirana", eval_pw, "kirana", 1, None)
        _provision_or_rotate_managed_user("evaluator_dist", eval_dist_pw, "distributor", None, 1)
    else:
        existing_users = cur.execute("SELECT COUNT(*) FROM users").fetchone()[0]
        if existing_users == 0:
            users_to_seed = [
                ("kirana_1", _hash_password("kirana123"), "kirana", 1, None),
                ("kirana_2", _hash_password("kirana123"), "kirana", 2, None),
                ("distributor_1", _hash_password("dist123"), "distributor", None, 1),
                ("distributor_2", _hash_password("dist123"), "distributor", None, 2),
                ("tester_1", _hash_password("tester123"), "tester", None, None),
            ]
            if admin_pw:
                users_to_seed.append(("admin", _hash_password(admin_pw), "admin", 1, 1))
            cur.executemany(
                """
                INSERT INTO users (username, password_hash, role, store_id, distributor_id)
                VALUES (?, ?, ?, ?, ?)
                """,
                users_to_seed,
            )
