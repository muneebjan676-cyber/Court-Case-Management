
"""
د محکمې د جلسو مدیریت

- د جلسې ثبت
- د جلسې معلوماتو سمون
- د جلسو پلټنه
- د راتلونکو جلسو کتنه
- د جلسې پرېکړې او اجراآت
- د راتلونکې جلسې ټاکل
- د جلسې حذف
"""

from database.connection import database_connection, transaction


def _to_dict(row):
    return dict(row) if row else None


def create_hearing(
    case_id,
    hearing_date,
    hearing_number=None,
    hearing_time=None,
    hearing_summary=None,
    judge_instructions=None,
    judicial_decision=None,
    next_hearing_date=None,
    absence_details=None,
    notes=None,
    created_by=None
):
    if not case_id:
        raise ValueError("د دوسیې پېژندشمېره اړینه ده.")

    if not hearing_date:
        raise ValueError("د جلسې نېټه اړینه ده.")

    with database_connection() as conn:
        with transaction(conn):
            case = conn.execute(
                """
                SELECT id FROM cases
                WHERE id = ? AND is_deleted = 0
                """,
                (case_id,)
            ).fetchone()

            if not case:
                raise ValueError("دوسیه ونه موندل شوه.")

            cursor = conn.execute(
                """
                INSERT INTO hearings (
                    case_id,
                    hearing_number,
                    hearing_date,
                    hearing_time,
                    hearing_summary,
                    judge_instructions,
                    judicial_decision,
                    next_hearing_date,
                    absence_details,
                    notes,
                    created_by
                )
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    case_id,
                    hearing_number,
                    hearing_date,
                    hearing_time,
                    hearing_summary,
                    judge_instructions,
                    judicial_decision,
                    next_hearing_date,
                    absence_details,
                    notes,
                    created_by
                )
            )

            hearing_id = cursor.lastrowid

    return get_hearing(hearing_id)


def get_hearing(hearing_id):
    with database_connection() as conn:
        row = conn.execute(
            """
            SELECT *
            FROM hearings
            WHERE id = ?
            """,
            (hearing_id,)
        ).fetchone()

    return _to_dict(row)


def get_case_hearings(case_id):
    with database_connection() as conn:
        rows = conn.execute(
            """
            SELECT *
            FROM hearings
            WHERE case_id = ?
            ORDER BY hearing_date DESC, hearing_time DESC
            """,
            (case_id,)
        ).fetchall()

    return [_to_dict(row) for row in rows]


def update_hearing(hearing_id, **fields):
    allowed_fields = {
        "hearing_number",
        "hearing_date",
        "hearing_time",
        "hearing_summary",
        "judge_instructions",
        "judicial_decision",
        "next_hearing_date",
        "absence_details",
        "notes"
    }

    if not fields:
        raise ValueError("د بدلون معلومات نه دي ورکړل شوي.")

    invalid = set(fields) - allowed_fields

    if invalid:
        raise ValueError("ناسم کالمونه: " + ", ".join(invalid))

    if "hearing_date" in fields and not fields["hearing_date"]:
        raise ValueError("د جلسې نېټه اړینه ده.")

    assignments = ", ".join(
        f"{field} = ?" for field in fields
    )

    with database_connection() as conn:
        with transaction(conn):
            cursor = conn.execute(
                f"""
                UPDATE hearings
                SET {assignments},
                    updated_at = CURRENT_TIMESTAMP
                WHERE id = ?
                """,
                (*fields.values(), hearing_id)
            )

            if cursor.rowcount == 0:
                raise ValueError("جلسه ونه موندل شوه.")

    return get_hearing(hearing_id)


def delete_hearing(hearing_id):
    with database_connection() as conn:
        with transaction(conn):
            cursor = conn.execute(
                """
                DELETE FROM hearings
                WHERE id = ?
                """,
                (hearing_id,)
            )

            if cursor.rowcount == 0:
                raise ValueError("جلسه ونه موندل شوه.")

    return True


def get_upcoming_hearings(today, limit=100):
    with database_connection() as conn:
        rows = conn.execute(
            """
            SELECT
                h.*,
                c.case_number,
                c.case_title
            FROM hearings h
            JOIN cases c ON c.id = h.case_id
            WHERE h.hearing_date >= ?
              AND c.is_deleted = 0
              AND c.is_closed = 0
            ORDER BY h.hearing_date, h.hearing_time
            LIMIT ?
            """,
            (today, limit)
        ).fetchall()

    return [_to_dict(row) for row in rows]


def get_hearings_by_date(start_date, end_date):
    with database_connection() as conn:
        rows = conn.execute(
            """
            SELECT
                h.*,
                c.case_number,
                c.case_title
            FROM hearings h
            JOIN cases c ON c.id = h.case_id
            WHERE h.hearing_date BETWEEN ? AND ?
              AND c.is_deleted = 0
            ORDER BY h.hearing_date, h.hearing_time
            """,
            (start_date, end_date)
        ).fetchall()

    return [_to_dict(row) for row in rows]


def count_case_hearings(case_id):
    with database_connection() as conn:
        row = conn.execute(
            """
            SELECT COUNT(*) AS total
            FROM hearings
            WHERE case_id = ?
            """,
            (case_id,)
        ).fetchone()

    return row["total"]


def get_hearing_statistics():
    with database_connection() as conn:
        row = conn.execute(
            """
            SELECT
                COUNT(*) AS total_hearings,
                COUNT(DISTINCT case_id) AS total_cases
            FROM hearings
            """
        ).fetchone()

    return _to_dict(row)
    
