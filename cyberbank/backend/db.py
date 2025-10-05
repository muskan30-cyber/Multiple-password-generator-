from __future__ import annotations
import sqlite3
from pathlib import Path
from datetime import datetime
from typing import Optional, Dict, Any, Tuple

_DB_PATH = Path(__file__).with_name("data.db")


def _connect() -> sqlite3.Connection:
    conn = sqlite3.connect(_DB_PATH, check_same_thread=False)
    conn.row_factory = sqlite3.Row
    return conn


def init_db() -> None:
    _DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    conn = _connect()
    try:
        cur = conn.cursor()
        cur.execute(
            """
            CREATE TABLE IF NOT EXISTS users (
                user_id TEXT PRIMARY KEY,
                device_id TEXT,
                blocked INTEGER DEFAULT 0,
                created_at TEXT
            );
            """
        )
        cur.execute(
            """
            CREATE TABLE IF NOT EXISTS transactions (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id TEXT,
                device_id TEXT,
                qr_raw TEXT,
                risk REAL,
                decision TEXT,
                reason TEXT,
                created_at TEXT
            );
            """
        )
        cur.execute("CREATE INDEX IF NOT EXISTS idx_txn_user_created ON transactions(user_id, created_at);")
        conn.commit()
    finally:
        conn.close()


essential_user_cols = ["user_id", "device_id", "blocked", "created_at"]


def upsert_user(user_id: str, device_id: str) -> Dict[str, Any]:
    now = datetime.utcnow().isoformat()
    conn = _connect()
    try:
        cur = conn.cursor()
        cur.execute("SELECT user_id FROM users WHERE user_id = ?", (user_id,))
        exists = cur.fetchone() is not None
        if exists:
            cur.execute("UPDATE users SET device_id = ?, created_at = created_at WHERE user_id = ?", (device_id, user_id))
        else:
            cur.execute(
                "INSERT INTO users (user_id, device_id, blocked, created_at) VALUES (?, ?, 0, ?)",
                (user_id, device_id, now),
            )
        conn.commit()
        return get_user(user_id)  # type: ignore[return-value]
    finally:
        conn.close()


def get_user(user_id: str) -> Optional[Dict[str, Any]]:
    conn = _connect()
    try:
        cur = conn.cursor()
        cur.execute("SELECT user_id, device_id, blocked, created_at FROM users WHERE user_id = ?", (user_id,))
        row = cur.fetchone()
        if not row:
            return None
        return {k: row[k] for k in essential_user_cols}
    finally:
        conn.close()


def verify_device(user_id: str, device_id: str) -> Tuple[bool, bool, bool]:
    """Return (exists, device_match, blocked)."""
    user = get_user(user_id)
    if not user:
        return False, False, False
    device_match = (user["device_id"] == device_id)
    blocked = bool(user["blocked"])
    return True, device_match, blocked


def log_transaction(user_id: str, device_id: str, qr_raw: str, risk: float, decision: str, reason: str) -> None:
    now = datetime.utcnow().isoformat()
    conn = _connect()
    try:
        cur = conn.cursor()
        cur.execute(
            "INSERT INTO transactions (user_id, device_id, qr_raw, risk, decision, reason, created_at) VALUES (?, ?, ?, ?, ?, ?, ?)",
            (user_id, device_id, qr_raw, risk, decision, reason, now),
        )
        conn.commit()
    finally:
        conn.close()


def block_user(user_id: str) -> Optional[Dict[str, Any]]:
    conn = _connect()
    try:
        cur = conn.cursor()
        cur.execute("UPDATE users SET blocked = 1 WHERE user_id = ?", (user_id,))
        conn.commit()
        return get_user(user_id)
    finally:
        conn.close()
