import json
import sqlite3
from pathlib import Path
from typing import Any, Dict, List, Optional


class Storage:
    def __init__(self, db_path: str = "/tmp/bot_data.db") -> None:
        self.db_path = db_path
        Path(self.db_path).parent.mkdir(parents=True, exist_ok=True)
        self._init_db()

    def _connect(self) -> sqlite3.Connection:
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        return conn

    def _init_db(self) -> None:
        with self._connect() as conn:
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS users (
                    user_id INTEGER PRIMARY KEY,
                    username TEXT,
                    first_name TEXT,
                    lang TEXT DEFAULT 'bn',
                    preset_json TEXT DEFAULT '{}',
                    created_at TEXT DEFAULT CURRENT_TIMESTAMP,
                    last_seen TEXT DEFAULT CURRENT_TIMESTAMP
                )
                """
            )
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS activity_logs (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    user_id INTEGER,
                    action TEXT,
                    platform TEXT,
                    status TEXT,
                    created_at TEXT DEFAULT CURRENT_TIMESTAMP
                )
                """
            )
            conn.commit()

    def upsert_user(
        self,
        user_id: int,
        username: Optional[str] = None,
        first_name: Optional[str] = None,
    ) -> None:
        with self._connect() as conn:
            conn.execute(
                """
                INSERT INTO users (user_id, username, first_name)
                VALUES (?, ?, ?)
                ON CONFLICT(user_id) DO UPDATE SET
                    username = COALESCE(excluded.username, users.username),
                    first_name = COALESCE(excluded.first_name, users.first_name),
                    last_seen = CURRENT_TIMESTAMP
                """,
                (user_id, username, first_name),
            )
            conn.commit()

    def log_activity(
        self,
        user_id: int,
        action: str,
        platform: str = "general",
        status: str = "ok",
    ) -> None:
        with self._connect() as conn:
            conn.execute(
                """
                INSERT INTO activity_logs (user_id, action, platform, status)
                VALUES (?, ?, ?, ?)
                """,
                (user_id, action, platform, status),
            )
            conn.commit()

    def get_stats(self) -> Dict[str, Any]:
        with self._connect() as conn:
            total_users = conn.execute("SELECT COUNT(*) AS c FROM users").fetchone()["c"]
            total_actions = conn.execute(
                "SELECT COUNT(*) AS c FROM activity_logs"
            ).fetchone()["c"]
            top_platforms = [
                dict(row)
                for row in conn.execute(
                    """
                    SELECT platform, COUNT(*) AS count
                    FROM activity_logs
                    GROUP BY platform
                    ORDER BY count DESC
                    LIMIT 5
                    """
                ).fetchall()
            ]
        return {
            "total_users": total_users,
            "total_actions": total_actions,
            "top_platforms": top_platforms,
        }

    def get_all_user_ids(self) -> List[int]:
        with self._connect() as conn:
            rows = conn.execute("SELECT user_id FROM users").fetchall()
        return [int(r["user_id"]) for r in rows]

    def set_user_preset(self, user_id: int, preset: Dict[str, Any]) -> None:
        payload = json.dumps(preset, ensure_ascii=False)
        with self._connect() as conn:
            conn.execute(
                "UPDATE users SET preset_json = ? WHERE user_id = ?",
                (payload, user_id),
            )
            conn.commit()

    def get_user_preset(self, user_id: int) -> Dict[str, Any]:
        with self._connect() as conn:
            row = conn.execute(
                "SELECT preset_json FROM users WHERE user_id = ?",
                (user_id,),
            ).fetchone()
        if not row or not row["preset_json"]:
            return {}
        try:
            return json.loads(row["preset_json"])
        except json.JSONDecodeError:
            return {}
