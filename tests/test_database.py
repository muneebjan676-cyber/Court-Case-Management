
"""
د محکمې د دوسیو مدیریت
Automated Database Testing
SQLite Integration Tests
"""

import sqlite3
import unittest
import tempfile
from pathlib import Path


PROJECT_ROOT = Path(__file__).resolve().parents[1]

SCHEMA_FILE = PROJECT_ROOT / "database" / "schema.sql"
SEED_FILE = PROJECT_ROOT / "database" / "seed.sql"


class TestDatabase(unittest.TestCase):

    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()

        self.db_path = (
            Path(self.temp_dir.name) / "test_database.db"
        )

        self.connection = sqlite3.connect(self.db_path)
        self.connection.execute("PRAGMA foreign_keys = ON")

        self.assertTrue(
            SCHEMA_FILE.exists(),
            "schema.sql فایل پیدا نه شو"
        )

        self.assertTrue(
            SEED_FILE.exists(),
            "seed.sql فایل پیدا نه شو"
        )

        with open(SCHEMA_FILE, "r", encoding="utf-8") as file:
            self.connection.executescript(file.read())

        with open(SEED_FILE, "r", encoding="utf-8") as file:
            self.connection.executescript(file.read())

    def tearDown(self):
        self.connection.close()
        self.temp_dir.cleanup()

    def test_required_tables_exist(self):

        required_tables = [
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
            "backup_history"
        ]

        cursor = self.connection.execute(
            "SELECT name FROM sqlite_master WHERE type='table'"
        )

        existing_tables = {
            row[0] for row in cursor.fetchall()
        }

        for table in required_tables:
            with self.subTest(table=table):
                self.assertIn(table, existing_tables)

    def test_seed_root_categories(self):

        cursor = self.connection.execute("""
            SELECT COUNT(*)
            FROM categories
            WHERE parent_id IS NULL
        """)

        self.assertEqual(cursor.fetchone()[0], 8)

    def test_seed_subcategories(self):

        cursor = self.connection.execute("""
            SELECT COUNT(*)
            FROM categories
            WHERE parent_id IS NOT NULL
        """)

        self.assertEqual(cursor.fetchone()[0], 5)

    def test_solar_months(self):

        cursor = self.connection.execute("""
            SELECT COUNT(*) FROM solar_months
        """)

        self.assertEqual(cursor.fetchone()[0], 12)

    def test_default_roles(self):

        cursor = self.connection.execute("""
            SELECT COUNT(*) FROM roles
        """)

        self.assertEqual(cursor.fetchone()[0], 3)

    def test_proceeding_types(self):

        cursor = self.connection.execute("""
            SELECT COUNT(*) FROM proceeding_types
        """)

        self.assertEqual(cursor.fetchone()[0], 15)

    def test_application_settings(self):

        cursor = self.connection.execute("""
            SELECT COUNT(*) FROM settings
        """)

        self.assertEqual(cursor.fetchone()[0], 9)

        cursor = self.connection.execute("""
            SELECT setting_value
            FROM settings
            WHERE setting_key = 'application_font'
        """)

        self.assertEqual(
            cursor.fetchone()[0],
            "Arabic Typesetting"
        )

    def test_court_settings(self):

        cursor = self.connection.execute("""
            SELECT court_name, judicial_zone, section
            FROM court_settings
            WHERE id = 1
        """)

        result = cursor.fetchone()

        self.assertIsNotNone(result)
        self.assertEqual(
            result,
            (
                "کابل ولایت ښاري ابتدائیه محکمه",
                "پنځم زون",
                "باء جزء"
            )
        )

    def test_seed_is_idempotent(self):

        with open(SEED_FILE, "r", encoding="utf-8") as file:
            seed_sql = file.read()

        self.connection.executescript(seed_sql)

        root_count = self.connection.execute("""
            SELECT COUNT(*)
            FROM categories
            WHERE parent_id IS NULL
        """).fetchone()[0]

        sub_count = self.connection.execute("""
            SELECT COUNT(*)
            FROM categories
            WHERE parent_id IS NOT NULL
        """).fetchone()[0]

        self.assertEqual(root_count, 8)
        self.assertEqual(sub_count, 5)

        self.assertEqual(
            self.connection.execute(
                "SELECT COUNT(*) FROM roles"
            ).fetchone()[0],
            3
        )

    def test_foreign_keys_enabled(self):

        result = self.connection.execute(
            "PRAGMA foreign_keys"
        ).fetchone()[0]

        self.assertEqual(result, 1)

    def test_foreign_key_integrity(self):

        violations = self.connection.execute(
            "PRAGMA foreign_key_check"
        ).fetchall()

        self.assertEqual(violations, [])

    def test_database_integrity(self):

        result = self.connection.execute(
            "PRAGMA integrity_check"
        ).fetchone()[0]

        self.assertEqual(result, "ok")


if __name__ == "__main__":
    unittest.main(verbosity=2)
    
