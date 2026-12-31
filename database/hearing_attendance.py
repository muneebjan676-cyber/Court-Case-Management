
"""
د محکمې د دوسیو مدیریت
Hearing Attendance Management

Features:
- ثبت د جلسې حاضري
- ثبت د حاضر او غیر حاضر اشخاصو
- ثبت د معذور او نامعلوم حالت
- د حاضري معلوماتو سمون
- د حاضري لېست
- د حاضري احصائیه
- حذف د حاضري ثبت
"""

from database.connection import database_connection, transaction


VALID_STATUSES = {
    "present",
    "absent",
    "excused",
    "unknown",
}


def _to_dict(row):
    return dict(row) if row else None


def add_attendance(
    hearing_id,
    person_id,
    attendance_status,
    attendance_role=None,
    notes=None
):
    if attendance_status not in VALID_STATUSES:
        raise ValueError("د حاضري حالت ناسم دی.")

    with database_connection() as conn:
        with transaction(conn):

            hearing = conn.execute(
                "SELECT id FROM hearings WHERE id = ?",
                (hearing_id,)
            ).fetchone()

            if not hearing:
                raise ValueError("جلسه ونه موندل شوه.")

            person = conn.execute(
                """
                SELECT id FROM persons
                WHERE id = ? AND is_deleted = 0
                """,
                (person_id,)
            ).fetchone()

            if not person:
                raise ValueError("شخص ونه موندل شو.")

            cursor = conn.execute(
                """
                INSERT INTO hearing_attendance (
                    hearing_id,
                    person_id,
                    attendance_status,
                    attendance_role,
                    notes
                )
                VALUES (?, ?, ?, ?, ?)
                """,
                (
                    hearing_id,
                    person_id,
                    attendance_status,
                    attendance_role,
                    notes
                )
            )

            attendance_id = cursor.lastrowid

    return get_attendance(attendance_id)


def get_attendance(attendance_id):
    with database_connection() as conn:
        row = conn.execute(
            """
            SELECT
                ha.*,
                p.full_name,
                p.father_name,
                p.phone
            FROM hearing_attendance ha
            JOIN persons p ON p.id = ha.person_id
            WHERE ha.id = ?
            """,
            (attendance_id,)
        ).fetchone()

    return _to_dict(row)


def get_hearing_attendance(hearing_id):
    with database_connection() as conn:
        rows = conn.execute(
            """
            SELECT
                ha.*,
                p.full_name,
                p.father_name,
                p.grandfather_name,
                p.phone
            FROM hearing_attendance ha
            JOIN persons p ON p.id = ha.person_id
            WHERE ha.hearing_id = ?
            ORDER BY p.full_name
            """,
            (hearing_id,)
        ).fetchall()

    return [_to_dict(row) for row in rows]


def update_attendance(
    attendance_id,
    attendance_status=None,
    attendance_role=None,
    notes=None
):
    if (
        attendance_status is not None
        and attendance_status not in VALID_STATUSES
    ):
        raise ValueError("د حاضري حالت ناسم دی.")

    with database_connection() as conn:
        with transaction(conn):

            cursor = conn.execute(
                """
                UPDATE hearing_attendance
                SET
                    attendance_status = COALESCE(
                        ?, attendance_status
                    ),
                    attendance_role = COALESCE(
                        ?, attendance_role
                    ),
                    notes = ?
                WHERE id = ?
                """,
                (
                    attendance_status,
                    attendance_role,
                    notes,
                    attendance_id
                )
            )

            if cursor.rowcount == 0:
                raise ValueError("د حاضري ثبت ونه موندل شو.")

    return get_attendance(attendance_id)


def delete_attendance(attendance_id):
    with database_connection() as conn:
        with transaction(conn):

            cursor = conn.execute(
                """
                DELETE FROM hearing_attendance
                WHERE id = ?
                """,
                (attendance_id,)
            )

            if cursor.rowcount == 0:
                raise ValueError("د حاضري ثبت ونه موندل شو.")

    return True


def get_attendance_statistics(hearing_id):
    with database_connection() as conn:
        rows = conn.execute(
            """
            SELECT
                attendance_status,
                COUNT(*) AS total
            FROM hearing_attendance
            WHERE hearing_id = ?
            GROUP BY attendance_status
            """,
            (hearing_id,)
        ).fetchall()

    statistics = {
        "present": 0,
        "absent": 0,
        "excused": 0,
        "unknown": 0,
        "total": 0,
    }

    for row in rows:
        statistics[row["attendance_status"]] = row["total"]
        statistics["total"] += row["total"]

    return statistics


def get_person_attendance_history(person_id):
    with database_connection() as conn:
        rows = conn.execute(
            """
            SELECT
                ha.*,
                h.hearing_date,
                h.hearing_number,
                c.case_number,
                c.case_title
            FROM hearing_attendance ha
            JOIN hearings h ON h.id = ha.hearing_id
            JOIN cases c ON c.id = h.case_id
            WHERE ha.person_id = ?
              AND c.is_deleted = 0
            ORDER BY h.hearing_date DESC
            """,
            (person_id,)
        ).fetchall()

    return [_to_dict(row) for row in rows]
    
