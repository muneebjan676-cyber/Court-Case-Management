"""Integration checks for claims, reminders and audit history."""
import os
import tempfile
import unittest
from pathlib import Path

from database.initialization import initialize_database
from database.cases import create_case
from database.claims import create_claim,get_claims_by_case,delete_claim
from database.reminders import create_reminder,get_reminder,complete_reminder,reopen_reminder
from database.audit_logs import log_action,get_recent_activities


class TestAuxiliaryWorkflows(unittest.TestCase):
    def setUp(self):
        self.temp_dir=tempfile.TemporaryDirectory()
        self.db=Path(self.temp_dir.name)/"aux.db"
        self.previous=os.environ.get("COURT_DB_PATH")
        os.environ["COURT_DB_PATH"]=str(self.db)
        initialize_database(database_path=self.db)
        self.case_id=create_case(case_number="AUX-001",case_title="د مرستندویه برخې ازموینه")["id"]

    def tearDown(self):
        if self.previous is None:os.environ.pop("COURT_DB_PATH",None)
        else:os.environ["COURT_DB_PATH"]=self.previous
        self.temp_dir.cleanup()

    def test_claim_crud_and_recycle_bin_delete(self):
        claim_id=create_claim(self.case_id,claim_amount=1500,currency="AFN",claim_subject="د ازموینې دعوه")
        claims=get_claims_by_case(self.case_id)
        self.assertEqual(claims[0]["id"],claim_id)
        self.assertEqual(claims[0]["claim_amount"],1500)
        self.assertTrue(delete_claim(claim_id))

    def test_reminder_completion_and_reopen(self):
        reminder_id=create_reminder("د جلسې یادونه","1405/10/15",case_id=self.case_id)
        self.assertEqual(get_reminder(reminder_id)["is_completed"],0)
        complete_reminder(reminder_id)
        self.assertEqual(get_reminder(reminder_id)["is_completed"],1)
        reopen_reminder(reminder_id)
        self.assertEqual(get_reminder(reminder_id)["is_completed"],0)

    def test_audit_activity_is_recorded(self):
        log_action(None,"case",self.case_id,"create",description="د ازموینې فعالیت")
        rows=get_recent_activities(10)
        self.assertTrue(any(row["entity_id"]==self.case_id and row["description"]=="د ازموینې فعالیت" for row in rows))


if __name__=="__main__":
    unittest.main()
