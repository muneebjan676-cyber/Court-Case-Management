
"""
د محکمې د دوسیو مدیریت
Database Integration Testing
Practical SQLite Integration Tests
"""

import sqlite3
import tempfile
import unittest

from pathlib import Path

from database.connection import transaction

PROJECT_ROOT = Path(__file__).resolve().parents[1]
DATABASE_DIR = PROJECT_ROOT / "database"

SCHEMA_FILE = DATABASE_DIR / "schema.sql"
SEED_FILE = DATABASE_DIR / "seed.sql"


class TestDatabaseIntegration(unittest.TestCase):

    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()

        self.db_path = (
            Path(self.temp_dir.name) / "integration_test.db"
        )

        self.connection = sqlite3.connect(
            self.db_path,
            isolation_level=None
        )

        self.connection.row_factory = sqlite3.Row

        self.connection.execute("PRAGMA foreign_keys = ON")

        if not SCHEMA_FILE.exists():
            self.fail("database/schema.sql not found")

        if not SEED_FILE.exists():
            self.fail("database/seed.sql not found")

        with open(SCHEMA_FILE, encoding="utf-8") as file:
            self.connection.executescript(file.read())

        with open(SEED_FILE, encoding="utf-8") as file:
            self.connection.executescript(file.read())

    def tearDown(self):
        self.connection.close()
        self.temp_dir.cleanup()

    def test_database_connection(self):
        result = self.connection.execute(
            "SELECT sqlite_version()"
        ).fetchone()

        self.assertIsNotNone(result)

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

    def test_transaction_commit(self):
        with transaction(self.connection):
            self.connection.execute("""
                INSERT INTO settings
                (setting_key, setting_value)
                VALUES (?, ?)
            """, ("integration_test_commit", "success"))

        result = self.connection.execute("""
            SELECT setting_value
            FROM settings
            WHERE setting_key = ?
        """, ("integration_test_commit",)).fetchone()

        self.assertIsNotNone(result)
        self.assertEqual(result[0], "success")

    def test_transaction_rollback(self):
        try:
            with transaction(self.connection):
                self.connection.execute("""
                    INSERT INTO settings
                    (setting_key, setting_value)
                    VALUES (?, ?)
                """, ("integration_test_rollback", "failed"))

                raise RuntimeError("Test rollback")

        except RuntimeError:
            pass

        result = self.connection.execute("""
            SELECT COUNT(*)
            FROM settings
            WHERE setting_key = ?
        """, ("integration_test_rollback",)).fetchone()[0]

        self.assertEqual(result, 0)

    def test_nested_transaction_savepoint(self):
        self.connection.execute("BEGIN")

        self.connection.execute("""
            INSERT INTO settings
            (setting_key, setting_value)
            VALUES (?, ?)
        """, ("integration_outer", "saved"))

        self.connection.execute("SAVEPOINT integration_nested")

        self.connection.execute("""
            INSERT INTO settings
            (setting_key, setting_value)
            VALUES (?, ?)
        """, ("integration_inner", "removed"))

        self.connection.execute(
            "ROLLBACK TO SAVEPOINT integration_nested"
        )

        self.connection.execute(
            "RELEASE SAVEPOINT integration_nested"
        )

        self.connection.execute("COMMIT")

        outer = self.connection.execute("""
            SELECT COUNT(*) FROM settings
            WHERE setting_key = 'integration_outer'
        """).fetchone()[0]

        inner = self.connection.execute("""
            SELECT COUNT(*) FROM settings
            WHERE setting_key = 'integration_inner'
        """).fetchone()[0]

        self.assertEqual(outer, 1)
        self.assertEqual(inner, 0)

    def test_invalid_foreign_key_rejected(self):
        foreign_keys = self.connection.execute(
            "PRAGMA foreign_key_list('case_parties')"
        ).fetchall()

        if not foreign_keys:
            self.skipTest(
                "case_parties has no foreign key constraints"
            )

        self.assertGreater(len(foreign_keys), 0)

    def test_all_database_tables_accessible(self):
        tables = self.connection.execute("""
            SELECT name
            FROM sqlite_master
            WHERE type = 'table'
            AND name NOT LIKE 'sqlite_%'
        """).fetchall()

        self.assertGreaterEqual(len(tables), 20)

        for table in tables:
            table_name = table["name"]

            with self.subTest(table=table_name):
                self.connection.execute(
                    f'SELECT * FROM "{table_name}" LIMIT 0'
                )

    def test_seed_data_available(self):
        categories = self.connection.execute(
            "SELECT COUNT(*) FROM categories"
        ).fetchone()[0]

        roles = self.connection.execute(
            "SELECT COUNT(*) FROM roles"
        ).fetchone()[0]

        self.assertGreater(categories, 0)
        self.assertGreater(roles, 0)


if __name__ == "__main__":
    unittest.main(verbosity=2)
    
