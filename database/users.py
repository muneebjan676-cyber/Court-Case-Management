
"""
د محکمې د دوسیو مدیریت
User Management Database Module

Features:
- Secure password hashing using PBKDF2-SHA256
- User creation and authentication
- User listing and retrieval
- Password changing
- User information updating
- User activation and deactivation
- Role validation
- SQLite transaction support
"""

import hashlib
import hmac
import secrets

from typing import Optional

from database.connection import (
    database_connection,
    transaction
)


# ============================================================
# 1. PASSWORD CONFIGURATION
# ============================================================

HASH_ALGORITHM = "pbkdf2_sha256"
HASH_ITERATIONS = 600_000
SALT_LENGTH = 32
MIN_PASSWORD_LENGTH = 8
MAX_PASSWORD_LENGTH = 1024

# Distinguishes "not provided" from an explicit None.
_UNSET = object()


# ============================================================
# 2. PASSWORD HASHING
# ============================================================

def hash_password(password: str) -> str:
    """
    Hash a password using PBKDF2-SHA256.
    """

    if not isinstance(password, str):
        raise TypeError("Password must be a string.")

    if len(password) < MIN_PASSWORD_LENGTH:
        raise ValueError(
            f"Password must contain at least "
            f"{MIN_PASSWORD_LENGTH} characters."
        )

    if len(password) > MAX_PASSWORD_LENGTH:
        raise ValueError("Password is too long.")

    salt = secrets.token_bytes(SALT_LENGTH)

    password_hash = hashlib.pbkdf2_hmac(
        "sha256",
        password.encode("utf-8"),
        salt,
        HASH_ITERATIONS
    )

    return (
        f"{HASH_ALGORITHM}$"
        f"{HASH_ITERATIONS}$"
        f"{salt.hex()}$"
        f"{password_hash.hex()}"
    )


def verify_password(
    password: str,
    stored_hash: str
) -> bool:
    """
    Verify a password against its stored hash.
    """

    if not isinstance(password, str):
        return False

    if not isinstance(stored_hash, str):
        return False

    try:
        parts = stored_hash.split("$")

        if len(parts) != 4:
            return False

        algorithm, iterations_text, salt_hex, hash_hex = parts

        if algorithm != HASH_ALGORITHM:
            return False

        iterations = int(iterations_text)

        # Prevent malformed hashes from requesting
        # excessively expensive computations.
        if not 100_000 <= iterations <= 2_000_000:
            return False

        salt = bytes.fromhex(salt_hex)
        expected_hash = bytes.fromhex(hash_hex)

        if len(salt) != SALT_LENGTH:
            return False

        if len(expected_hash) != 32:
            return False

        actual_hash = hashlib.pbkdf2_hmac(
            "sha256",
            password.encode("utf-8"),
            salt,
            iterations
        )

        return hmac.compare_digest(
            actual_hash,
            expected_hash
        )

    except (ValueError, TypeError, OverflowError):
        return False


# ============================================================
# 3. ROLE VALIDATION
# ============================================================

def _validate_role(
    connection,
    role_id: Optional[int]
) -> None:
    """
    Check whether the requested role exists.
    """

    if role_id is None:
        return

    if isinstance(role_id, bool) or not isinstance(role_id, int):
        raise ValueError("Invalid role ID.")

    if role_id <= 0:
        raise ValueError("Invalid role ID.")

    role = connection.execute(
        """
        SELECT id
        FROM roles
        WHERE id = ?
        """,
        (role_id,)
    ).fetchone()

    if role is None:
        raise ValueError("The selected role does not exist.")


# ============================================================
# 4. CREATE USER
# ============================================================

def create_user(
    username: str,
    full_name: str,
    password: str,
    role_id: Optional[int] = None
) -> int:
    """
    Create a new user.

    Returns:
        New user ID.
    """

    if not isinstance(username, str) or not username.strip():
        raise ValueError("Username is required.")

    if not isinstance(full_name, str) or not full_name.strip():
        raise ValueError("Full name is required.")

    username = username.strip()
    full_name = full_name.strip()

    if len(username) > 100:
        raise ValueError("Username is too long.")

    if len(full_name) > 200:
        raise ValueError("Full name is too long.")

    password_hash = hash_password(password)

    with database_connection() as connection:

        with transaction(connection):

            _validate_role(connection, role_id)

            cursor = connection.execute(
                """
                INSERT INTO users (
                    username,
                    full_name,
                    password_hash,
                    role_id
                )
                VALUES (?, ?, ?, ?)
                """,
                (
                    username,
                    full_name,
                    password_hash,
                    role_id
                )
            )

            return cursor.lastrowid


# ============================================================
# 5. AUTHENTICATE USER
# ============================================================

def authenticate_user(
    username: str,
    password: str
) -> Optional[dict]:
    """
    Authenticate a user.

    Returns:
        User information if successful.
        None if authentication fails.
    """

    if not isinstance(username, str) or not isinstance(password, str):
        return None

    username = username.strip()

    if not username or not password:
        return None

    with database_connection() as connection:

        user = connection.execute(
            """
            SELECT
                u.id,
                u.username,
                u.full_name,
                u.password_hash,
                u.role_id,
                u.is_active,
                u.last_login,
                u.created_at,
                u.updated_at,
                r.role_name
            FROM users AS u
            LEFT JOIN roles AS r
                ON r.id = u.role_id
            WHERE u.username = ?
            """,
            (username,)
        ).fetchone()

        if user is None:
            return None

        if user["is_active"] != 1:
            return None

        if not verify_password(
            password,
            user["password_hash"]
        ):
            return None

        with transaction(connection):

            connection.execute(
                """
                UPDATE users
                SET
                    last_login = CURRENT_TIMESTAMP,
                    updated_at = CURRENT_TIMESTAMP
                WHERE id = ?
                """,
                (user["id"],)
            )

        result = dict(user)

        # Never return the stored password hash.
        result.pop("password_hash", None)

        return result


# ============================================================
# 6. GET USER
# ============================================================

def get_user(user_id: int) -> Optional[dict]:
    """
    Retrieve one user by ID.
    """

    if isinstance(user_id, bool) or not isinstance(user_id, int):
        return None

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
                ON r.id = u.role_id
            WHERE u.id = ?
            """,
            (user_id,)
        ).fetchone()

        return dict(user) if user else None


# ============================================================
# 7. LIST USERS
# ============================================================

def list_users(
    active_only: bool = False
) -> list:
    """
    Retrieve all users.

    Args:
        active_only:
            If True, return active users only.
    """

    with database_connection() as connection:

        query = """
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
                ON r.id = u.role_id
        """

        if active_only:
            query += " WHERE u.is_active = 1"

        query += " ORDER BY u.id DESC"

        users = connection.execute(query).fetchall()

        return [dict(user) for user in users]


# ============================================================
# 8. CHANGE PASSWORD
# ============================================================

def change_password(
    user_id: int,
    new_password: str
) -> bool:
    """
    Change a user's password.
    """

    if isinstance(user_id, bool) or not isinstance(user_id, int):
        return False

    password_hash = hash_password(new_password)

    with database_connection() as connection:

        with transaction(connection):

            cursor = connection.execute(
                """
                UPDATE users
                SET
                    password_hash = ?,
                    updated_at = CURRENT_TIMESTAMP
                WHERE id = ?
                """,
                (password_hash, user_id)
            )

            return cursor.rowcount > 0


# ============================================================
# 9. UPDATE USER
# ============================================================

def update_user(
    user_id: int,
    full_name: Optional[str] = None,
    role_id=_UNSET,
    is_active: Optional[bool] = None
) -> bool:
    """
    Update user information.

    role_id behavior:
        Not provided -> Keep existing role.
        None         -> Remove assigned role.
        Integer      -> Assign the specified role.
    """

    if isinstance(user_id, bool) or not isinstance(user_id, int):
        return False

    updates = []
    values = []

    if full_name is not None:

        if not isinstance(full_name, str) or not full_name.strip():
            raise ValueError("Full name cannot be empty.")

        full_name = full_name.strip()

        if len(full_name) > 200:
            raise ValueError("Full name is too long.")

        updates.append("full_name = ?")
        values.append(full_name)

    if role_id is not _UNSET:

        updates.append("role_id = ?")
        values.append(role_id)

    if is_active is not None:

        if not isinstance(is_active, bool):
            raise ValueError("is_active must be True or False.")

        updates.append("is_active = ?")
        values.append(1 if is_active else 0)

    if not updates:
        return False

    updates.append("updated_at = CURRENT_TIMESTAMP")

    values.append(user_id)

    sql = f"""
        UPDATE users
        SET {", ".join(updates)}
        WHERE id = ?
    """

    with database_connection() as connection:

        with transaction(connection):

            if role_id is not _UNSET:
                _validate_role(connection, role_id)

            cursor = connection.execute(sql, values)

            return cursor.rowcount > 0


# ============================================================
# 10. DEACTIVATE USER
# ============================================================

def deactivate_user(user_id: int) -> bool:
    """
    Deactivate a user without deleting their record.
    """

    return update_user(
        user_id=user_id,
        is_active=False
    )


# ============================================================
# END OF USER MANAGEMENT MODULE
# ============================================================
