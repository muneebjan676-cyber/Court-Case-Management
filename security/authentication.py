
"""
د محکمې د دوسیو مدیریت
Secure Authentication System
"""

import hashlib
import hmac
import secrets
import sqlite3
import os
from contextlib import closing

from pathlib import Path


PROJECT_ROOT = Path(__file__).resolve().parent.parent
USER_DATA_DIR = Path.home() / ".court_case_management"
SECURITY_DB = USER_DATA_DIR / "security.db"
LEGACY_SECURITY_DB = PROJECT_ROOT / "database" / "security.db"


def _prepare_security_database() -> None:
    """Keep authentication data outside the source repository.

    Migrate the legacy local file once, without overwriting an existing
    user-data database.
    """
    USER_DATA_DIR.mkdir(parents=True, exist_ok=True)

    # Restrict local authentication data to the current OS user on POSIX.
    if os.name != "nt":
        USER_DATA_DIR.chmod(0o700)

    if not SECURITY_DB.exists() and LEGACY_SECURITY_DB.is_file():
        import shutil
        shutil.copy2(LEGACY_SECURITY_DB, SECURITY_DB)

    if SECURITY_DB.exists() and os.name != "nt":
        SECURITY_DB.chmod(0o600)


def get_security_connection():

    _prepare_security_database()
    connection = sqlite3.connect(SECURITY_DB, timeout=30)

    if os.name != "nt":
        SECURITY_DB.chmod(0o600)

    connection.execute("""
        CREATE TABLE IF NOT EXISTS authentication (
            id INTEGER PRIMARY KEY CHECK (id = 1),
            password_hash TEXT NOT NULL,
            salt TEXT NOT NULL
        )
    """)

    connection.commit()

    return connection


def hash_password(password, salt):

    return hashlib.pbkdf2_hmac(
        "sha256",
        password.encode("utf-8"),
        bytes.fromhex(salt),
        600000
    ).hex()


def is_password_set():

    with closing(get_security_connection()) as connection:

        result = connection.execute(
            "SELECT id FROM authentication WHERE id = 1"
        ).fetchone()

        return result is not None


def create_password(password):

    if not isinstance(password, str) or len(password) < 6:
        raise ValueError(
            "رمز باید لږ تر لږه ۶ توري یا شمېرې ولري."
        )

    salt = secrets.token_bytes(32).hex()

    password_hash = hash_password(
        password,
        salt
    )

    with closing(get_security_connection()) as connection:

        connection.execute(
            """
            INSERT INTO authentication
            (id, password_hash, salt)
            VALUES (1, ?, ?)
            """,
            (password_hash, salt)
        )

        connection.commit()

    return True


def verify_password(password):

    if not is_password_set():
        return False

    with closing(get_security_connection()) as connection:

        result = connection.execute(
            """
            SELECT password_hash, salt
            FROM authentication
            WHERE id = 1
            """
        ).fetchone()

    if result is None:
        return False

    stored_hash, salt = result

    entered_hash = hash_password(
        password,
        salt
    )

    return hmac.compare_digest(
        stored_hash,
        entered_hash
    )


def change_password(old_password, new_password):

    if not verify_password(old_password):
        return False

    if not isinstance(new_password, str) or len(new_password) < 6:
        raise ValueError(
            "نوی رمز باید لږ تر لږه ۶ توري یا شمېرې ولري."
        )

    salt = secrets.token_bytes(32).hex()

    password_hash = hash_password(
        new_password,
        salt
    )

    with closing(get_security_connection()) as connection:

        connection.execute(
            """
            UPDATE authentication
            SET password_hash = ?, salt = ?
            WHERE id = 1
            """,
            (password_hash, salt)
        )

        connection.commit()

    return True
    
