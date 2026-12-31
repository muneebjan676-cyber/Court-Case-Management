
"""
د دوسیو د اړخونو او استازو مدیریت

مسوولیتونه:
- د مدعي ثبت
- د مدعي عليه ثبت
- د وکيل ثبت
- د استازي ثبت
- د شاهد ثبت
- د نورو اړوندو اشخاصو ثبت
- د اړخونو پلټنه، سمون او حذف
"""

import sqlite3

from database.connection import database_connection, transaction


VALID_PARTY_TYPES = {
    "plaintiff",
    "defendant",
    "lawyer",
    "representative",
    "witness",
    "other",
}

_UNSET = object()


def _to_dict(row):
    return dict(row) if row else None


def _validate_id(value, field_name="ID"):
    if isinstance(value, bool) or not isinstance(value, int) or value <= 0:
        raise ValueError(f"{field_name} باید یو مثبت عدد وي.")

    return value


def _validate_party_type(party_type):
    if party_type not in VALID_PARTY_TYPES:
        raise ValueError("د شخص د رول ډول ناسم دی.")

    return party_type


def _clean_notes(notes):
    if notes is None:
        return None

    if not isinstance(notes, str):
        raise ValueError("یادښتونه باید متني وي.")

    notes = notes.strip()
    return notes or None


def add_case_party(case_id, person_id, party_type, notes=None):
    case_id = _validate_id(case_id, "د دوسیې ID")
    person_id = _validate_id(person_id, "د شخص ID")
    party_type = _validate_party_type(party_type)
    notes = _clean_notes(notes)

    try:
        with database_connection() as conn:
            with transaction(conn):

                case = conn.execute(
                    """
                    SELECT id
                    FROM cases
                    WHERE id = ? AND is_deleted = 0
                    """,
                    (case_id,)
                ).fetchone()

                if not case:
                    raise ValueError("دوسیه ونه موندل شوه.")

                person = conn.execute(
                    """
                    SELECT id
                    FROM persons
                    WHERE id = ? AND is_deleted = 0
                    """,
                    (person_id,)
                ).fetchone()

                if not person:
                    raise ValueError("شخص ونه موندل شو.")

                cursor = conn.execute(
                    """
                    INSERT INTO case_parties (
                        case_id,
                        person_id,
                        party_type,
                        notes
                    )
                    VALUES (?, ?, ?, ?)
                    """,
                    (case_id, person_id, party_type, notes)
                )

                party_id = cursor.lastrowid

    except sqlite3.IntegrityError as exc:
        if "UNIQUE constraint failed" in str(exc):
            raise ValueError(
                "دا شخص له همدې رول سره په دې دوسیه کې مخکې ثبت شوی دی."
            ) from exc
        raise

    return get_case_party(party_id)


def get_case_party(party_id):
    party_id = _validate_id(party_id, "د اړخ ID")

    with database_connection() as conn:
        row = conn.execute(
            """
            SELECT
                cp.*,
                p.full_name,
                p.father_name,
                p.grandfather_name,
                p.national_id,
                p.phone,
                p.address
            FROM case_parties cp
            JOIN persons p ON p.id = cp.person_id
            JOIN cases c ON c.id = cp.case_id
            WHERE cp.id = ?
              AND p.is_deleted = 0
              AND c.is_deleted = 0
            """,
            (party_id,)
        ).fetchone()

    return _to_dict(row)


def get_case_parties(case_id):
    case_id = _validate_id(case_id, "د دوسیې ID")

    with database_connection() as conn:
        rows = conn.execute(
            """
            SELECT
                cp.*,
                p.full_name,
                p.father_name,
                p.grandfather_name,
                p.national_id,
                p.phone,
                p.address
            FROM case_parties cp
            JOIN persons p ON p.id = cp.person_id
            JOIN cases c ON c.id = cp.case_id
            WHERE cp.case_id = ?
              AND p.is_deleted = 0
              AND c.is_deleted = 0
            ORDER BY cp.id
            """,
            (case_id,)
        ).fetchall()

    return [_to_dict(row) for row in rows]


def get_parties_by_type(case_id, party_type):
    case_id = _validate_id(case_id, "د دوسیې ID")
    party_type = _validate_party_type(party_type)

    with database_connection() as conn:
        rows = conn.execute(
            """
            SELECT
                cp.*,
                p.full_name,
                p.father_name,
                p.grandfather_name,
                p.national_id,
                p.phone,
                p.address
            FROM case_parties cp
            JOIN persons p ON p.id = cp.person_id
            JOIN cases c ON c.id = cp.case_id
            WHERE cp.case_id = ?
              AND cp.party_type = ?
              AND p.is_deleted = 0
              AND c.is_deleted = 0
            ORDER BY cp.id
            """,
            (case_id, party_type)
        ).fetchall()

    return [_to_dict(row) for row in rows]


def update_case_party(
    party_id,
    party_type=None,
    notes=_UNSET
):
    party_id = _validate_id(party_id, "د اړخ ID")

    if party_type is not None:
        party_type = _validate_party_type(party_type)

    if notes is not _UNSET:
        notes = _clean_notes(notes)

    with database_connection() as conn:
        with transaction(conn):

            row = conn.execute(
                """
                SELECT id
                FROM case_parties
                WHERE id = ?
                """,
                (party_id,)
            ).fetchone()

            if not row:
                raise ValueError(
                    "د دوسیې اړوند شخص ونه موندل شو."
                )

            if party_type is not None and notes is not _UNSET:
                conn.execute(
                    """
                    UPDATE case_parties
                    SET party_type = ?,
                        notes = ?
                    WHERE id = ?
                    """,
                    (party_type, notes, party_id)
                )

            elif party_type is not None:
                conn.execute(
                    """
                    UPDATE case_parties
                    SET party_type = ?
                    WHERE id = ?
                    """,
                    (party_type, party_id)
                )

            elif notes is not _UNSET:
                conn.execute(
                    """
                    UPDATE case_parties
                    SET notes = ?
                    WHERE id = ?
                    """,
                    (notes, party_id)
                )

    return get_case_party(party_id)


def remove_case_party(party_id):
    party_id = _validate_id(party_id, "د اړخ ID")

    with database_connection() as conn:
        with transaction(conn):

            cursor = conn.execute(
                """
                DELETE FROM case_parties
                WHERE id = ?
                """,
                (party_id,)
            )

            if cursor.rowcount == 0:
                raise ValueError(
                    "د دوسیې اړوند شخص ونه موندل شو."
                )

    return True


def count_case_parties(case_id):
    case_id = _validate_id(case_id, "د دوسیې ID")

    with database_connection() as conn:
        row = conn.execute(
            """
            SELECT COUNT(*) AS total
            FROM case_parties cp
            JOIN persons p ON p.id = cp.person_id
            JOIN cases c ON c.id = cp.case_id
            WHERE cp.case_id = ?
              AND p.is_deleted = 0
              AND c.is_deleted = 0
            """,
            (case_id,)
        ).fetchone()

    return row["total"]


def get_person_cases(person_id):
    person_id = _validate_id(person_id, "د شخص ID")

    with database_connection() as conn:
        rows = conn.execute(
            """
            SELECT
                cp.party_type,
                cp.notes AS party_notes,
                c.*
            FROM case_parties cp
            JOIN cases c ON c.id = cp.case_id
            JOIN persons p ON p.id = cp.person_id
            WHERE cp.person_id = ?
              AND c.is_deleted = 0
              AND p.is_deleted = 0
            ORDER BY c.id DESC
            """,
            (person_id,)
        ).fetchall()

    return [_to_dict(row) for row in rows]
    
