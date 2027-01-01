"""Tests for user-managed case categories and subcategories."""

import os
import sqlite3
import tempfile
import unittest
from pathlib import Path

from database.categories import (
    create_category,
    list_categories,
    rename_category,
    set_category_active,
)
from database.initialization import initialize_database


class TestCategories(unittest.TestCase):
    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.db_path = Path(self.temp_dir.name) / "categories.db"
        self.previous_db_path = os.environ.get("COURT_DB_PATH")
        os.environ["COURT_DB_PATH"] = str(self.db_path)
        initialize_database(self.db_path)

    def tearDown(self):
        if self.previous_db_path is None:
            os.environ.pop("COURT_DB_PATH", None)
        else:
            os.environ["COURT_DB_PATH"] = self.previous_db_path
        self.temp_dir.cleanup()

    def test_create_and_list_custom_root_category(self):
        category = create_category("ازمایښتي کټګوري")
        self.assertEqual(category["name"], "ازمایښتي کټګوري")
        self.assertIsNone(category["parent_id"])
        listed = list_categories()
        self.assertIn(category["id"], [item["id"] for item in listed])
        self.assertEqual(
            sum(item["name"] == "ازمایښتي کټګوري" for item in listed),
            1
        )

    def test_create_subcategory_under_existing_root(self):
        root = create_category("اصلي ازموینه")
        child = create_category("فرعي ازموینه", parent_id=root["id"])
        self.assertEqual(child["parent_id"], root["id"])
        self.assertIn(child, list_categories(parent_id=root["id"]))

    def test_duplicate_sibling_names_are_rejected_case_insensitively(self):
        create_category("Unique Name")
        with self.assertRaises(ValueError):
            create_category("unique name")

    def test_rename_category(self):
        category = create_category("زوړ نوم")
        updated = rename_category(category["id"], "نوی نوم")
        self.assertEqual(updated["name"], "نوی نوم")

    def test_category_with_active_child_cannot_be_deactivated(self):
        root = create_category("مور کټګوري")
        create_category("ماشوم کټګوري", parent_id=root["id"])
        with self.assertRaises(ValueError):
            set_category_active(root["id"], False)

    def test_case_cannot_use_unrelated_subcategory(self):
        from database.cases import create_case

        root_a = create_category("اصلي الف")
        root_b = create_category("اصلي ب")
        child_b = create_category("فرعي ب", parent_id=root_b["id"])
        with self.assertRaises(ValueError):
            create_case(
                case_number="CAT-TEST-001",
                case_title="د کټګورۍ ازموینه",
                category_id=root_a["id"],
                subcategory_id=child_b["id"],
            )


if __name__ == "__main__":
    unittest.main()
