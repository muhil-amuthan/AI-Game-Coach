"""
Database module for AI Game Coach.
Provides persistent SQLite storage for users and chat history.
Zero-dependency setup using Python's built-in sqlite3.
"""

import os
import sqlite3
from datetime import datetime
from contextlib import contextmanager

# ─────────────────────────────────────────────
#  Database Configuration & Connection
# ─────────────────────────────────────────────
def get_db_path() -> str:
    """Resolve the SQLite database path from environment or default instance dir."""
    db_path = os.getenv("DATABASE_PATH")
    if db_path:
        # Ensure parent directory exists if specified
        parent = os.path.dirname(db_path)
        if parent:
            os.makedirs(parent, exist_ok=True)
        return db_path

    # Default to instance/ai_game_coach.db relative to this file
    base_dir = os.path.abspath(os.path.dirname(__file__))
    instance_dir = os.path.join(base_dir, "instance")
    os.makedirs(instance_dir, exist_ok=True)
    return os.path.join(instance_dir, "ai_game_coach.db")


@contextmanager
def get_db_connection():
    """Context manager for SQLite database connection with row factory."""
    db_path = get_db_path()
    conn = sqlite3.connect(db_path, timeout=10.0)
    conn.row_factory = sqlite3.Row
    try:
        yield conn
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


# ─────────────────────────────────────────────
#  Schema Initialization
# ─────────────────────────────────────────────
def init_db():
    """Initialize database tables if they do not already exist."""
    with get_db_connection() as conn:
        cursor = conn.cursor()

        # Users table
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS users (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                username TEXT UNIQUE NOT NULL,
                email TEXT UNIQUE NOT NULL,
                password_hash TEXT NOT NULL,
                created_at TEXT NOT NULL,
                sessions INTEGER DEFAULT 0,
                messages_sent INTEGER DEFAULT 0,
                favorite_game TEXT DEFAULT 'general',
                rank_points INTEGER DEFAULT 0
            )
        """)

        # Chat logs table
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS chat_logs (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                username TEXT NOT NULL,
                game TEXT NOT NULL,
                message TEXT NOT NULL,
                response TEXT NOT NULL,
                timestamp TEXT NOT NULL
            )
        """)

        # Gemini conversation turns survive worker restarts and are shared by workers.
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS conversation_messages (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                session_id TEXT NOT NULL,
                role TEXT NOT NULL CHECK(role IN ('user', 'model')),
                content TEXT NOT NULL,
                created_at TEXT NOT NULL
            )
        """)
        cursor.execute("""
            CREATE INDEX IF NOT EXISTS idx_conversation_session_id
            ON conversation_messages(session_id, id)
        """)

        # Guest usage survives worker restarts and is shared by all workers.
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS guest_sessions (
                session_id TEXT PRIMARY KEY,
                message_count INTEGER NOT NULL DEFAULT 0,
                created_at TEXT NOT NULL,
                updated_at TEXT NOT NULL
            )
        """)

        # Indexes for fast querying
        cursor.execute("CREATE INDEX IF NOT EXISTS idx_users_username ON users(username)")
        cursor.execute("CREATE INDEX IF NOT EXISTS idx_users_email ON users(email)")
        cursor.execute("CREATE INDEX IF NOT EXISTS idx_chat_logs_username ON chat_logs(username)")
        cursor.execute("CREATE INDEX IF NOT EXISTS idx_chat_logs_game ON chat_logs(game)")


# ─────────────────────────────────────────────
#  User Management Queries
# ─────────────────────────────────────────────
def get_user(username: str) -> dict | None:
    """Retrieve user dictionary by username."""
    if not username:
        return None
    with get_db_connection() as conn:
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM users WHERE username = ?", (username.lower().strip(),))
        row = cursor.fetchone()
        if not row:
            return None
        return {
            "id": row["id"],
            "username": row["username"],
            "email": row["email"],
            "password_hash": row["password_hash"],
            "created_at": row["created_at"],
            "stats": {
                "sessions": row["sessions"],
                "messages_sent": row["messages_sent"],
                "favorite_game": row["favorite_game"],
                "rank_points": row["rank_points"]
            }
        }


def get_user_by_email(email: str) -> dict | None:
    """Retrieve user dictionary by email."""
    if not email:
        return None
    with get_db_connection() as conn:
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM users WHERE email = ?", (email.lower().strip(),))
        row = cursor.fetchone()
        if not row:
            return None
        return {
            "id": row["id"],
            "username": row["username"],
            "email": row["email"],
            "password_hash": row["password_hash"],
            "created_at": row["created_at"],
            "stats": {
                "sessions": row["sessions"],
                "messages_sent": row["messages_sent"],
                "favorite_game": row["favorite_game"],
                "rank_points": row["rank_points"]
            }
        }


def create_user(username: str, email: str, password_hash: str) -> dict:
    """Insert a new user and return user record."""
    username = username.lower().strip()
    email = email.lower().strip()
    created_at = datetime.now().isoformat()

    with get_db_connection() as conn:
        cursor = conn.cursor()
        cursor.execute(
            """
            INSERT INTO users (username, email, password_hash, created_at, sessions, messages_sent, favorite_game, rank_points)
            VALUES (?, ?, ?, ?, 0, 0, 'general', 0)
            """,
            (username, email, password_hash, created_at)
        )
        user_id = cursor.lastrowid

    return {
        "id": user_id,
        "username": username,
        "email": email,
        "password_hash": password_hash,
        "created_at": created_at,
        "stats": {
            "sessions": 0,
            "messages_sent": 0,
            "favorite_game": "general",
            "rank_points": 0
        }
    }


def increment_user_session(username: str):
    """Increment user login session count."""
    with get_db_connection() as conn:
        cursor = conn.cursor()
        cursor.execute(
            "UPDATE users SET sessions = sessions + 1 WHERE username = ?",
            (username.lower().strip(),)
        )


def update_user_stats(username: str, game_type: str):
    """Increment messages_sent count, update favorite_game and rank_points."""
    with get_db_connection() as conn:
        cursor = conn.cursor()
        cursor.execute(
            """
            UPDATE users
            SET messages_sent = messages_sent + 1,
                favorite_game = ?,
                rank_points = rank_points + 10
            WHERE username = ?
            """,
            (game_type, username.lower().strip())
        )


# ─────────────────────────────────────────────
#  Chat Logs Management Queries
# ─────────────────────────────────────────────
def save_chat_log(username: str, game: str, message: str, response: str):
    """Save a chat message and AI response to the database."""
    username = username.lower().strip()
    now = datetime.now().isoformat()
    with get_db_connection() as conn:
        cursor = conn.cursor()
        cursor.execute(
            """
            INSERT INTO chat_logs (username, game, message, response, timestamp)
            VALUES (?, ?, ?, ?, ?)
            """,
            (username, game, message, response, now)
        )


def get_user_history(username: str, game_filter: str = None) -> list:
    """Get chat history list for user, optionally filtered by game."""
    username = username.lower().strip()
    with get_db_connection() as conn:
        cursor = conn.cursor()
        if game_filter:
            cursor.execute(
                """
                SELECT game, message, response, timestamp
                FROM chat_logs
                WHERE username = ? AND game = ?
                ORDER BY id ASC
                """,
                (username, game_filter)
            )
        else:
            cursor.execute(
                """
                SELECT game, message, response, timestamp
                FROM chat_logs
                WHERE username = ?
                ORDER BY id ASC
                """,
                (username,)
            )
        rows = cursor.fetchall()
        return [
            {
                "game": r["game"],
                "message": r["message"],
                "response": r["response"],
                "timestamp": r["timestamp"]
            }
            for r in rows
        ]


def get_recent_sessions(username: str, limit: int = 5) -> list:
    """Get the most recent chat log entries for a user profile."""
    username = username.lower().strip()
    with get_db_connection() as conn:
        cursor = conn.cursor()
        cursor.execute(
            """
            SELECT game, message, response, timestamp
            FROM chat_logs
            WHERE username = ?
            ORDER BY id DESC
            LIMIT ?
            """,
            (username, limit)
        )
        rows = cursor.fetchall()
        # Return in chronological order
        return [
            {
                "game": r["game"],
                "message": r["message"],
                "response": r["response"],
                "timestamp": r["timestamp"]
            }
            for r in reversed(rows)
        ]


def get_leaderboard(limit: int = 10) -> list:
    """Get top users ranked by messages sent."""
    with get_db_connection() as conn:
        cursor = conn.cursor()
        cursor.execute(
            """
            SELECT username, messages_sent, sessions, favorite_game, rank_points
            FROM users
            ORDER BY messages_sent DESC, rank_points DESC
            LIMIT ?
            """,
            (limit,)
        )
        rows = cursor.fetchall()
        return [
            {
                "username": r["username"],
                "messages_sent": r["messages_sent"],
                "sessions": r["sessions"],
                "favorite_game": r["favorite_game"],
                "rank_points": r["rank_points"]
            }
            for r in rows
        ]


def check_db_health() -> bool:
    """Verify database connection and query readiness."""
    try:
        with get_db_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("SELECT 1")
            return cursor.fetchone() is not None
    except Exception:
        return False



def clear_user_history(username: str) -> int:
    """Delete persisted chat messages for one user and return the deleted count."""
    username = username.lower().strip()
    with get_db_connection() as conn:
        cursor = conn.cursor()
        cursor.execute("DELETE FROM chat_logs WHERE username = ?", (username,))
        return cursor.rowcount


def get_guest_message_count(session_id: str) -> int:
    """Return the persisted message count for a guest session."""
    with get_db_connection() as conn:
        cursor = conn.cursor()
        cursor.execute(
            "SELECT message_count FROM guest_sessions WHERE session_id = ?",
            (session_id,)
        )
        row = cursor.fetchone()
        return int(row["message_count"]) if row else 0


def consume_guest_message(session_id: str, limit: int = 5) -> int | None:
    """Atomically reserve one guest message; return the new count or None at the limit."""
    now = datetime.now().isoformat()
    with get_db_connection() as conn:
        cursor = conn.cursor()
        cursor.execute(
            """
            INSERT OR IGNORE INTO guest_sessions
                (session_id, message_count, created_at, updated_at)
            VALUES (?, 0, ?, ?)
            """,
            (session_id, now, now)
        )
        cursor.execute(
            """
            UPDATE guest_sessions
            SET message_count = message_count + 1, updated_at = ?
            WHERE session_id = ? AND message_count < ?
            """,
            (now, session_id, limit)
        )
        if cursor.rowcount == 0:
            return None
        cursor.execute(
            "SELECT message_count FROM guest_sessions WHERE session_id = ?",
            (session_id,)
        )
        return int(cursor.fetchone()["message_count"])


def release_guest_message(session_id: str) -> None:
    """Return a reserved guest message when the AI request fails."""
    now = datetime.now().isoformat()
    with get_db_connection() as conn:
        cursor = conn.cursor()
        cursor.execute(
            """
            UPDATE guest_sessions
            SET message_count = CASE WHEN message_count > 0 THEN message_count - 1 ELSE 0 END,
                updated_at = ?
            WHERE session_id = ?
            """,
            (now, session_id)
        )



# ─────────────────────────────────────────────
# Persistent AI Conversation Memory
# ─────────────────────────────────────────────
def get_conversation_history(session_id: str, limit: int = 40) -> list:
    """Load the most recent Gemini-compatible turns for a session."""
    with get_db_connection() as conn:
        cursor = conn.cursor()
        cursor.execute(
            """
            SELECT role, content FROM conversation_messages
            WHERE session_id = ? ORDER BY id DESC LIMIT ?
            """,
            (session_id, limit)
        )
        rows = list(reversed(cursor.fetchall()))

        # Upgrade older authenticated chat logs into the new context store
        # on first use, so existing players do not lose their prior context.
        if not rows and session_id.startswith("session_"):
            username = session_id[len("session_"):].lower()
            cursor.execute(
                """
                SELECT message, response FROM chat_logs
                WHERE username = ? ORDER BY id DESC LIMIT 20
                """,
                (username,)
            )
            legacy_turns = list(reversed(cursor.fetchall()))
            now = datetime.now().isoformat()
            for turn in legacy_turns:
                cursor.executemany(
                    """
                    INSERT INTO conversation_messages (session_id, role, content, created_at)
                    VALUES (?, ?, ?, ?)
                    """,
                    [
                        (session_id, "user", turn["message"], now),
                        (session_id, "model", turn["response"], now)
                    ]
                )
            rows = []
            for turn in legacy_turns:
                rows.extend([
                    {"role": "user", "content": turn["message"]},
                    {"role": "model", "content": turn["response"]}
                ])

        return [{"role": row["role"], "parts": [row["content"]]} for row in rows]


def save_conversation_exchange(session_id: str, user_message: str, assistant_response: str) -> None:
    """Persist a complete user/assistant exchange in one transaction."""
    now = datetime.now().isoformat()
    with get_db_connection() as conn:
        cursor = conn.cursor()
        cursor.executemany(
            """
            INSERT INTO conversation_messages (session_id, role, content, created_at)
            VALUES (?, ?, ?, ?)
            """,
            [(session_id, "user", user_message, now),
             (session_id, "model", assistant_response, now)]
        )
        cursor.execute(
            """
            DELETE FROM conversation_messages
            WHERE session_id = ? AND id NOT IN (
                SELECT id FROM conversation_messages
                WHERE session_id = ? ORDER BY id DESC LIMIT 40
            )
            """,
            (session_id, session_id)
        )


def clear_conversation_history(session_id: str) -> int:
    """Delete persisted AI context for a session."""
    with get_db_connection() as conn:
        cursor = conn.cursor()
        cursor.execute("DELETE FROM conversation_messages WHERE session_id = ?", (session_id,))
        return cursor.rowcount
