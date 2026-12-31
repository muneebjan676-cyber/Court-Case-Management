
"""
د قضایي اجراآتو د ډولونو مدیریت

- د اجراآتو ډول ثبتول
- د اجراآتو ډول سمول
- د اجراآتو ډولونو لېست
- د اجراآتو ډول پلټنه
- فعال او غیرفعال کول
- د سیسټمي ډولونو ساتنه
"""

from database.connection import database_connection, transaction


def _to_dict(row):
    return dict(row) if row else None


def create_proceeding_type(type_name, is_system=0):
    if not type_name or not type_name.strip():
        raise ValueError("د اجراآتو نوم اړین دی.")

    with database_connection() as conn:
        with transaction(conn):
            cursor = conn.execute(
                """
                INSERT INTO proceeding_types (
                    type_name,
                    is_system
                )
                VALUES (?, ?)
                """,
                (type_name.strip(), int(bool(is_system)))
            )

            type_id = cursor.lastrowid

    return get_proceeding_type(type_id)


def get_proceeding_type(type_id):
    with database_connection() as conn:
        row = conn.execute(
            """
            SELECT *
            FROM proceeding_types
            WHERE id = ?
            """,
            (type_id,)
        ).fetchone()

    return _to_dict(row)


def list_proceeding_types(active_only=True):
    with database_connection() as conn:
        if active_only:
            rows = conn.execute(
                """
                SELECT *
                FROM proceeding_types
                WHERE is_active = 1
                ORDER BY type_name
                """
            ).fetchall()
        else:
            rows = conn.execute(
                """
                SELECT *
                FROM proceeding_types
                ORDER BY type_name
                """
            ).fetchall()

    return [_to_dict(row) for row in rows]


def search_proceeding_types(search_text):
    pattern = f"%{(search_text or '').strip()}%"

    with database_connection() as conn:
        rows = conn.execute(
            """
            SELECT *
            FROM proceeding_types
            WHERE type_name LIKE ?
            ORDER BY type_name
            """,
            (pattern,)
        ).fetchall()

    return [_to_dict(row) for row in rows]


def update_proceeding_type(type_id, type_name):
    if not type_name or not type_name.strip():
        raise ValueError("د اجراآتو نوم اړین دی.")

    with database_connection() as conn:
        with transaction(conn):
            cursor = conn.execute(
                """
                UPDATE proceeding_types
                SET type_name = ?
                WHERE id = ?
                """,
                (type_name.strip(), type_id)
            )

            if cursor.rowcount == 0:
                raise ValueError("د اجراآتو ډول ونه موندل شو.")

    return get_proceeding_type(type_id)


def set_proceeding_type_active(type_id, is_active):
    if is_active not in (0, 1, False, True):
        raise ValueError("حالت باید ۰ یا ۱ وي.")

    with database_connection() as conn:
        with transaction(conn):
            cursor = conn.execute(
                """
                UPDATE proceeding_types
                SET is_active = ?
                WHERE id = ?
                """,
                (int(is_active), type_id)
            )

            if cursor.rowcount == 0:
                raise ValueError("د اجراآتو ډول ونه موندل شو.")

    return get_proceeding_type(type_id)


def delete_proceeding_type(type_id):
    with database_connection() as conn:
        with transaction(conn):
            row = conn.execute(
                """
                SELECT is_system
                FROM proceeding_types
                WHERE id = ?
                """,
                (type_id,)
            ).fetchone()

            if not row:
                raise ValueError("د اجراآتو ډول ونه موندل شو.")

            if row["is_system"]:
                raise ValueError("سیسټمي ډول نه شي حذف کېدای.")

            used = conn.execute(
                """
                SELECT COUNT(*) AS total
                FROM proceedings
                WHERE proceeding_type_id = ?
                """,
                (type_id,)
            ).fetchone()["total"]

            if used:
                raise ValueError(
                    "دا ډول په قضایي اجراآتو کې کارول شوی؛ "
                    "لومړی یې غیرفعال کړئ."
                )

            conn.execute(
                """
                DELETE FROM proceeding_types
                WHERE id = ?
                """,
                (type_id,)
            )

    return True


def count_proceeding_types():
    with database_connection() as conn:
        row = conn.execute(
            """
            SELECT COUNT(*) AS total
            FROM proceeding_types
            WHERE is_active = 1
            """
        ).fetchone()

    return row["total"]
    
