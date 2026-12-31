
"""
د اسنادو او دوسیو د اړیکو مدیریت

- سند له دوسیې سره تړل
- د سند او دوسیې اړیکه ثبتول
- د اړیکې معلومات ترلاسه کول
- د دوسیې اړوند اسنادو لېست
- د سند اړوند دوسیې لېست
- د اړیکو پلټنه
- د سند او دوسیې اړیکه حذف
- د اړیکو شمېر
"""

from database.connection import database_connection, transaction


def _to_dict(row):
    return dict(row) if row else None


def create_document_link(
    document_id,
    case_id,
    link_description=None,
    linked_by=None
):
    if not document_id:
        raise ValueError("د سند پېژندشمېره اړینه ده.")

    if not case_id:
        raise ValueError("د دوسیې پېژندشمېره اړینه ده.")

    with database_connection() as conn:
        with transaction(conn):

            document = conn.execute(
                "SELECT id FROM documents WHERE id = ?",
                (document_id,)
            ).fetchone()

            if not document:
                raise ValueError("سند ونه موندل شو.")

            case = conn.execute(
                "SELECT id FROM cases WHERE id = ?",
                (case_id,)
            ).fetchone()

            if not case:
                raise ValueError("دوسیه ونه موندل شوه.")

            existing = conn.execute(
                """
                SELECT id
                FROM document_links
                WHERE document_id = ? AND case_id = ?
                """,
                (document_id, case_id)
            ).fetchone()

            if existing:
                raise ValueError("دا سند له دې دوسیې سره مخکې تړل شوی دی.")

            cursor = conn.execute(
                """
                INSERT INTO document_links (
                    document_id,
                    case_id,
                    link_description,
                    linked_by
                )
                VALUES (?, ?, ?, ?)
                """,
                (
                    document_id,
                    case_id,
                    link_description,
                    linked_by
                )
            )

            link_id = cursor.lastrowid

    return get_document_link(link_id)


def get_document_link(link_id):
    with database_connection() as conn:
        row = conn.execute(
            """
            SELECT
                dl.*,
                d.document_title,
                c.id AS linked_case_id
            FROM document_links dl
            LEFT JOIN documents d
                ON d.id = dl.document_id
            LEFT JOIN cases c
                ON c.id = dl.case_id
            WHERE dl.id = ?
            """,
            (link_id,)
        ).fetchone()

    return _to_dict(row)


def list_case_documents(case_id):
    with database_connection() as conn:
        rows = conn.execute(
            """
            SELECT
                dl.*,
                d.document_title,
                d.file_path,
                d.document_type
            FROM document_links dl
            INNER JOIN documents d
                ON d.id = dl.document_id
            WHERE dl.case_id = ?
            ORDER BY dl.id DESC
            """,
            (case_id,)
        ).fetchall()

    return [_to_dict(row) for row in rows]


def list_document_cases(document_id):
    with database_connection() as conn:
        rows = conn.execute(
            """
            SELECT
                dl.*,
                c.id AS linked_case_id
            FROM document_links dl
            INNER JOIN cases c
                ON c.id = dl.case_id
            WHERE dl.document_id = ?
            ORDER BY dl.id DESC
            """,
            (document_id,)
        ).fetchall()

    return [_to_dict(row) for row in rows]


def search_document_links(search_text):
    pattern = f"%{(search_text or '').strip()}%"

    with database_connection() as conn:
        rows = conn.execute(
            """
            SELECT
                dl.*,
                d.document_title,
                c.id AS linked_case_id
            FROM document_links dl
            LEFT JOIN documents d
                ON d.id = dl.document_id
            LEFT JOIN cases c
                ON c.id = dl.case_id
            WHERE
                d.document_title LIKE ?
                OR dl.link_description LIKE ?
            ORDER BY dl.id DESC
            """,
            (pattern, pattern)
        ).fetchall()

    return [_to_dict(row) for row in rows]


def update_document_link(
    link_id,
    link_description=None
):
    with database_connection() as conn:
        with transaction(conn):
            cursor = conn.execute(
                """
                UPDATE document_links
                SET link_description = ?
                WHERE id = ?
                """,
                (link_description, link_id)
            )

            if cursor.rowcount == 0:
                raise ValueError("د سند اړیکه ونه موندل شوه.")

    return get_document_link(link_id)


def delete_document_link(link_id):
    with database_connection() as conn:
        with transaction(conn):
            cursor = conn.execute(
                """
                DELETE FROM document_links
                WHERE id = ?
                """,
                (link_id,)
            )

            if cursor.rowcount == 0:
                raise ValueError("د سند اړیکه ونه موندل شوه.")

    return True


def count_document_links(case_id=None):
    with database_connection() as conn:
        if case_id is None:
            row = conn.execute(
                """
                SELECT COUNT(*) AS total
                FROM document_links
                """
            ).fetchone()
        else:
            row = conn.execute(
                """
                SELECT COUNT(*) AS total
                FROM document_links
                WHERE case_id = ?
                """,
                (case_id,)
            ).fetchone()

    return row["total"]
    
