
"""
د دوسیو د تړلو او پای ته رسولو مدیریت

- د دوسیې د تړلو ثبت
- د تړلو معلومات سمول
- د تړل شویو دوسیو لېست
- د تړلو معلوماتو پلټنه
- د تړلو معلوماتو ترلاسه کول
- د تړلو ثبت حذف
- د تړل شویو دوسیو شمېر
"""

from database.connection import database_connection, transaction


def _to_dict(row):
    return dict(row) if row else None


def create_case_closure(
    case_id,
    closure_type,
    closure_date,
    decision_number=None,
    description=None,
    closed_by=None
):
    if not case_id:
        raise ValueError("د دوسیې پېژندشمېره اړینه ده.")

    if not closure_type or not closure_type.strip():
        raise ValueError("د تړلو ډول اړین دی.")

    if not closure_date:
        raise ValueError("د تړلو نېټه اړینه ده.")

    with database_connection() as conn:
        with transaction(conn):
            cursor = conn.execute(
                """
                INSERT INTO case_closures (
                    case_id,
                    closure_type,
                    closure_date,
                    decision_number,
                    description,
                    closed_by
                )
                VALUES (?, ?, ?, ?, ?, ?)
                """,
                (
                    case_id,
                    closure_type.strip(),
                    closure_date,
                    decision_number,
                    description,
                    closed_by
                )
            )

            closure_id = cursor.lastrowid

    return get_case_closure(closure_id)


def get_case_closure(closure_id):
    with database_connection() as conn:
        row = conn.execute(
            """
            SELECT *
            FROM case_closures
            WHERE id = ?
            """,
            (closure_id,)
        ).fetchone()

    return _to_dict(row)


def get_case_closure_by_case(case_id):
    with database_connection() as conn:
        rows = conn.execute(
            """
            SELECT *
            FROM case_closures
            WHERE case_id = ?
            ORDER BY closure_date DESC, id DESC
            """,
            (case_id,)
        ).fetchall()

    return [_to_dict(row) for row in rows]


def list_case_closures():
    with database_connection() as conn:
        rows = conn.execute(
            """
            SELECT *
            FROM case_closures
            ORDER BY closure_date DESC, id DESC
            """
        ).fetchall()

    return [_to_dict(row) for row in rows]


def search_case_closures(search_text):
    pattern = f"%{(search_text or '').strip()}%"

    with database_connection() as conn:
        rows = conn.execute(
            """
            SELECT *
            FROM case_closures
            WHERE
                closure_type LIKE ?
                OR decision_number LIKE ?
                OR description LIKE ?
            ORDER BY closure_date DESC
            """,
            (pattern, pattern, pattern)
        ).fetchall()

    return [_to_dict(row) for row in rows]


def update_case_closure(
    closure_id,
    closure_type,
    closure_date,
    decision_number=None,
    description=None
):
    if not closure_type or not closure_type.strip():
        raise ValueError("د تړلو ډول اړین دی.")

    if not closure_date:
        raise ValueError("د تړلو نېټه اړینه ده.")

    with database_connection() as conn:
        with transaction(conn):
            cursor = conn.execute(
                """
                UPDATE case_closures
                SET
                    closure_type = ?,
                    closure_date = ?,
                    decision_number = ?,
                    description = ?
                WHERE id = ?
                """,
                (
                    closure_type.strip(),
                    closure_date,
                    decision_number,
                    description,
                    closure_id
                )
            )

            if cursor.rowcount == 0:
                raise ValueError("د دوسیې د تړلو معلومات ونه موندل شول.")

    return get_case_closure(closure_id)


def delete_case_closure(closure_id):
    with database_connection() as conn:
        with transaction(conn):
            cursor = conn.execute(
                """
                DELETE FROM case_closures
                WHERE id = ?
                """,
                (closure_id,)
            )

            if cursor.rowcount == 0:
                raise ValueError("د تړلو معلومات ونه موندل شول.")

    return True


def count_case_closures():
    with database_connection() as conn:
        row = conn.execute(
            """
            SELECT COUNT(*) AS total
            FROM case_closures
            """
        ).fetchone()

    return row["total"]
    
