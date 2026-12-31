
"""
د محکمې د دوسیو مدیریت
SQLite Database Connection Manager

Purpose:
- Local offline database connection
- Foreign key enforcement
- WAL journal mode
- Safe transaction handling
- Automatic database directory creation
"""

import os
import sqlite3

from pathlib import Path
from contextlib import contextmanager
from typing import Iterator, Optional


# ============================================================
# 1. DATABASE CONFIGURATION
# ============================================================

APP_FOLDER = ".court_case_management"

DEFAULT_DATABASE_DIR = Path.home() / APP_FOLDER

DEFAULT_DATABASE_PATH = (
    DEFAULT_DATABASE_DIR / "court_cases.db"
)


def get_database_path() -> Path:
    """
    Return the local database path.

    An optional COURT_DB_PATH environment variable
    can override the default location.
    """

    custom_path = os.environ.get("COURT_DB_PATH")

    if custom_path:
        database_path = Path(custom_path).expanduser()
    else:
        database_path = DEFAULT_DATABASE_PATH

    database_path.parent.mkdir(
        parents=True,
        exist_ok=True
    )

    return database_path


# ============================================================
# 2. CONNECTION CREATION
# ============================================================

def get_connection(
    database_path: Optional[Path] = None
) -> sqlite3.Connection:
    """
    Create and return a configured SQLite connection.
    """

    if database_path is None:
        database_path = get_database_path()

    database_path = Path(database_path)

    database_path.parent.mkdir(
        parents=True,
        exist_ok=True
    )

    connection = sqlite3.connect(
        str(database_path),
        timeout=30,
        isolation_level=None
    )

    connection.row_factory = sqlite3.Row

    try:
        # Enable foreign key constraints.
        connection.execute(
            "PRAGMA foreign_keys = ON;"
        )

        # Wait when another process is writing.
        connection.execute(
            "PRAGMA busy_timeout = 5000;"
        )

        # Enable WAL mode for reliable local operation.
        connection.execute(
            "PRAGMA journal_mode = WAL;"
        )

        # Prioritize database write safety.
        connection.execute(
            "PRAGMA synchronous = FULL;"
        )

        # Improve temporary operation performance.
        connection.execute(
            "PRAGMA temp_store = MEMORY;"
        )

        # Verify foreign keys are enabled.
        result = connection.execute(
            "PRAGMA foreign_keys;"
        ).fetchone()

        if result is None or result[0] != 1:
            raise sqlite3.DatabaseError(
                "SQLite foreign keys could not be enabled."
            )

        return connection

    except Exception:
        connection.close()
        raise


# ============================================================
# 3. SAFE CONNECTION CONTEXT
# ============================================================

@contextmanager
def database_connection(
    database_path: Optional[Path] = None
) -> Iterator[sqlite3.Connection]:
    """
    Open a database connection and close it automatically.
    """

    connection = get_connection(database_path)

    try:
        yield connection

    finally:
        connection.close()


# ============================================================
# 4. TRANSACTION MANAGEMENT
# ============================================================

@contextmanager
def transaction(
    connection: sqlite3.Connection
) -> Iterator[sqlite3.Connection]:
    """
    Execute multiple database operations safely.

    Commit all operations on success.
    Roll back all operations on failure.
    """

    if connection.in_transaction:
        raise sqlite3.ProgrammingError(
            "Nested transactions are not supported."
        )

    connection.execute("BEGIN IMMEDIATE;")

    try:
        yield connection
        connection.execute("COMMIT;")

    except Exception:
        if connection.in_transaction:
            connection.execute("ROLLBACK;")
        raise


# ============================================================
# 5. DATABASE STATUS
# ============================================================

def database_exists() -> bool:
    """
    Check whether the database file exists.
    """

    return get_database_path().is_file()


def get_database_info() -> dict:
    """
    Return basic database information.
    """

    database_path = get_database_path()

    return {
        "database_path": str(database_path),
        "exists": database_path.is_file(),
        "size_bytes": (
            database_path.stat().st_size
            if database_path.is_file()
            else 0
        ),
        "journal_mode": "WAL",
        "foreign_keys": True,
        "offline": True
    }


# ============================================================
# 6. CONNECTION TEST
# ============================================================

def test_connection() -> bool:
    """
    Test whether the SQLite database can be opened.
    """

    try:
        with database_connection() as connection:

            result = connection.execute(
                "SELECT sqlite_version();"
            ).fetchone()

            if result is None:
                return False

            return True

    except sqlite3.Error:
        return False


# ============================================================
# END OF DATABASE CONNECTION MANAGER
# ============================================================
