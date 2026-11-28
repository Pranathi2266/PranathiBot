
import sqlite3
import os
import secrets
from datetime import datetime

DB_PATH = "data/chatbot.db"


def get_connection():
    os.makedirs("data", exist_ok=True)

    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")

    return conn


def init_db():
    with get_connection() as conn:

        conn.execute("""
            CREATE TABLE IF NOT EXISTS conversations (
                thread_id TEXT PRIMARY KEY,
                title TEXT,
                created_at TEXT
            )
        """)

        conn.execute("""
            CREATE TABLE IF NOT EXISTS messages (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                thread_id TEXT,
                role TEXT,
                content TEXT,
                created_at TEXT
            )
        """)

        conn.execute("""
            CREATE TABLE IF NOT EXISTS memories (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                thread_id TEXT,
                content TEXT,
                created_at TEXT
            )
        """)

        # Add new columns to existing conversations table
        columns = [
            row["name"]
            for row in conn.execute(
                "PRAGMA table_info(conversations)"
            ).fetchall()
        ]

        if "is_pinned" not in columns:
            conn.execute("""
                ALTER TABLE conversations
                ADD COLUMN is_pinned INTEGER DEFAULT 0
            """)

        if "is_archived" not in columns:
            conn.execute("""
                ALTER TABLE conversations
                ADD COLUMN is_archived INTEGER DEFAULT 0
            """)

        if "share_token" not in columns:
            conn.execute("""
                ALTER TABLE conversations
                ADD COLUMN share_token TEXT
            """)
                # Global user memory (available across all conversations)
        conn.execute("""
            CREATE TABLE IF NOT EXISTS user_memories (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id TEXT NOT NULL,
                content TEXT NOT NULL,
                created_at TEXT,
                UNIQUE(user_id, content)
            )
        """)


def ensure_conversation(thread_id: str):
    with get_connection() as conn:
        conn.execute(
            """
            INSERT OR IGNORE INTO conversations
            (thread_id, title, created_at)
            VALUES (?, ?, ?)
            """,
            (thread_id, "New Chat", datetime.now().isoformat()),
        )


def save_message(thread_id: str, role: str, content: str):
    with get_connection() as conn:

        conn.execute(
            """
            INSERT INTO messages
            (thread_id, role, content, created_at)
            VALUES (?, ?, ?, ?)
            """,
            (
                thread_id,
                role,
                content,
                datetime.now().isoformat(),
            ),
        )

        if role == "user":
            conn.execute(
                """
                UPDATE conversations
                SET title = ?
                WHERE thread_id = ? AND title = 'New Chat'
                """,
                (content[:40], thread_id),
            )


def get_messages(thread_id: str):
    with get_connection() as conn:

        rows = conn.execute(
            """
            SELECT role, content
            FROM messages
            WHERE thread_id = ?
            ORDER BY id
            """,
            (thread_id,),
        ).fetchall()

        return [dict(row) for row in rows]


def list_conversations(include_archived=False):
    with get_connection() as conn:

        if include_archived:
            rows = conn.execute("""
                SELECT thread_id, title, is_pinned,
                       is_archived, share_token
                FROM conversations
                ORDER BY is_pinned DESC, created_at DESC
            """).fetchall()

        else:
            rows = conn.execute("""
                SELECT thread_id, title, is_pinned,
                       is_archived, share_token
                FROM conversations
                WHERE is_archived = 0
                ORDER BY is_pinned DESC, created_at DESC
            """).fetchall()

        return [dict(row) for row in rows]


# RENAME CONVERSATION
def rename_conversation(thread_id: str, new_title: str):
    new_title = new_title.strip()

    if not new_title:
        return False

    with get_connection() as conn:
        cursor = conn.execute(
            """
            UPDATE conversations
            SET title = ?
            WHERE thread_id = ?
            """,
            (new_title[:100], thread_id),
        )

        return cursor.rowcount > 0


# PIN / UNPIN CONVERSATION
def toggle_pin(thread_id: str):
    with get_connection() as conn:
        conn.execute(
            """
            UPDATE conversations
            SET is_pinned = CASE
                WHEN is_pinned = 1 THEN 0
                ELSE 1
            END
            WHERE thread_id = ?
            """,
            (thread_id,),
        )


# ARCHIVE CONVERSATION
def archive_conversation(thread_id: str):
    with get_connection() as conn:
        conn.execute(
            """
            UPDATE conversations
            SET is_archived = 1
            WHERE thread_id = ?
            """,
            (thread_id,),
        )


# RESTORE ARCHIVED CONVERSATION
def unarchive_conversation(thread_id: str):
    with get_connection() as conn:
        conn.execute(
            """
            UPDATE conversations
            SET is_archived = 0
            WHERE thread_id = ?
            """,
            (thread_id,),
        )


# DELETE CONVERSATION
def delete_conversation(thread_id: str):
    with get_connection() as conn:

        conn.execute(
            "DELETE FROM messages WHERE thread_id = ?",
            (thread_id,),
        )

        conn.execute(
            "DELETE FROM memories WHERE thread_id = ?",
            (thread_id,),
        )

        conn.execute(
            "DELETE FROM conversations WHERE thread_id = ?",
            (thread_id,),
        )


# CREATE SHARE LINK TOKEN
def create_share_token(thread_id: str):
    with get_connection() as conn:

        row = conn.execute(
            """
            SELECT thread_id
            FROM conversations
            WHERE thread_id = ?
            """,
            (thread_id,),
        ).fetchone()

        if not row:
            return None

        token = secrets.token_urlsafe(24)

        conn.execute(
            """
            UPDATE conversations
            SET share_token = ?
            WHERE thread_id = ?
            """,
            (token, thread_id),
        )

        return token


# GET SHARED CONVERSATION
def get_shared_conversation(token: str):
    with get_connection() as conn:

        conversation = conn.execute(
            """
            SELECT thread_id, title
            FROM conversations
            WHERE share_token = ?
            """,
            (token,),
        ).fetchone()

        if not conversation:
            return None

        messages = conn.execute(
            """
            SELECT role, content, created_at
            FROM messages
            WHERE thread_id = ?
            ORDER BY id
            """,
            (conversation["thread_id"],),
        ).fetchall()

        return {
            "conversation": dict(conversation),
            "messages": [dict(row) for row in messages],
        }


# REMOVE SHARE LINK
def remove_share_token(thread_id: str):
    with get_connection() as conn:
        conn.execute(
            """
            UPDATE conversations
            SET share_token = NULL
            WHERE thread_id = ?
            """,
            (thread_id,),
        )


# MEMORY FUNCTIONS
def save_memory(thread_id: str, content: str):
    with get_connection() as conn:

        conn.execute(
            """
            INSERT INTO memories
            (thread_id, content, created_at)
            VALUES (?, ?, ?)
            """,
            (
                thread_id,
                content,
                datetime.now().isoformat(),
            ),
        )


def search_memories(thread_id: str, query: str):
    with get_connection() as conn:

        rows = conn.execute(
            """
            SELECT content
            FROM memories
            WHERE thread_id = ?
            AND content LIKE ?
            ORDER BY id DESC
            LIMIT 5
            """,
            (thread_id, f"%{query}%"),
        ).fetchall()

        return [row["content"] for row in rows]
# GLOBAL USER MEMORY

def save_user_memory(content: str, user_id: str = "default_user"):
    content = content.strip()

    if not content:
        return

    with get_connection() as conn:
        conn.execute(
            """
            INSERT OR IGNORE INTO user_memories
            (user_id, content, created_at)
            VALUES (?, ?, ?)
            """,
            (
                user_id,
                content,
                datetime.now().isoformat(),
            ),
        )


def get_user_memories(user_id: str = "default_user"):
    with get_connection() as conn:

        rows = conn.execute(
            """
            SELECT content
            FROM user_memories
            WHERE user_id = ?
            ORDER BY id DESC
            LIMIT 50
            """,
            (user_id,),
        ).fetchall()

        return [row["content"] for row in rows]


def search_user_memories(
    query: str,
    user_id: str = "default_user"
):
    with get_connection() as conn:

        rows = conn.execute(
            """
            SELECT content
            FROM user_memories
            WHERE user_id = ?
            AND content LIKE ?
            ORDER BY id DESC
            LIMIT 5
            """,
            (user_id, f"%{query}%"),
        ).fetchall()

        return [row["content"] for row in rows]