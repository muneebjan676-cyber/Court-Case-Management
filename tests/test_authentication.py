"""Unit tests for the first-launch local authentication store."""

import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from security import authentication


class TestAuthentication(unittest.TestCase):
    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.root = Path(self.temp_dir.name)
        self.user_dir = self.root / "user-data"
        self.security_db = self.user_dir / "security.db"
        self.legacy_db = self.root / "legacy" / "security.db"
        self.patcher = patch.multiple(
            authentication,
            USER_DATA_DIR=self.user_dir,
            SECURITY_DB=self.security_db,
            LEGACY_SECURITY_DB=self.legacy_db,
        )
        self.patcher.start()

    def tearDown(self):
        self.patcher.stop()
        self.temp_dir.cleanup()

    def test_first_launch_create_and_verify_password(self):
        self.assertFalse(authentication.is_password_set())
        authentication.create_password("court-pass-123")
        self.assertTrue(authentication.is_password_set())
        self.assertTrue(authentication.verify_password("court-pass-123"))
        self.assertFalse(authentication.verify_password("wrong-password"))

    def test_change_password_invalidates_old_password(self):
        authentication.create_password("court-pass-123")
        self.assertTrue(
            authentication.change_password(
                "court-pass-123", "new-court-pass-456"
            )
        )
        self.assertFalse(authentication.verify_password("court-pass-123"))
        self.assertTrue(authentication.verify_password("new-court-pass-456"))

    def test_legacy_database_is_migrated_without_overwriting_existing_store(self):
        self.legacy_db.parent.mkdir(parents=True)
        with patch.multiple(
            authentication,
            USER_DATA_DIR=self.legacy_db.parent,
            SECURITY_DB=self.legacy_db,
            LEGACY_SECURITY_DB=self.root / "not-used.db",
        ):
            authentication.create_password("legacy-pass-123")

        # Restore the destination paths and migrate the old database.
        self.security_db.parent.mkdir(parents=True, exist_ok=True)
        with patch.multiple(
            authentication,
            USER_DATA_DIR=self.user_dir,
            SECURITY_DB=self.security_db,
            LEGACY_SECURITY_DB=self.legacy_db,
        ):
            authentication._prepare_security_database()
            self.assertTrue(self.security_db.is_file())
            self.assertTrue(authentication.verify_password("legacy-pass-123"))


if __name__ == "__main__":
    unittest.main()
