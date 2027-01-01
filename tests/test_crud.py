
"""
د محکمې د دوسیو مدیریت
Users, Persons and Cases CRUD Tests
"""

import sqlite3
import tempfile
import unittest
from pathlib import Path


PROJECT_ROOT = Path(__file__).resolve().parents[1]
SCHEMA_FILE = PROJECT_ROOT / "database" / "schema.sql"
SEED_FILE = PROJECT_ROOT / "database" / "seed.sql"


class TestCRUD(unittest.TestCase):

    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.db_path = Path(self.temp_dir.name) / "test_crud.db"

        self.conn = sqlite3.connect(self.db_path)
        self.conn.row_factory = sqlite3.Row
        self.conn.execute("PRAGMA foreign_keys = ON")

        with open(SCHEMA_FILE, "r", encoding="utf-8") as file:
            self.conn.executescript(file.read())

        if SEED_FILE.exists():
            with open(SEED_FILE, "r", encoding="utf-8") as file:
                self.conn.executescript(file.read())

        self.conn.commit()

        role = self.conn.execute(
            "SELECT id FROM roles LIMIT 1"
        ).fetchone()

        if role:
            self.role_id = role["id"]
        else:
            cursor = self.conn.execute(
                "INSERT INTO roles (role_name) VALUES (?)",
                ("test_role",)
            )
            self.role_id = cursor.lastrowid

        self.conn.commit()

    def tearDown(self):
        self.conn.close()
        self.temp_dir.cleanup()

    # =========================
    # USERS CRUD
    # =========================

    def test_create_user(self):
        cursor = self.conn.execute(
            """
            INSERT INTO users
            (username, full_name, password_hash, role_id)
            VALUES (?, ?, ?, ?)
            """,
            ("testuser", "Test User", "test_hash", self.role_id)
        )

        self.conn.commit()

        user = self.conn.execute(
            "SELECT * FROM users WHERE id = ?",
            (cursor.lastrowid,)
        ).fetchone()

        self.assertIsNotNone(user)
        self.assertEqual(user["username"], "testuser")

    def test_update_user(self):
        cursor = self.conn.execute(
            """
            INSERT INTO users
            (username, full_name, password_hash, role_id)
            VALUES (?, ?, ?, ?)
            """,
            ("updateuser", "Old Name", "test_hash", self.role_id)
        )

        user_id = cursor.lastrowid

        self.conn.execute(
            "UPDATE users SET full_name = ? WHERE id = ?",
            ("New Name", user_id)
        )
        self.conn.commit()

        user = self.conn.execute(
            "SELECT full_name FROM users WHERE id = ?",
            (user_id,)
        ).fetchone()

        self.assertEqual(user["full_name"], "New Name")

    def test_search_user(self):
        self.conn.execute(
            """
            INSERT INTO users
            (username, full_name, password_hash, role_id)
            VALUES (?, ?, ?, ?)
            """,
            ("searchuser", "Search Person", "test_hash", self.role_id)
        )
        self.conn.commit()

        user = self.conn.execute(
            "SELECT * FROM users WHERE username = ?",
            ("searchuser",)
        ).fetchone()

        self.assertIsNotNone(user)

    def test_soft_delete_user(self):
        cursor = self.conn.execute(
            """
            INSERT INTO users
            (username, full_name, password_hash, role_id)
            VALUES (?, ?, ?, ?)
            """,
            ("inactiveuser", "Inactive User", "test_hash", self.role_id)
        )

        user_id = cursor.lastrowid

        self.conn.execute(
            "UPDATE users SET is_active = 0 WHERE id = ?",
            (user_id,)
        )
        self.conn.commit()

        user = self.conn.execute(
            "SELECT is_active FROM users WHERE id = ?",
            (user_id,)
        ).fetchone()

        self.assertEqual(user["is_active"], 0)

    # =========================
    # PERSONS CRUD
    # =========================

    def test_create_person(self):
        cursor = self.conn.execute(
            """
            INSERT INTO persons
            (full_name, father_name, phone, address)
            VALUES (?, ?, ?, ?)
            """,
            ("Test Person", "Test Father", "0700000000", "Kabul")
        )
        self.conn.commit()

        person = self.conn.execute(
            "SELECT * FROM persons WHERE id = ?",
            (cursor.lastrowid,)
        ).fetchone()

        self.assertIsNotNone(person)
        self.assertEqual(person["full_name"], "Test Person")

    def test_update_person(self):
        cursor = self.conn.execute(
            "INSERT INTO persons (full_name) VALUES (?)",
            ("Old Person",)
        )
        person_id = cursor.lastrowid

        self.conn.execute(
            "UPDATE persons SET full_name = ? WHERE id = ?",
            ("Updated Person", person_id)
        )
        self.conn.commit()

        person = self.conn.execute(
            "SELECT full_name FROM persons WHERE id = ?",
            (person_id,)
        ).fetchone()

        self.assertEqual(person["full_name"], "Updated Person")

    def test_search_person(self):
        self.conn.execute(
            "INSERT INTO persons (full_name) VALUES (?)",
            ("Search Person",)
        )
        self.conn.commit()

        person = self.conn.execute(
            "SELECT * FROM persons WHERE full_name LIKE ?",
            ("%Search%",)
        ).fetchone()

        self.assertIsNotNone(person)

    def test_soft_delete_person(self):
        cursor = self.conn.execute(
            "INSERT INTO persons (full_name) VALUES (?)",
            ("Deleted Person",)
        )
        person_id = cursor.lastrowid

        self.conn.execute(
            """
            UPDATE persons
            SET is_deleted = 1, deleted_at = CURRENT_TIMESTAMP
            WHERE id = ?
            """,
            (person_id,)
        )
        self.conn.commit()

        person = self.conn.execute(
            "SELECT is_deleted FROM persons WHERE id = ?",
            (person_id,)
        ).fetchone()

        self.assertEqual(person["is_deleted"], 1)

    # =========================
    # CASES CRUD
    # =========================

    def test_create_case(self):
        cursor = self.conn.execute(
            """
            INSERT INTO cases
            (case_number, case_title, created_by)
            VALUES (?, ?, ?)
            """,
            ("TEST-001", "Test Case", None)
        )
        self.conn.commit()

        case = self.conn.execute(
            "SELECT * FROM cases WHERE id = ?",
            (cursor.lastrowid,)
        ).fetchone()

        self.assertIsNotNone(case)
        self.assertEqual(case["case_number"], "TEST-001")

    def test_update_case(self):
        cursor = self.conn.execute(
            """
            INSERT INTO cases (case_number, case_title)
            VALUES (?, ?)
            """,
            ("TEST-002", "Old Case Title")
        )
        case_id = cursor.lastrowid

        self.conn.execute(
            "UPDATE cases SET case_title = ? WHERE id = ?",
            ("Updated Case Title", case_id)
        )
        self.conn.commit()

        case = self.conn.execute(
            "SELECT case_title FROM cases WHERE id = ?",
            (case_id,)
        ).fetchone()

        self.assertEqual(case["case_title"], "Updated Case Title")

    def test_search_case(self):
        self.conn.execute(
            """
            INSERT INTO cases (case_number, case_title)
            VALUES (?, ?)
            """,
            ("TEST-003", "Search Case")
        )
        self.conn.commit()

        case = self.conn.execute(
            "SELECT * FROM cases WHERE case_number = ?",
            ("TEST-003",)
        ).fetchone()

        self.assertIsNotNone(case)

    def test_soft_delete_case(self):
        cursor = self.conn.execute(
            """
            INSERT INTO cases (case_number, case_title)
            VALUES (?, ?)
            """,
            ("TEST-004", "Deleted Case")
        )
        case_id = cursor.lastrowid

        self.conn.execute(
            """
            UPDATE cases
            SET is_deleted = 1, deleted_at = CURRENT_TIMESTAMP
            WHERE id = ?
            """,
            (case_id,)
        )
        self.conn.commit()

        case = self.conn.execute(
            "SELECT is_deleted FROM cases WHERE id = ?",
            (case_id,)
        ).fetchone()

        self.assertEqual(case["is_deleted"], 1)

    # =========================
    # RELATIONSHIP TESTS
    # =========================

    def test_case_person_relationship(self):
        case_cursor = self.conn.execute(
            """
            INSERT INTO cases (case_number, case_title)
            VALUES (?, ?)
            """,
            ("TEST-005", "Relationship Case")
        )

        person_cursor = self.conn.execute(
            "INSERT INTO persons (full_name) VALUES (?)",
            ("Relationship Person",)
        )

        self.conn.execute(
            """
            INSERT INTO case_parties
            (case_id, person_id, party_type)
            VALUES (?, ?, ?)
            """,
            (case_cursor.lastrowid, person_cursor.lastrowid, "plaintiff")
        )
        self.conn.commit()

        relation = self.conn.execute(
            """
            SELECT * FROM case_parties
            WHERE case_id = ? AND person_id = ?
            """,
            (case_cursor.lastrowid, person_cursor.lastrowid)
        ).fetchone()

        self.assertIsNotNone(relation)
        self.assertEqual(relation["party_type"], "plaintiff")

    def test_foreign_key_protection(self):
        with self.assertRaises(sqlite3.IntegrityError):
            self.conn.execute(
                """
                INSERT INTO case_parties
                (case_id, person_id, party_type)
                VALUES (?, ?, ?)
                """,
                (999999, 999999, "plaintiff")
            )

        self.conn.rollback()

    def test_unique_case_number(self):
        self.conn.execute(
            """
            INSERT INTO cases (case_number, case_title)
            VALUES (?, ?)
            """,
            ("UNIQUE-001", "First Case")
        )
        self.conn.commit()

        with self.assertRaises(sqlite3.IntegrityError):
            self.conn.execute(
                """
                INSERT INTO cases (case_number, case_title)
                VALUES (?, ?)
                """,
                ("UNIQUE-001", "Second Case")
            )

        self.conn.rollback()


if __name__ == "__main__":
    unittest.main()
    
