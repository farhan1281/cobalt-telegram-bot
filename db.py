import os
import sqlite3
import time
from config import Config


def get_conn():
    os.makedirs(os.path.dirname(Config.DB_PATH) or ".", exist_ok=True)
    conn = sqlite3.connect(Config.DB_PATH, check_same_thread=False)
    conn.row_factory = sqlite3.Row
    return conn


def _ensure_users_columns(conn: sqlite3.Connection):
    cols = {
        row["name"]
        for row in conn.execute("PRAGMA table_info(users)").fetchall()
    }
    if not cols:
        return

    migrations = [
        ("tier", "TEXT DEFAULT 'free'"),
        ("vip_until", "INTEGER DEFAULT 0"),
        ("banned", "INTEGER DEFAULT 0"),
        ("lang", "TEXT DEFAULT 'bn'"),
        ("streak", "INTEGER DEFAULT 0"),
        ("last_active_day", "TEXT DEFAULT ''"),
        ("referred_by", "INTEGER"),
        ("created_at", "INTEGER"),
    ]
    for col_name, col_def in migrations:
        if col_name not in cols:
            conn.execute(f"ALTER TABLE users ADD COLUMN {col_name} {col_def}")


def init_db():
    with get_conn() as conn:
        conn.executescript("""
        CREATE TABLE IF NOT EXISTS users (
            user_id INTEGER PRIMARY KEY,
            tier TEXT DEFAULT 'free',
            vip_until INTEGER DEFAULT 0,
            banned INTEGER DEFAULT 0,
            lang TEXT DEFAULT 'bn',
            streak INTEGER DEFAULT 0,
            last_active_day TEXT DEFAULT '',
            referred_by INTEGER,
            created_at INTEGER
        );
        CREATE TABLE IF NOT EXISTS usage_daily (
            user_id INTEGER,
            day_key TEXT,
            count INTEGER DEFAULT 0,
            PRIMARY KEY (user_id, day_key)
        );
        CREATE TABLE IF NOT EXISTS cache_files (
            url_hash TEXT PRIMARY KEY,
            file_id TEXT NOT NULL,
            media_type TEXT DEFAULT 'video',
            created_at INTEGER
        );
        CREATE TABLE IF NOT EXISTS history (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER,
            url TEXT,
            title TEXT,
            created_at INTEGER
        );
        CREATE TABLE IF NOT EXISTS coupons (
            code TEXT PRIMARY KEY,
            days INTEGER DEFAULT 7,
            uses_left INTEGER DEFAULT 1
        );
        """)
        _ensure_users_columns(conn)


def ensure_user(user_id: int, referred_by: int | None = None):
    now = int(time.time())
    with get_conn() as conn:
        row = conn.execute("SELECT user_id FROM users WHERE user_id = ?", (user_id,)).fetchone()
        if not row:
            ref = referred_by if referred_by and referred_by != user_id else None
            conn.execute(
                "INSERT INTO users (user_id, referred_by, created_at) VALUES (?, ?, ?)",
                (user_id, ref, now),
            )


def is_vip(user_id: int) -> bool:
    with get_conn() as conn:
        row = conn.execute("SELECT tier, vip_until FROM users WHERE user_id = ?", (user_id,)).fetchone()
        if not row:
            return False
        if row["tier"] in ("vip", "pro") and row["vip_until"] > int(time.time()):
            return True
        if row["tier"] != "free" and row["vip_until"] <= int(time.time()):
            conn.execute("UPDATE users SET tier = 'free', vip_until = 0 WHERE user_id = ?", (user_id,))
        return False


def check_and_consume_quota(user_id: int) -> tuple[bool, int]:
    if is_vip(user_id):
        return True, 9999
    day_key = time.strftime("%Y-%m-%d")
    with get_conn() as conn:
        row = conn.execute(
            "SELECT count FROM usage_daily WHERE user_id = ? AND day_key = ?",
            (user_id, day_key),
        ).fetchone()
        used = row["count"] if row else 0
        if used >= Config.MAX_FREE_DAILY_QUOTA:
            return False, 0
        conn.execute(
            """
            INSERT INTO usage_daily (user_id, day_key, count) VALUES (?, ?, 1)
            ON CONFLICT(user_id, day_key) DO UPDATE SET count = count + 1
            """,
            (user_id, day_key),
        )
        return True, Config.MAX_FREE_DAILY_QUOTA - (used + 1)


def get_cached_file(url_hash: str):
    with get_conn() as conn:
        return conn.execute("SELECT * FROM cache_files WHERE url_hash = ?", (url_hash,)).fetchone()


def save_cached_file(url_hash: str, file_id: str, media_type: str = "video"):
    with get_conn() as conn:
        conn.execute(
            "INSERT OR REPLACE INTO cache_files (url_hash, file_id, media_type, created_at) VALUES (?, ?, ?, ?)",
            (url_hash, file_id, media_type, int(time.time())),
        )
