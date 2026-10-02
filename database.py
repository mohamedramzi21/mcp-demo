"""SQLite persistence for the MCP demo's user directory.

This demo stores profile data only. It is not an authentication system and
must not be used to store passwords, API keys, or other credentials.
"""

from contextlib import contextmanager
import re
import sqlite3
import os
from pathlib import Path
from typing import Iterator


PROJECT_DIR = Path(__file__).resolve().parent
_EMAIL_PATTERN = re.compile(r"^[^\s@]+@[^\s@]+\.[^\s@]+$")
_DEMO_USERS = (
    ("Amara Nwosu", "amara@example.test", "admin", "Operations", 1),
    ("Malik Diallo", "malik@example.test", "user", "Engineering", 1),
    ("Nia Mensah", "nia@example.test", "user", "Support", 1),
)


def database_path() -> Path:
    """Resolve DATABASE_PATH relative to the project unless it is absolute."""
    configured_path = Path(os.getenv("DATABASE_PATH", "data/users.db"))
    return configured_path if configured_path.is_absolute() else PROJECT_DIR / configured_path


@contextmanager
def _connection() -> Iterator[sqlite3.Connection]:
    path = database_path()
    path.parent.mkdir(parents=True, exist_ok=True)
    connection = sqlite3.connect(path, timeout=10)
    connection.row_factory = sqlite3.Row
    connection.execute("PRAGMA foreign_keys = ON")
    connection.execute("PRAGMA busy_timeout = 10000")
    try:
        yield connection
        connection.commit()
    except Exception:
        connection.rollback()
        raise
    finally:
        connection.close()


def initialize_database() -> None:
    """Create the user table and seed fictional records on first run."""
    with _connection() as connection:
        connection.execute(
            """
            CREATE TABLE IF NOT EXISTS users (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                full_name TEXT NOT NULL CHECK(length(trim(full_name)) BETWEEN 1 AND 120),
                email TEXT NOT NULL UNIQUE COLLATE NOCASE,
                role TEXT NOT NULL DEFAULT 'user' CHECK(length(trim(role)) BETWEEN 1 AND 60),
                department TEXT CHECK(department IS NULL OR length(department) <= 80),
                is_active INTEGER NOT NULL DEFAULT 1 CHECK(is_active IN (0, 1)),
                is_demo INTEGER NOT NULL DEFAULT 0 CHECK(is_demo IN (0, 1)),
                created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
                updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
            )
            """
        )
        user_count = connection.execute("SELECT COUNT(*) FROM users").fetchone()[0]
        if user_count == 0:
            connection.executemany(
                """
                INSERT INTO users (full_name, email, role, department, is_demo)
                VALUES (?, ?, ?, ?, ?)
                """,
                _DEMO_USERS,
            )


def _serialize_user(row: sqlite3.Row) -> dict:
    user = dict(row)
    user["is_active"] = bool(user["is_active"])
    user["is_demo"] = bool(user["is_demo"])
    return user


def _validate_name(value: str) -> str | None:
    cleaned = value.strip()
    if not 1 <= len(cleaned) <= 120:
        return "Le nom doit contenir entre 1 et 120 caractères."
    return None


def _normalize_email(value: str) -> str:
    return value.strip().casefold()


def _validate_email(value: str) -> str | None:
    if len(value) > 254 or not _EMAIL_PATTERN.fullmatch(value):
        return "L'adresse e-mail n'est pas valide."
    return None


def list_users(include_inactive: bool = False, limit: int = 50) -> dict:
    """Return users, paged by a bounded result limit."""
    if not 1 <= limit <= 100:
        return {"error": "La limite doit être comprise entre 1 et 100."}
    sql = "SELECT * FROM users"
    if not include_inactive:
        sql += " WHERE is_active = 1"
    sql += " ORDER BY id LIMIT ?"
    with _connection() as connection:
        rows = connection.execute(sql, (limit,)).fetchall()
    users = [_serialize_user(row) for row in rows]
    return {"count": len(users), "users": users}


def search_users(query: str, include_inactive: bool = False) -> dict:
    """Search profile fields using a parameterized substring query."""
    cleaned_query = query.strip()
    if not cleaned_query:
        return {"error": "Saisis un nom, une adresse e-mail, un rôle ou un département."}
    pattern = f"%{cleaned_query}%"
    sql = """
        SELECT * FROM users
        WHERE (full_name LIKE ? OR email LIKE ? OR role LIKE ? OR department LIKE ?)
    """
    parameters: list[object] = [pattern, pattern, pattern, pattern]
    if not include_inactive:
        sql += " AND is_active = 1"
    sql += " ORDER BY id LIMIT 100"
    with _connection() as connection:
        rows = connection.execute(sql, parameters).fetchall()
    users = [_serialize_user(row) for row in rows]
    return {"count": len(users), "users": users}


def get_user(user_id: int) -> dict:
    """Fetch one user by its integer ID."""
    with _connection() as connection:
        row = connection.execute("SELECT * FROM users WHERE id = ?", (user_id,)).fetchone()
    if row is None:
        return {"error": f"Aucun utilisateur ne porte l'identifiant {user_id}."}
    return {"user": _serialize_user(row)}


def create_user(
    full_name: str,
    email: str,
    role: str = "user",
    department: str | None = None,
) -> dict:
    """Create a profile; credentials are deliberately not accepted or stored."""
    cleaned_name = full_name.strip()
    cleaned_email = _normalize_email(email)
    cleaned_role = role.strip()
    cleaned_department = department.strip() if department else None
    name_error = _validate_name(cleaned_name)
    if name_error:
        return {"error": name_error}
    email_error = _validate_email(cleaned_email)
    if email_error:
        return {"error": email_error}
    if not 1 <= len(cleaned_role) <= 60:
        return {"error": "Le rôle doit contenir entre 1 et 60 caractères."}
    if cleaned_department is not None and len(cleaned_department) > 80:
        return {"error": "Le département ne peut pas dépasser 80 caractères."}

    try:
        with _connection() as connection:
            cursor = connection.execute(
                """
                INSERT INTO users (full_name, email, role, department)
                VALUES (?, ?, ?, ?)
                """,
                (cleaned_name, cleaned_email, cleaned_role, cleaned_department),
            )
            user_id = cursor.lastrowid
    except sqlite3.IntegrityError:
        return {"error": "Un utilisateur avec cette adresse e-mail existe déjà."}
    return {"user": get_user(user_id)["user"]}


def update_user(
    user_id: int,
    full_name: str | None = None,
    email: str | None = None,
    role: str | None = None,
    department: str | None = None,
) -> dict:
    """Update supplied profile fields; unspecified fields are left unchanged."""
    updates: dict[str, str] = {}
    if full_name is not None:
        cleaned = full_name.strip()
        error = _validate_name(cleaned)
        if error:
            return {"error": error}
        updates["full_name"] = cleaned
    if email is not None:
        cleaned = _normalize_email(email)
        error = _validate_email(cleaned)
        if error:
            return {"error": error}
        updates["email"] = cleaned
    if role is not None:
        cleaned = role.strip()
        if not 1 <= len(cleaned) <= 60:
            return {"error": "Le rôle doit contenir entre 1 et 60 caractères."}
        updates["role"] = cleaned
    if department is not None:
        cleaned = department.strip()
        if len(cleaned) > 80:
            return {"error": "Le département ne peut pas dépasser 80 caractères."}
        updates["department"] = cleaned
    if not updates:
        return {"error": "Fournis au moins un champ à modifier."}

    assignments = ", ".join(f"{column} = ?" for column in updates)
    values = [*updates.values(), user_id]
    try:
        with _connection() as connection:
            cursor = connection.execute(
                f"UPDATE users SET {assignments}, updated_at = CURRENT_TIMESTAMP WHERE id = ?",
                values,
            )
            if cursor.rowcount == 0:
                return {"error": f"Aucun utilisateur ne porte l'identifiant {user_id}."}
    except sqlite3.IntegrityError:
        return {"error": "Un utilisateur avec cette adresse e-mail existe déjà."}
    return {"user": get_user(user_id)["user"]}


def set_user_active(user_id: int, is_active: bool) -> dict:
    """Activate or deactivate a user without deleting their record."""
    with _connection() as connection:
        cursor = connection.execute(
            """
            UPDATE users
            SET is_active = ?, updated_at = CURRENT_TIMESTAMP
            WHERE id = ?
            """,
            (int(is_active), user_id),
        )
        if cursor.rowcount == 0:
            return {"error": f"Aucun utilisateur ne porte l'identifiant {user_id}."}
    return {"user": get_user(user_id)["user"]}
