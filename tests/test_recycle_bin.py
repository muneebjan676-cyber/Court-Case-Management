"""
د محکمې د دوسیو مدیریت
Recycle Bin Database Testing
"""

import sqlite3
import tempfile
import unittest

from pathlib import Path

from database.recycle_bin import add_to_recycle_bin


PROJECT_ROOT = Path(__file__).resolve().parents[1]
SCHEMA_FILE = PROJECT_ROOT / "database" / "schema.sql"
SEED_FILE = PROJECT_ROOT / "database" / "seed.sql"


class TestRecycleBin(unittest.TestCase):

    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.db_path = Path(self.temp_dir.name) / "recycle_test.db"

        self.connection = sqlite3.connect(self.db_path)
        self.connection.execute("PRAGMA foreign_keys = ON")

        with open(SCHEMA_FILE, encoding="utf-8") as file:
            self.connection.executescript(file.read())

        with open(SEED_FILE, encoding="utf-8") as file:
            self.connection.executescript(file.read())

    def tearDown(self):
        self.connection.close()
        self.temp_dir.cleanup()

    def test_recycle_bin_table_exists(self):
        result = self.connection.execute("""
            SELECT name
            FROM sqlite_master
            WHERE type = 'table'
            AND name = 'recycle_bin'
        """).fetchone()

        self.assertIsNotNone(result)

    def test_recycle_bin_columns_exist(self):
        columns = self.connection.execute(
            "PRAGMA table_info(recycle_bin)"
        ).fetchall()

        column_names = {column[1] for column in columns}

        self.assertGreater(len(column_names), 0)

    def test_recycle_bin_accepts_record(self):
        record_id = add_to_recycle_bin(
            entity_type="case",
            entity_id=123,
            original_data={
                "case_number": "TEST-123",
                "case_title": "د حذف شوو دوسیو ازموینه",
            },
            connection=self.connection,
        )

        row = self.connection.execute(
            """
            SELECT entity_type, entity_id, original_data, is_restored
            FROM recycle_bin
            WHERE id = ?
            """,
            (record_id,),
        ).fetchone()

        self.assertIsNotNone(row)
        self.assertEqual(row[0], "case")
        self.assertEqual(row[1], 123)
        self.assertIn("TEST-123", row[2])
        self.assertEqual(row[3], 0)

    def test_recycle_bin_empty_initially(self):
        count = self.connection.execute(
            "SELECT COUNT(*) FROM recycle_bin"
        ).fetchone()[0]

        self.assertEqual(count, 0)

    def test_recycle_bin_database_integrity(self):
        result = self.connection.execute(
            "PRAGMA integrity_check"
        ).fetchone()[0]

        self.assertEqual(result, "ok")

    def test_recycle_bin_foreign_key_integrity(self):
        violations = self.connection.execute(
            "PRAGMA foreign_key_check"
        ).fetchall()

        self.assertEqual(violations, [])


if __name__ == "__main__":
    unittest.main(verbosity=2)
    
