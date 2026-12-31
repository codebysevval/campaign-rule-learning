import json
import os
import sqlite3
from functools import wraps
from flask import jsonify, session
from werkzeug.security import check_password_hash, generate_password_hash

DB_PATH = os.environ.get("PROMOLENS_DB_PATH", "promolens.db")
DATABASE_URL = os.environ.get("DATABASE_URL", "").strip()

def _use_pg() -> bool:
    return DATABASE_URL.startswith(("postgres://", "postgresql://"))

def get_conn():
    if _use_pg():
        import psycopg
        return psycopg.connect(DATABASE_URL)
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn

def init_auth_db():
    with get_conn() as conn:
        cur = conn.cursor()
        if _use_pg():
            cur.execute("""
                CREATE TABLE IF NOT EXISTS users (
                    id SERIAL PRIMARY KEY,
                    username TEXT UNIQUE NOT NULL,
                    password_hash TEXT NOT NULL
                )
            """)
            cur.execute("""
                CREATE TABLE IF NOT EXISTS user_rules (
                    id SERIAL PRIMARY KEY,
                    user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
                    site_domain TEXT NOT NULL,
                    rule_json TEXT NOT NULL,
                    UNIQUE(user_id, site_domain)
                )
            """)
        else:
            cur.execute("""
                CREATE TABLE IF NOT EXISTS users (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    username TEXT UNIQUE NOT NULL,
                    password_hash TEXT NOT NULL
                )
            """)
            cur.execute("""
                CREATE TABLE IF NOT EXISTS user_rules (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    user_id INTEGER NOT NULL,
                    site_domain TEXT NOT NULL,
                    rule_json TEXT NOT NULL,
                    UNIQUE(user_id, site_domain),
                    FOREIGN KEY(user_id) REFERENCES users(id)
                )
            """)
        conn.commit()

def create_user(username: str, password: str):
    u = username.strip().lower()
    pw_hash = generate_password_hash(password)
    with get_conn() as conn:
        cur = conn.cursor()
        ph = "%s" if _use_pg() else "?"
        cur.execute(
            f"INSERT INTO users (username, password_hash) VALUES ({ph}, {ph})",
            (u, pw_hash),
        )
        conn.commit()

def verify_user(username: str, password: str):
    u = username.strip().lower()
    with get_conn() as conn:
        cur = conn.cursor()
        ph = "%s" if _use_pg() else "?"
        cur.execute(f"SELECT id, username, password_hash FROM users WHERE username = {ph}", (u,))
        row = cur.fetchone()
        if not row:
            return None
        uid, uname, pw_hash = (row["id"], row["username"], row["password_hash"]) if isinstance(row, sqlite3.Row) else row
        return {"id": uid, "username": uname} if check_password_hash(pw_hash, password) else None

def upsert_user_rule(user_id: int, site_domain: str, rule_obj: dict):
    domain = site_domain.strip().lower()
    payload = json.dumps(rule_obj, ensure_ascii=False)
    with get_conn() as conn:
        cur = conn.cursor()
        if _use_pg():
            cur.execute("""
                INSERT INTO user_rules (user_id, site_domain, rule_json)
                VALUES (%s, %s, %s)
                ON CONFLICT (user_id, site_domain)
                DO UPDATE SET rule_json = EXCLUDED.rule_json
            """, (user_id, domain, payload))
        else:
            cur.execute("""
                INSERT INTO user_rules (user_id, site_domain, rule_json)
                VALUES (?, ?, ?)
                ON CONFLICT(user_id, site_domain)
                DO UPDATE SET rule_json = excluded.rule_json
            """, (user_id, domain, payload))
        conn.commit()

def list_user_rules(user_id: int) -> dict:
    with get_conn() as conn:
        cur = conn.cursor()
        ph = "%s" if _use_pg() else "?"
        cur.execute(f"SELECT site_domain, rule_json FROM user_rules WHERE user_id = {ph}", (user_id,))
        rows = cur.fetchall()
        out = {}
        for r in rows:
            domain, raw = (r["site_domain"], r["rule_json"]) if isinstance(r, sqlite3.Row) else r
            out[domain] = json.loads(raw)
        return out

def login_required_api(fn):
    @wraps(fn)
    def wrapper(*args, **kwargs):
        if not session.get("user_id"):
            return jsonify({"ok": False, "error": "Kural kaydetmek icin giris yapin."}), 401
        return fn(*args, **kwargs)
    return wrapper
