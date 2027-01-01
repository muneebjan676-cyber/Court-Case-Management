"""End-to-end tests for the production backup manager."""
import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from database.backup import create_backup, get_backup_history, restore_database, verify_backup
from database.connection import database_connection, transaction
from database.initialization import initialize_database


class TestBackupManager(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.root = Path(self.temp.name)
        self.db = self.root / "court.db"
        self.backup_dir = self.root / "backups"
        self.old_db_path = os.environ.get("COURT_DB_PATH")
        os.environ["COURT_DB_PATH"] = str(self.db)
        self.backup_patch = patch("database.backup.APP_BACKUP_FOLDER", self.backup_dir)
        self.backup_patch.start()
        initialize_database(self.db)

    def tearDown(self):
        self.backup_patch.stop()
        if self.old_db_path is None:
            os.environ.pop("COURT_DB_PATH", None)
        else:
            os.environ["COURT_DB_PATH"] = self.old_db_path
        self.temp.cleanup()

    def test_create_verify_history_and_restore_backup(self):
        with database_connection() as conn, transaction(conn):
            conn.execute(
                "INSERT INTO persons (full_name) VALUES (?)",
                ("د ازموینې شخص",)
            )
        result = create_backup(database_path=self.db)
        self.assertTrue(result["success"])
        self.assertTrue(result["verified"])
        self.assertTrue(verify_backup(result["backup_path"]))
        history = get_backup_history()
        self.assertTrue(any(row["backup_path"] == result["backup_path"] for row in history))

        with database_connection() as conn, transaction(conn):
            conn.execute("DELETE FROM persons WHERE full_name=?", ("د ازموینې شخص",))
        restored = restore_database(result["backup_path"], target_path=self.db)
        self.assertTrue(restored["verified"])
        with database_connection() as conn:
            count = conn.execute(
                "SELECT COUNT(*) FROM persons WHERE full_name=?",
                ("د ازموینې شخص",)
            ).fetchone()[0]
        self.assertEqual(count, 1)


if __name__ == "__main__":
    unittest.main()
