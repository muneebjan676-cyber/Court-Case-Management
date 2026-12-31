
"""
د محکمې د دوسیو مدیریت
User Accounts and Authentication
"""

import hashlib
import hmac
import secrets
import sqlite3
from typing import Optional

from database.connection import database_connection, transaction


HASH_NAME = "sha256"
ITERATIONS = 600_000
SALT_LENGTH = 32
MIN_PASSWORD_LENGTH = 8


def hash_password(password: str) -> str:
    """پټنوم په خوندي ډول Hash کول."""

    if not isinstance(password, str):
        raise ValueError("پټنوم باید متن وي.")

    if len(password) < MIN_PASSWORD_LENGTH:
        raise ValueError("پټنوم باید لږ تر لږه ۸ توري ولري.")

    salt = secrets.token_bytes(SALT_LENGTH)

    password_hash = hashlib.pbkdf2_hmac(
        HASH_NAME,
        password.encode("utf-8"),
        salt,
        ITERATIONS,
    )

    return (
        f"pbkdf2_{HASH_NAME}$"
        f"{ITERATIONS}$"
        f"{salt.hex()}$"
        f"{password_hash.hex()}"
    )


def verify_password(password: str, stored_hash: str) -> bool:
    """د ورکړل شوي پټنوم تصدیق."""

    try:
        algorithm, iterations, salt_hex, hash_hex = (
            stored_hash.split("$")
        )

        if algorithm != f"pbkdf2_{HASH_NAME}":
            return False

        iterations = int(iterations)

        if not 100_000 <= iterations <= 2_000_000:
            return False

        salt = bytes.fromhex(salt_hex)
        expected_hash = bytes.fromhex(hash_hex)

        actual_hash = hashlib.pbkdf2_hmac(
            HASH_NAME,
            password.encode("utf-8"),
            salt,
            iterations,
        )

        return hmac.compare_digest(
            actual_hash,
            expected_hash,
        )

    except (ValueError, TypeError, AttributeError):
        return False


def create_user(
    username: str,
    full_name: str,
    password: str,
    role_id: Optional[int] = None,
) -> int:
    """نوی کاروونکی ثبتول."""

    username = username.strip()
    full_name = full_name.strip()

    if not username:
        raise ValueError("د کاروونکي نوم اړین دی.")

    if not full_name:
        raise ValueError("بشپړ نوم اړین دی.")

    password_hash = hash_password(password)

    with database_connection() as connection:
        with transaction(connection):

            if role_id is not None:
                role = connection.execute(
                    "SELECT id FROM roles WHERE id = ?;",
                    (role_id,),
                ).fetchone()

                if role is None:
                    raise ValueError("ټاکل شوی رول موجود نه دی.")

            cursor = connection.execute(
                """
                INSERT INTO users (
                    username,
                    full_name,
                    password_hash,
                    role_id
                )
                VALUES (?, ?, ?, ?);
                """,
                (
                    username,
                    full_name,
                    password_hash,
                    role_id,
                ),
            )

            return cursor.lastrowid


def authenticate_user(
    username: str,
    password: str,
) -> Optional[dict]:
    """د کاروونکي د ننوتلو تصدیق."""

    if not username or not password:
        return None

    with database_connection() as connection:

        user = connection.execute(
            """
            SELECT
                id,
                username,
                full_name,
                password_hash,
                role_id,
                is_active
            FROM users
            WHERE username = ?;
            """,
            (username.strip(),),
        ).fetchone()

        if user is None:
            return None

        if user["is_active"] != 1:
            return None

        if not verify_password(
            password,
            user["password_hash"],
        ):
            return None

        with transaction(connection):
            connection.execute(
                """
                UPDATE users
                SET last_login = CURRENT_TIMESTAMP,
                    updated_at = CURRENT_TIMESTAMP
                WHERE id = ?;
                """,
                (user["id"],),
            )

        return {
            "id": user["id"],
            "username": user["username"],
            "full_name": user["full_name"],
            "role_id": user["role_id"],
        }


def get_user(user_id: int) -> Optional[dict]:
    """د یوه کاروونکي معلومات ترلاسه کول."""

    with database_connection() as connection:

        user = connection.execute(
            """
            SELECT
                u.id,
                u.username,
                u.full_name,
                u.role_id,
                u.is_active,
                u.last_login,
                u.created_at,
                u.updated_at,
                r.role_name
            FROM users AS u
            LEFT JOIN roles AS r
                ON u.role_id = r.id
            WHERE u.id = ?;
            """,
            (user_id,),
        ).fetchone()

        return dict(user) if user else None


def list_users() -> list[dict]:
    """د ټولو کاروونکو لېست."""

    with database_connection() as connection:

        users = connection.execute(
            """
            SELECT
                u.id,
                u.username,
                u.full_name,
                u.role_id,
                u.is_active,
                u.last_login,
                u.created_at,
                r.role_name
            FROM users AS u
            LEFT JOIN roles AS r
                ON u.role_id = r.id
            ORDER BY u.id DESC;
            """
        ).fetchall()

        return [dict(user) for user in users]


def change_password(
    user_id: int,
    new_password: str,
) -> bool:
    """د کاروونکي پټنوم بدلول."""

    new_hash = hash_password(new_password)

    with database_connection() as connection:
        with transaction(connection):

            cursor = connection.execute(
                """
                UPDATE users
                SET password_hash = ?,
                    updated_at = CURRENT_TIMESTAMP
                WHERE id = ?;
                """,
                (new_hash, user_id),
            )

            return cursor.rowcount > 0


def update_user(
    user_id: int,
    full_name: Optional[str] = None,
    role_id: Optional[int] = None,
    is_active: Optional[bool] = None,
) -> bool:
    """د کاروونکي نوم، رول او فعال حالت بدلول."""

    updates = []
    values = []

    if full_name is not None:
        full_name = full_name.strip()

        if not full_name:
            raise ValueError("بشپړ نوم تش نه شي پاتې کېدای.")

        updates.append("full_name = ?")
        values.append(full_name)

    if role_id is not None:
        updates.append("role_id = ?")
        values.append(role_id)

    if is_active is not None:
        updates.append("is_active = ?")
        values.append(1 if is_active else 0)

    if not updates:
        return False

    updates.append("updated_at = CURRENT_TIMESTAMP")
    values.append(user_id)

    with database_connection() as connection:
        with transaction(connection):

            cursor = connection.execute(
                f"""
                UPDATE users
                SET {", ".join(updates)}
                WHERE id = ?;
                """,
                values,
            )

            return cursor.rowcount > 0


def deactivate_user(user_id: int) -> bool:
    """د کاروونکي حساب غیرفعالول."""

    return update_user(
        user_id=user_id,
        is_active=False,
    )
    
