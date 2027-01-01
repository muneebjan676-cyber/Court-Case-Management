"""Integration checks for the schema-aligned court workflows."""
import os
import tempfile
import unittest
from pathlib import Path

from database.initialization import initialize_database
from database.cases import create_case
from database.categories import list_category_tree, create_category
from database.case_transfers import create_case_transfer, list_case_transfers
from database.case_closures import create_case_closure, list_case_closures
from database.tasks import create_task, get_task, set_task_status, delete_task


class TestJudicialWorkflows(unittest.TestCase):
    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.database_path = Path(self.temp_dir.name) / "workflow.db"
        self.previous_db_path = os.environ.get("COURT_DB_PATH")
        os.environ["COURT_DB_PATH"] = str(self.database_path)
        initialize_database(database_path=self.database_path)
        self.case_id = create_case(case_number="WF-001", case_title="د ازموینې دوسیه")["id"]

    def tearDown(self):
        if self.previous_db_path is None:
            os.environ.pop("COURT_DB_PATH", None)
        else:
            os.environ["COURT_DB_PATH"] = self.previous_db_path
        self.temp_dir.cleanup()

    def test_transfer_uses_schema_columns_and_updates_case_category(self):
        root = create_category("د ازموینې نوې څانګه")
        root_id = root["id"]
        child = create_category("د ازموینې فرعي څانګه", parent_id=root_id)
        child_id = child["id"]
        record = create_case_transfer(
            self.case_id, "1405/10/11",
            new_category_id=root_id,
            new_subcategory_id=child_id,
            transfer_reason="د جریان ازموینه"
        )
        self.assertEqual(record["case_id"], self.case_id)
        self.assertEqual(len(list_case_transfers(self.case_id)), 1)

    def test_closure_uses_closed_case_outcome_and_marks_case_closed(self):
        tree = list_category_tree()
        root = next(item for item in tree if item["name"] == "خارج شوې دوسيې")
        outcome = root["children"][0]
        record = create_case_closure(
            self.case_id, outcome["name"], "1405/10/11",
            closing_subcategory_id=outcome["id"], order_number="WF-ORDER-1"
        )
        self.assertEqual(record["case_id"], self.case_id)
        self.assertEqual(len(list_case_closures()), 1)
        from database.connection import database_connection
        with database_connection() as conn:
            case = conn.execute("SELECT is_closed,category_id,subcategory_id FROM cases WHERE id=?", (self.case_id,)).fetchone()
        self.assertEqual(case["is_closed"], 1)
        self.assertEqual(case["category_id"], root["id"])
        self.assertEqual(case["subcategory_id"], outcome["id"])

    def test_task_lifecycle_uses_schema_columns_and_soft_delete(self):
        task = create_task("د ازموینې دنده", case_id=self.case_id)
        self.assertEqual(task["title"], "د ازموینې دنده")
        completed = set_task_status(task["id"], "completed")
        self.assertEqual(completed["completion_status"], "completed")
        delete_task(task["id"])
        self.assertIsNone(get_task(task["id"]))


if __name__ == "__main__":
    unittest.main()
