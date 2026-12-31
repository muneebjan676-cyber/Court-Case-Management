
"""
د یادښتونو مدیریت

- د نوي یادښت ثبتول
- د یادښت سمول
- د یادښتونو لېست
- د یادښت پلټنه
- د یادښت معلومات ترلاسه کول
- د یادښت حذف
- د یوې دوسیې یادښتونه
- د یادښتونو شمېر
"""

from database.connection import database_connection, transaction


def _to_dict(row):
    return dict(row) if row else None


def create_note(
    note_title,
    note_content,
    case_id=None,
    created_by=None
):
    if not note_title or not note_title.strip():
        raise ValueError("د یادښت سرلیک اړین دی.")

    if not note_content or not note_content.strip():
        raise ValueError("د یادښت متن اړین دی.")

    with database_connection() as conn:
        with transaction(conn):
            cursor = conn.execute(
                """
                INSERT INTO notes (
                    note_title,
                    note_content,
                    case_id,
                    created_by
                )
                VALUES (?, ?, ?, ?)
                """,
                (
                    note_title.strip(),
                    note_content.strip(),
                    case_id,
                    created_by
                )
            )

            note_id = cursor.lastrowid

    return get_note(note_id)


def get_note(note_id):
    with database_connection() as conn:
        row = conn.execute(
            """
            SELECT *
            FROM notes
            WHERE id = ?
            """,
            (note_id,)
        ).fetchone()

    return _to_dict(row)


def list_notes(case_id=None):
    with database_connection() as conn:
        if case_id is None:
            rows = conn.execute(
                """
                SELECT *
                FROM notes
                ORDER BY id DESC
                """
            ).fetchall()
        else:
            rows = conn.execute(
                """
                SELECT *
                FROM notes
                WHERE case_id = ?
                ORDER BY id DESC
                """,
                (case_id,)
            ).fetchall()

    return [_to_dict(row) for row in rows]


def search_notes(search_text):
    pattern = f"%{(search_text or '').strip()}%"

    with database_connection() as conn:
        rows = conn.execute(
            """
            SELECT *
            FROM notes
            WHERE
                note_title LIKE ?
                OR note_content LIKE ?
            ORDER BY id DESC
            """,
            (pattern, pattern)
        ).fetchall()

    return [_to_dict(row) for row in rows]


def update_note(
    note_id,
    note_title,
    note_content
):
    if not note_title or not note_title.strip():
        raise ValueError("د یادښت سرلیک اړین دی.")

    if not note_content or not note_content.strip():
        raise ValueError("د یادښت متن اړین دی.")

    with database_connection() as conn:
        with transaction(conn):
            cursor = conn.execute(
                """
                UPDATE notes
                SET
                    note_title = ?,
                    note_content = ?,
                    updated_at = CURRENT_TIMESTAMP
                WHERE id = ?
                """,
                (
                    note_title.strip(),
                    note_content.strip(),
                    note_id
                )
            )

            if cursor.rowcount == 0:
                raise ValueError("یادښت ونه موندل شو.")

    return get_note(note_id)


def delete_note(note_id):
    with database_connection() as conn:
        with transaction(conn):
            cursor = conn.execute(
                """
                DELETE FROM notes
                WHERE id = ?
                """,
                (note_id,)
            )

            if cursor.rowcount == 0:
                raise ValueError("یادښت ونه موندل شو.")

    return True


def count_notes(case_id=None):
    with database_connection() as conn:
        if case_id is None:
            row = conn.execute(
                """
                SELECT COUNT(*) AS total
                FROM notes
                """
            ).fetchone()
        else:
            row = conn.execute(
                """
                SELECT COUNT(*) AS total
                FROM notes
                WHERE case_id = ?
                """,
                (case_id,)
            ).fetchone()

    return row["total"]
    
