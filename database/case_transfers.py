
"""
د دوسیو د انتقال مدیریت

- د دوسیې انتقال ثبتول
- د انتقال معلومات سمول
- د انتقالاتو لېست
- د انتقالاتو پلټنه
- د یوې دوسیې د انتقالاتو تاریخچه
- د انتقال حذف
- د انتقالاتو شمېر
"""

from database.connection import database_connection, transaction


def _to_dict(row):
    return dict(row) if row else None


def create_case_transfer(
    case_id,
    from_section,
    to_section,
    transfer_date,
    reason=None,
    description=None,
    transferred_by=None
):
    if not case_id:
        raise ValueError("د دوسیې پېژندشمېره اړینه ده.")

    if not to_section or not to_section.strip():
        raise ValueError("د انتقال مقصد اړین دی.")

    if not transfer_date:
        raise ValueError("د انتقال نېټه اړینه ده.")

    with database_connection() as conn:
        with transaction(conn):
            cursor = conn.execute(
                """
                INSERT INTO case_transfers (
                    case_id,
                    from_section,
                    to_section,
                    transfer_date,
                    reason,
                    description,
                    transferred_by
                )
                VALUES (?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    case_id,
                    from_section,
                    to_section.strip(),
                    transfer_date,
                    reason,
                    description,
                    transferred_by
                )
            )

            transfer_id = cursor.lastrowid

    return get_case_transfer(transfer_id)


def get_case_transfer(transfer_id):
    with database_connection() as conn:
        row = conn.execute(
            """
            SELECT *
            FROM case_transfers
            WHERE id = ?
            """,
            (transfer_id,)
        ).fetchone()

    return _to_dict(row)


def list_case_transfers(case_id=None):
    with database_connection() as conn:
        if case_id is None:
            rows = conn.execute(
                """
                SELECT *
                FROM case_transfers
                ORDER BY transfer_date DESC, id DESC
                """
            ).fetchall()
        else:
            rows = conn.execute(
                """
                SELECT *
                FROM case_transfers
                WHERE case_id = ?
                ORDER BY transfer_date DESC, id DESC
                """,
                (case_id,)
            ).fetchall()

    return [_to_dict(row) for row in rows]


def search_case_transfers(search_text):
    pattern = f"%{(search_text or '').strip()}%"

    with database_connection() as conn:
        rows = conn.execute(
            """
            SELECT *
            FROM case_transfers
            WHERE
                from_section LIKE ?
                OR to_section LIKE ?
                OR reason LIKE ?
                OR description LIKE ?
            ORDER BY transfer_date DESC
            """,
            (pattern, pattern, pattern, pattern)
        ).fetchall()

    return [_to_dict(row) for row in rows]


def update_case_transfer(
    transfer_id,
    from_section,
    to_section,
    transfer_date,
    reason=None,
    description=None
):
    if not to_section or not to_section.strip():
        raise ValueError("د انتقال مقصد اړین دی.")

    if not transfer_date:
        raise ValueError("د انتقال نېټه اړینه ده.")

    with database_connection() as conn:
        with transaction(conn):
            cursor = conn.execute(
                """
                UPDATE case_transfers
                SET
                    from_section = ?,
                    to_section = ?,
                    transfer_date = ?,
                    reason = ?,
                    description = ?
                WHERE id = ?
                """,
                (
                    from_section,
                    to_section.strip(),
                    transfer_date,
                    reason,
                    description,
                    transfer_id
                )
            )

            if cursor.rowcount == 0:
                raise ValueError("د انتقال معلومات ونه موندل شول.")

    return get_case_transfer(transfer_id)


def delete_case_transfer(transfer_id):
    with database_connection() as conn:
        with transaction(conn):
            cursor = conn.execute(
                """
                DELETE FROM case_transfers
                WHERE id = ?
                """,
                (transfer_id,)
            )

            if cursor.rowcount == 0:
                raise ValueError("د انتقال معلومات ونه موندل شول.")

    return True


def count_case_transfers(case_id=None):
    with database_connection() as conn:
        if case_id is None:
            row = conn.execute(
                """
                SELECT COUNT(*) AS total
                FROM case_transfers
                """
            ).fetchone()
        else:
            row = conn.execute(
                """
                SELECT COUNT(*) AS total
                FROM case_transfers
                WHERE case_id = ?
                """,
                (case_id,)
            ).fetchone()

    return row["total"]
    
