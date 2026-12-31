
"""
د اسنادو مدیریت

- د سند ثبتول
- د سند معلومات سمول
- د اسنادو بشپړ لېست
- د سند پلټنه
- د سند معلومات ترلاسه کول
- د سند حذف
- د اسنادو شمېر
- د سند د فایل مسیر ثبتول
"""

from database.connection import database_connection, transaction


def _to_dict(row):
    return dict(row) if row else None


def create_document(
    document_title,
    file_path,
    document_type=None,
    description=None,
    file_extension=None,
    uploaded_by=None
):
    if not document_title or not document_title.strip():
        raise ValueError("د سند نوم اړین دی.")

    if not file_path or not file_path.strip():
        raise ValueError("د سند فایل مسیر اړین دی.")

    with database_connection() as conn:
        with transaction(conn):
            cursor = conn.execute(
                """
                INSERT INTO documents (
                    document_title,
                    file_path,
                    document_type,
                    description,
                    file_extension,
                    uploaded_by
                )
                VALUES (?, ?, ?, ?, ?, ?)
                """,
                (
                    document_title.strip(),
                    file_path.strip(),
                    document_type,
                    description,
                    file_extension,
                    uploaded_by
                )
            )

            document_id = cursor.lastrowid

    return get_document(document_id)


def get_document(document_id):
    with database_connection() as conn:
        row = conn.execute(
            """
            SELECT *
            FROM documents
            WHERE id = ?
            """,
            (document_id,)
        ).fetchone()

    return _to_dict(row)


def list_documents():
    with database_connection() as conn:
        rows = conn.execute(
            """
            SELECT *
            FROM documents
            ORDER BY id DESC
            """
        ).fetchall()

    return [_to_dict(row) for row in rows]


def search_documents(search_text):
    pattern = f"%{(search_text or '').strip()}%"

    with database_connection() as conn:
        rows = conn.execute(
            """
            SELECT *
            FROM documents
            WHERE
                document_title LIKE ?
                OR document_type LIKE ?
                OR description LIKE ?
                OR file_extension LIKE ?
            ORDER BY id DESC
            """,
            (pattern, pattern, pattern, pattern)
        ).fetchall()

    return [_to_dict(row) for row in rows]


def update_document(
    document_id,
    document_title,
    file_path,
    document_type=None,
    description=None,
    file_extension=None
):
    if not document_title or not document_title.strip():
        raise ValueError("د سند نوم اړین دی.")

    if not file_path or not file_path.strip():
        raise ValueError("د سند فایل مسیر اړین دی.")

    with database_connection() as conn:
        with transaction(conn):
            cursor = conn.execute(
                """
                UPDATE documents
                SET
                    document_title = ?,
                    file_path = ?,
                    document_type = ?,
                    description = ?,
                    file_extension = ?
                WHERE id = ?
                """,
                (
                    document_title.strip(),
                    file_path.strip(),
                    document_type,
                    description,
                    file_extension,
                    document_id
                )
            )

            if cursor.rowcount == 0:
                raise ValueError("سند ونه موندل شو.")

    return get_document(document_id)


def delete_document(document_id):
    with database_connection() as conn:
        with transaction(conn):
            cursor = conn.execute(
                """
                DELETE FROM documents
                WHERE id = ?
                """,
                (document_id,)
            )

            if cursor.rowcount == 0:
                raise ValueError("سند ونه موندل شو.")

    return True


def count_documents():
    with database_connection() as conn:
        row = conn.execute(
            """
            SELECT COUNT(*) AS total
            FROM documents
            """
        ).fetchone()

    return row["total"]
    
