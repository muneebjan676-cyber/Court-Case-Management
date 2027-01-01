
"""
د محکمې د دوسیو مدیریت
Database Backup and Restore Testing
"""

import sqlite3
import tempfile
import unittest

from pathlib import Path


PROJECT_ROOT = Path(__file__).resolve().parents[1]
SCHEMA_FILE = PROJECT_ROOT / "database" / "schema.sql"
SEED_FILE = PROJECT_ROOT / "database" / "seed.sql"


class TestDatabaseBackup(unittest.TestCase):

    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.temp_path = Path(self.temp_dir.name)

        self.db_path = self.temp_path / "original.db"
        self.backup_path = self.temp_path / "backup.db"
        self.restore_path = self.temp_path / "restored.db"

        self.connection = sqlite3.connect(self.db_path)
        self.connection.execute("PRAGMA foreign_keys = ON")

        with open(SCHEMA_FILE, encoding="utf-8") as file:
            self.connection.executescript(file.read())

        with open(SEED_FILE, encoding="utf-8") as file:
            self.connection.executescript(file.read())

    def tearDown(self):
        self.connection.close()
        self.temp_dir.cleanup()

    def test_backup_file_creation(self):
        backup = sqlite3.connect(self.backup_path)

        try:
            self.connection.backup(backup)
        finally:
            backup.close()

        self.assertTrue(self.backup_path.exists())
        self.assertGreater(self.backup_path.stat().st_size, 0)

    def test_backup_contains_original_data(self):
        backup = sqlite3.connect(self.backup_path)

        try:
            self.connection.backup(backup)

            original_count = self.connection.execute(
                "SELECT COUNT(*) FROM categories"
            ).fetchone()[0]

            backup_count = backup.execute(
                "SELECT COUNT(*) FROM categories"
            ).fetchone()[0]

            self.assertEqual(original_count, backup_count)
        finally:
            backup.close()

    def test_restore_database(self):
        backup = sqlite3.connect(self.backup_path)

        try:
            self.connection.backup(backup)
        finally:
            backup.close()

        source = sqlite3.connect(self.backup_path)
        destination = sqlite3.connect(self.restore_path)

        try:
            source.backup(destination)

            result = destination.execute(
                "PRAGMA integrity_check"
            ).fetchone()[0]

            self.assertEqual(result, "ok")

            original_count = self.connection.execute(
                "SELECT COUNT(*) FROM categories"
            ).fetchone()[0]

            restored_count = destination.execute(
                "SELECT COUNT(*) FROM categories"
            ).fetchone()[0]

            self.assertEqual(original_count, restored_count)

        finally:
            source.close()
            destination.close()

    def test_backup_foreign_key_integrity(self):
        backup = sqlite3.connect(self.backup_path)

        try:
            self.connection.backup(backup)

            backup.execute("PRAGMA foreign_keys = ON")

            violations = backup.execute(
                "PRAGMA foreign_key_check"
            ).fetchall()

            self.assertEqual(violations, [])

        finally:
            backup.close()

    def test_backup_independent_from_original(self):
        backup = sqlite3.connect(self.backup_path)

        try:
            self.connection.backup(backup)
        finally:
            backup.close()

        original_count = self.connection.execute(
            "SELECT COUNT(*) FROM categories"
        ).fetchone()[0]

        restored = sqlite3.connect(self.backup_path)

        try:
            backup_count = restored.execute(
                "SELECT COUNT(*) FROM categories"
            ).fetchone()[0]

            self.assertEqual(original_count, backup_count)

        finally:
            restored.close()

    def test_backup_history_table_exists(self):
        result = self.connection.execute("""
            SELECT name
            FROM sqlite_master
            WHERE type = 'table'
            AND name = 'backup_history'
        """).fetchone()

        self.assertIsNotNone(result)

    def test_restored_database_has_required_tables(self):
        backup = sqlite3.connect(self.backup_path)

        try:
            self.connection.backup(backup)
        finally:
            backup.close()

        restored = sqlite3.connect(self.backup_path)

        try:
            tables = restored.execute("""
                SELECT name
                FROM sqlite_master
                WHERE type = 'table'
            """).fetchall()

            table_names = {row[0] for row in tables}

            self.assertIn("cases", table_names)
            self.assertIn("persons", table_names)
            self.assertIn("backup_history", table_names)

        finally:
            restored.close()


if __name__ == "__main__":
    unittest.main(verbosity=2)
    
