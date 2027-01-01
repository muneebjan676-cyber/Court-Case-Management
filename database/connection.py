
"""
د محکمې د دوسیو مدیریت
SQLite Database Connection Manager

Purpose:
- Local offline database connection
- Foreign key enforcement
- WAL journal mode
- Safe transaction handling
- Nested transaction support using SAVEPOINT
- Automatic database directory creation
- Actual database status information
"""

import os
import sqlite3
import itertools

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

SAVEPOINT_COUNTER = itertools.count(1)


def _resolve_database_path(
    database_path: Optional[Path] = None
) -> Path:
    """
    Resolve the database path without creating directories.
    """

    if database_path is not None:
        return Path(database_path).expanduser()

    custom_path = os.environ.get("COURT_DB_PATH")

    if custom_path:
        return Path(custom_path).expanduser()

    return DEFAULT_DATABASE_PATH


def get_database_path() -> Path:
    """
    Return the database path and create its parent directory.
    """

    database_path = _resolve_database_path()

    database_path.parent.mkdir(
        parents=True,
        exist_ok=True,
        mode=0o700
    )

    if os.name != "nt":
        database_path.parent.chmod(0o700)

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
    else:
        database_path = Path(database_path).expanduser()

        database_path.parent.mkdir(
            parents=True,
            exist_ok=True
        )

    connection = sqlite3.connect(
        str(database_path),
        timeout=30,
        isolation_level=None
    )

    if os.name != "nt":
        Path(database_path).chmod(0o600)

    connection.row_factory = sqlite3.Row

    try:

        # Enable foreign key constraints.
        connection.execute(
            "PRAGMA foreign_keys = ON;"
        )

        # Configure busy timeout.
        connection.execute(
            "PRAGMA busy_timeout = 5000;"
        )

        # Enable WAL journal mode.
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

        # Verify foreign keys.
        foreign_keys = connection.execute(
            "PRAGMA foreign_keys;"
        ).fetchone()

        if foreign_keys is None or foreign_keys[0] != 1:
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
    Execute database operations safely.

    Outer transaction:
        BEGIN IMMEDIATE / COMMIT / ROLLBACK

    Nested transaction:
        SAVEPOINT / RELEASE / ROLLBACK TO SAVEPOINT
    """

    if connection.in_transaction:

        # Create a unique savepoint for nested transactions.
        savepoint_name = (
            f"court_savepoint_{next(SAVEPOINT_COUNTER)}"
        )

        connection.execute(
            f"SAVEPOINT {savepoint_name};"
        )

        try:

            yield connection

            connection.execute(
                f"RELEASE SAVEPOINT {savepoint_name};"
            )

        except BaseException:

            try:
                connection.execute(
                    f"ROLLBACK TO SAVEPOINT {savepoint_name};"
                )

                connection.execute(
                    f"RELEASE SAVEPOINT {savepoint_name};"
                )

            except sqlite3.Error:
                pass

            raise

    else:

        connection.execute(
            "BEGIN IMMEDIATE;"
        )

        try:

            yield connection

            connection.execute(
                "COMMIT;"
            )

        except BaseException:

            if connection.in_transaction:
                connection.execute(
                    "ROLLBACK;"
                )

            raise


# ============================================================
# 5. DATABASE STATUS
# ============================================================

def database_exists(
    database_path: Optional[Path] = None
) -> bool:
    """
    Check whether the database file exists.
    """

    path = _resolve_database_path(database_path)

    return path.is_file()


def get_database_info(
    database_path: Optional[Path] = None
) -> dict:
    """
    Return actual database information.
    """

    path = _resolve_database_path(database_path)

    exists = path.is_file()

    info = {
        "database_path": str(path),
        "exists": exists,
        "size_bytes": (
            path.stat().st_size if exists else 0
        ),
        "journal_mode": None,
        "foreign_keys": None,
        "sqlite_version": sqlite3.sqlite_version,
        "offline": True
    }

    if not exists:
        return info

    with database_connection(path) as connection:

        journal = connection.execute(
            "PRAGMA journal_mode;"
        ).fetchone()

        foreign_keys = connection.execute(
            "PRAGMA foreign_keys;"
        ).fetchone()

        info["journal_mode"] = (
            journal[0] if journal else None
        )

        info["foreign_keys"] = (
            bool(foreign_keys[0])
            if foreign_keys else False
        )

    return info


# ============================================================
# 6. CONNECTION TEST
# ============================================================

def test_connection(
    database_path: Optional[Path] = None
) -> bool:
    """
    Test whether the SQLite database can be opened.
    """

    try:

        with database_connection(database_path) as connection:

            result = connection.execute(
                "SELECT sqlite_version();"
            ).fetchone()

            if result is None:
                return False

            foreign_keys = connection.execute(
                "PRAGMA foreign_keys;"
            ).fetchone()

            if foreign_keys is None or foreign_keys[0] != 1:
                return False

            return True

    except sqlite3.Error:
        return False


# ============================================================
# END OF DATABASE CONNECTION MANAGER
# ============================================================
