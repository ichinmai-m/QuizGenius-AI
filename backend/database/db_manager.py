import sqlite3
import os
from werkzeug.security import generate_password_hash

DB_PATH = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'quiz_genius.db')
SCHEMA_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'schema.sql')

def get_db_connection():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    # Enable foreign keys
    conn.execute("PRAGMA foreign_keys = ON;")
    return conn

def init_db():
    print(f"Initializing database at: {DB_PATH}")
    if not os.path.exists(SCHEMA_PATH):
        raise FileNotFoundError(f"Schema file not found at: {SCHEMA_PATH}")

    with get_db_connection() as conn:
        with open(SCHEMA_PATH, 'r') as f:
            conn.executescript(f.read())
        conn.commit()

    # Seed a default admin user if not present
    seed_admin()

def seed_admin():
    admin_email = os.environ.get("ADMIN_EMAIL", "").strip().lower()
    admin_password = os.environ.get("ADMIN_PASSWORD", "")
    admin_name = os.environ.get("ADMIN_NAME", "Admin").strip() or "Admin"

    placeholder_emails = {"your_admin_email_here", "admin@example.com"}
    placeholder_passwords = {"your_strong_admin_password_here", "your_admin_password_here"}

    if not admin_email and not admin_password:
        print("INFO: No initial admin account seeded. Set ADMIN_EMAIL and ADMIN_PASSWORD in backend/.env to create one.")
        return

    if not admin_email or not admin_password:
        print("WARNING: Skipping admin seeding. Both ADMIN_EMAIL and ADMIN_PASSWORD must be configured.")
        return

    if admin_email in placeholder_emails or admin_password.strip() in placeholder_passwords:
        print("WARNING: Skipping admin seeding. Replace placeholder ADMIN_EMAIL / ADMIN_PASSWORD values in backend/.env.")
        return

    if len(admin_password) < 8:
        print("WARNING: Skipping admin seeding. ADMIN_PASSWORD must be at least 8 characters long.")
        return

    user = query_db("SELECT id, is_admin FROM users WHERE email = ?", (admin_email,), one=True)
    if not user:
        hashed_password = generate_password_hash(admin_password)
        execute_db(
            "INSERT INTO users (name, email, password, is_admin) VALUES (?, ?, ?, ?)",
            (admin_name, admin_email, hashed_password, 1)
        )
        print("Initial admin user seeded successfully.")
    elif not user["is_admin"]:
        print("WARNING: Skipping admin seeding because the configured ADMIN_EMAIL belongs to a non-admin account.")

def query_db(query, args=(), one=False):
    conn = get_db_connection()
    cursor = conn.cursor()
    try:
        cursor.execute(query, args)
        rv = cursor.fetchall()
        # Convert sqlite3.Row to dict
        result = [dict(row) for row in rv]
        return (result[0] if result else None) if one else result
    finally:
        cursor.close()
        conn.close()

def execute_db(query, args=()):
    conn = get_db_connection()
    cursor = conn.cursor()
    try:
        cursor.execute(query, args)
        conn.commit()
        return cursor.rowcount
    finally:
        cursor.close()
        conn.close()

def insert_db(query, args=()):
    conn = get_db_connection()
    cursor = conn.cursor()
    try:
        cursor.execute(query, args)
        conn.commit()
        return cursor.lastrowid
    finally:
        cursor.close()
        conn.close()
