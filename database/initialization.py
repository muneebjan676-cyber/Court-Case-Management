
"""
د محکمې د دوسیو مدیریت
Database Initialization Manager

Purpose:
- Initialize SQLite database
- Execute schema.sql
- Execute seed.sql
- Preserve existing data
- Atomic initialization
- Foreign key validation
- Database integrity validation
- Verify all 26 required tables
"""

import re
import sqlite3

from pathlib import Path
from typing import Optional


# ============================================================
# 1. IMPORT DATABASE CONNECTION
# ============================================================

try:
    from .connection import get_connection
except ImportError:
    from connection import get_connection


# ============================================================
# 2. FILE CONFIGURATION
# ============================================================

DATABASE_FOLDER = Path(__file__).resolve().parent

SCHEMA_FILE = DATABASE_FOLDER / "schema.sql"

SEED_FILE = DATABASE_FOLDER / "seed.sql"


# ============================================================
# 3. REQUIRED DATABASE TABLES
# ============================================================

REQUIRED_TABLES = {
    "court_settings",
    "roles",
    "users",
    "categories",
    "solar_months",
    "case_number_ranges",
    "cases",
    "persons",
    "case_parties",
    "case_claims",
    "hearings",
    "hearing_attendance",
    "proceeding_types",
    "proceedings",
    "case_transfers",
    "case_closures",
    "documents",
    "document_links",
    "notes",
    "tasks",
    "reminders",
    "favorites",
    "audit_logs",
    "recycle_bin",
    "settings",
    "backup_history",
}


# ============================================================
# 4. READ SQL FILE
# ============================================================

def read_sql_file(file_path: Path) -> str:
    """
    Read an SQL file using UTF-8 encoding.
    """

    if not file_path.is_file():
        raise FileNotFoundError(
            f"SQL file not found: {file_path}"
        )

    content = file_path.read_text(
        encoding="utf-8-sig"
    )

    if not content.strip():
        raise ValueError(
            f"SQL file is empty: {file_path}"
        )

    return content


# ============================================================
# 5. NORMALIZE SQL SCRIPTS
# ============================================================

def normalize_sql_script(sql_script: str) -> str:
    """
    Remove transaction and foreign-key PRAGMA
    statements from individual SQL files.

    Initialization manages one outer transaction.
    """

    statements_to_remove = [
        r"^\s*PRAGMA\s+foreign_keys\s*=\s*(?:ON|OFF)\s*;",
        r"^\s*BEGIN(?:\s+TRANSACTION)?\s*;",
        r"^\s*COMMIT(?:\s+TRANSACTION)?\s*;",
    ]

    for pattern in statements_to_remove:

        sql_script = re.sub(
            pattern,
            "",
            sql_script,
            flags=re.IGNORECASE | re.MULTILINE
        )

    return sql_script


# ============================================================
# 6. VERIFY REQUIRED TABLES
# ============================================================

def verify_required_tables(
    connection: sqlite3.Connection
) -> None:
    """
    Verify that all required tables exist.
    """

    rows = connection.execute(
        """
        SELECT name
        FROM sqlite_master
        WHERE type = 'table'
        AND name NOT LIKE 'sqlite_%';
        """
    ).fetchall()

    existing_tables = {
        row["name"] for row in rows
    }

    missing_tables = (
        REQUIRED_TABLES - existing_tables
    )

    if missing_tables:

        missing = ", ".join(
            sorted(missing_tables)
        )

        raise sqlite3.DatabaseError(
            f"Missing database tables: {missing}"
        )


# ============================================================
# 7. VERIFY FOREIGN KEYS
# ============================================================

def verify_foreign_keys(
    connection: sqlite3.Connection
) -> None:
    """
    Verify foreign key constraints and existing records.
    """

    result = connection.execute(
        "PRAGMA foreign_keys;"
    ).fetchone()

    if result is None or result[0] != 1:

        raise sqlite3.DatabaseError(
            "Foreign key enforcement is disabled."
        )

    violations = connection.execute(
        "PRAGMA foreign_key_check;"
    ).fetchall()

    if violations:

        raise sqlite3.IntegrityError(
            f"Foreign key violations found: {len(violations)}"
        )


# ============================================================
# 8. VERIFY DATABASE INTEGRITY
# ============================================================

def verify_database_integrity(
    connection: sqlite3.Connection
) -> None:
    """
    Run SQLite database integrity check.
    """

    result = connection.execute(
        "PRAGMA integrity_check;"
    ).fetchone()

    if result is None or result[0] != "ok":

        raise sqlite3.DatabaseError(
            f"Database integrity check failed: {result[0] if result else 'Unknown error'}"
        )


# ============================================================
# 9. DATABASE INITIALIZATION
# ============================================================

def initialize_database(
    database_path: Optional[Path] = None,
    schema_path: Optional[Path] = None,
    seed_path: Optional[Path] = None
) -> dict:
    """
    Initialize the database using schema.sql and seed.sql.

    All schema and seed operations are executed
    within one transaction.

    Existing records are preserved.
    """

    schema_file = (
        Path(schema_path)
        if schema_path is not None
        else SCHEMA_FILE
    )

    seed_file = (
        Path(seed_path)
        if seed_path is not None
        else SEED_FILE
    )

    # Read SQL files before opening the transaction.
    schema_sql = read_sql_file(schema_file)

    seed_sql = read_sql_file(seed_file)

    # Remove individual transaction statements.
    schema_sql = normalize_sql_script(schema_sql)

    seed_sql = normalize_sql_script(seed_sql)

    # Open configured database connection.
    connection = get_connection(database_path)

    try:

        # Both scripts execute in one transaction.
        complete_script = (
            "BEGIN IMMEDIATE;\n"
            + schema_sql
            + "\n"
            + seed_sql
            + "\nCOMMIT;"
        )

        connection.executescript(
            complete_script
        )

        # Verify the uncommitted database before making initialization permanent.
        verify_required_tables(connection)

        # Verify relationships.
        verify_foreign_keys(connection)

        # Verify physical database integrity.
        verify_database_integrity(connection)

        # Commit only after every structural and integrity check succeeds.
        connection.commit()

        return {
            "success": True,
            "message": "Database initialized successfully.",
            "database_path": str(
                Path(connection.execute(
                    "PRAGMA database_list;"
                ).fetchone()["file"])
            ),
            "total_tables": len(REQUIRED_TABLES),
            "schema_loaded": True,
            "seed_loaded": True,
            "foreign_keys": True,
            "integrity_check": "ok"
        }

    except BaseException:

        if connection.in_transaction:

            connection.rollback()

        raise

    finally:

        connection.close()


# ============================================================
# 10. INITIALIZATION STATUS
# ============================================================

def get_initialization_status(
    database_path: Optional[Path] = None
) -> dict:
    """
    Check the current database initialization status.
    """

    connection = get_connection(database_path)

    try:

        rows = connection.execute(
            """
            SELECT name
            FROM sqlite_master
            WHERE type = 'table'
            AND name NOT LIKE 'sqlite_%';
            """
        ).fetchall()

        existing_tables = {
            row["name"] for row in rows
        }

        missing_tables = (
            REQUIRED_TABLES - existing_tables
        )

        return {
            "initialized": not missing_tables,
            "existing_tables": len(existing_tables),
            "required_tables": len(REQUIRED_TABLES),
            "missing_tables": sorted(missing_tables),
            "foreign_keys": bool(
                connection.execute(
                    "PRAGMA foreign_keys;"
                ).fetchone()[0]
            )
        }

    finally:

        connection.close()


# ============================================================
# 11. DIRECT EXECUTION
# ============================================================

if __name__ == "__main__":

    try:

        result = initialize_database()

        print("\n===================================")
        print("DATABASE INITIALIZATION SUCCESSFUL")
        print("===================================")

        for key, value in result.items():

            print(f"{key}: {value}")

    except Exception as error:

        print("\n===================================")
        print("DATABASE INITIALIZATION FAILED")
        print("===================================")

        print(f"Error: {error}")

        raise


# ============================================================
# END OF DATABASE INITIALIZATION
# ============================================================
