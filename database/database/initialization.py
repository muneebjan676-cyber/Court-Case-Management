
"""
د محکمې د دوسیو مدیریت
Database Initialization
د ډیټابیس جوړول او لومړني معلومات داخلول
"""

import sqlite3
from pathlib import Path

from database.connection import database_connection


DATABASE_DIR = Path(__file__).resolve().parent
SCHEMA_FILE = DATABASE_DIR / "schema.sql"
SEED_FILE = DATABASE_DIR / "seed.sql"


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


def read_sql_file(file_path: Path) -> str:
    """د SQL فایل متن لوستل."""

    if not file_path.is_file():
        raise FileNotFoundError(
            f"د SQL فایل ونه موندل شو: {file_path}"
        )

    content = file_path.read_text(encoding="utf-8")

    if not content.strip():
        raise ValueError(
            f"د SQL فایل تش دی: {file_path.name}"
        )

    return content


def create_database_schema(connection: sqlite3.Connection) -> None:
    """د ډیټابیس جدولونه جوړول."""

    schema_sql = read_sql_file(SCHEMA_FILE)

    try:
        connection.executescript(
            "BEGIN IMMEDIATE;\n"
            + schema_sql
            + "\nCOMMIT;"
        )
    except Exception:
        if connection.in_transaction:
            connection.rollback()
        raise


def insert_initial_data(connection: sqlite3.Connection) -> None:
    """لومړني معلومات ډیټابیس ته داخلول."""

    seed_sql = read_sql_file(SEED_FILE)

    try:
        connection.executescript(seed_sql)
    except Exception:
        if connection.in_transaction:
            connection.rollback()
        raise


def validate_database(connection: sqlite3.Connection) -> dict:
    """د جدولونو او لومړنیو معلوماتو ارزونه."""

    rows = connection.execute(
        """
        SELECT name
        FROM sqlite_master
        WHERE type = 'table';
        """
    ).fetchall()

    existing_tables = {row["name"] for row in rows}

    missing_tables = REQUIRED_TABLES - existing_tables

    if missing_tables:
        raise sqlite3.DatabaseError(
            "لاندې اړین جدولونه نشته: "
            + ", ".join(sorted(missing_tables))
        )

    category_count = connection.execute(
        """
        SELECT COUNT(*)
        FROM categories
        WHERE parent_id IS NULL;
        """
    ).fetchone()[0]

    month_count = connection.execute(
        "SELECT COUNT(*) FROM solar_months;"
    ).fetchone()[0]

    if category_count < 8:
        raise sqlite3.DatabaseError(
            "د دوسیو اصلي اته کټګورۍ په بشپړ ډول نه دي ثبت شوي."
        )

    if month_count != 12:
        raise sqlite3.DatabaseError(
            "د لمریز کال ۱۲ میاشتې په بشپړ ډول نه دي ثبت شوي."
        )

    foreign_key_errors = connection.execute(
        "PRAGMA foreign_key_check;"
    ).fetchall()

    if foreign_key_errors:
        raise sqlite3.DatabaseError(
            "د ډیټابیس د اړیکو (Foreign Keys) ستونزه موجوده ده."
        )

    return {
        "tables": len(existing_tables),
        "categories": category_count,
        "solar_months": month_count,
        "foreign_keys_valid": True,
    }


def initialize_database() -> dict:
    """
    ډیټابیس جوړول، لومړني معلومات داخلول
    او د جوړښت ارزونه.
    """

    with database_connection() as connection:

        create_database_schema(connection)

        insert_initial_data(connection)

        validation = validate_database(connection)

        return {
            "success": True,
            "message": "ډیټابیس په بریالیتوب جوړ او وارزول شو.",
            "details": validation,
        }


if __name__ == "__main__":

    try:
        result = initialize_database()

        print("=" * 50)
        print("د محکمې د دوسیو مدیریت")
        print("=" * 50)
        print(result["message"])
        print("د جدولونو شمېر:", result["details"]["tables"])
        print("اصلي کټګورۍ:", result["details"]["categories"])
        print("لمریزې میاشتې:", result["details"]["solar_months"])
        print("د جدولونو اړیکې: سمې دي")
        print("=" * 50)

    except Exception as error:
        print("د ډیټابیس د جوړولو پر مهال ستونزه رامنځته شوه:")
        print(error)
        raise
        
