"""Import and configuration checks for desktop UI modules (headless-safe)."""
import unittest

from app.case_dialog import CaseDialog
from app.category_manager import CategoryManagerDialog
from app.record_pages import CONFIG, RecordDialog, RecordPage
from app.judicial_workflows import JudicialWorkflowPage
from app.auxiliary_pages import AuxiliaryManagementPage


class TestDesktopUiModules(unittest.TestCase):
    def test_all_primary_management_pages_are_configured(self):
        self.assertEqual(
            set(CONFIG),
            {"persons", "hearings", "proceedings", "documents"}
        )

    def test_document_form_has_case_link_selector(self):
        fields = {field[0] for field in CONFIG["documents"]["fields"]}
        self.assertIn("case_id", fields)
        self.assertIn("file_path", fields)

    def test_hearing_form_requires_case_reference(self):
        fields = {field[0] for field in CONFIG["hearings"]["fields"]}
        self.assertIn("case_id", fields)
        self.assertIn("hearing_date", fields)

    def test_case_category_and_dialog_modules_import(self):
        self.assertTrue(callable(CaseDialog))
        self.assertTrue(callable(CategoryManagerDialog))
        self.assertTrue(callable(RecordPage))
        self.assertTrue(callable(RecordDialog))
        self.assertTrue(callable(JudicialWorkflowPage))
        self.assertTrue(callable(AuxiliaryManagementPage))


if __name__ == "__main__":
    unittest.main()
