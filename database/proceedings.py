
"""
د قضایي اجراآتو مدیریت
"""

from database.connection import database_connection, transaction


def _to_dict(row):
    return dict(row) if row else None


def create_proceeding(
    case_id,
    proceeding_type_id,
    proceeding_title,
    proceeding_date,
    hearing_id=None,
    description=None,
    responsible_person=None,
    notes=None,
    created_by=None
):
    if not proceeding_title or not proceeding_title.strip():
        raise ValueError("د اجراآتو عنوان اړین دی.")

    if not proceeding_date:
        raise ValueError("د اجراآتو نېټه اړینه ده.")

    with database_connection() as conn:
        with transaction(conn):
            cursor = conn.execute(
                """
                INSERT INTO proceedings (
                    case_id, hearing_id, proceeding_type_id,
                    proceeding_title, proceeding_date,
                    description, responsible_person,
                    notes, created_by
                )
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    case_id, hearing_id, proceeding_type_id,
                    proceeding_title.strip(), proceeding_date,
                    description, responsible_person,
                    notes, created_by
                )
            )
            proceeding_id = cursor.lastrowid

    return get_proceeding(proceeding_id)


def get_proceeding(proceeding_id):
    with database_connection() as conn:
        row = conn.execute(
            """
            SELECT p.*,
                   c.case_number,
                   t.type_name AS proceeding_type_name
            FROM proceedings p
            LEFT JOIN cases c ON c.id = p.case_id
            LEFT JOIN proceeding_types t
                ON t.id = p.proceeding_type_id
            WHERE p.id = ?
            """,
            (proceeding_id,)
        ).fetchone()

    return _to_dict(row)


def list_proceedings(case_id=None):
    query = """
        SELECT p.*,
               t.type_name AS proceeding_type_name
        FROM proceedings p
        LEFT JOIN proceeding_types t
            ON t.id = p.proceeding_type_id
    """
    params = []

    if case_id is not None:
        query += " WHERE p.case_id = ?"
        params.append(case_id)

    query += " ORDER BY p.proceeding_date DESC, p.id DESC"

    with database_connection() as conn:
        rows = conn.execute(query, params).fetchall()

    return [_to_dict(row) for row in rows]


def search_proceedings(search_text):
    pattern = f"%{(search_text or '').strip()}%"

    with database_connection() as conn:
        rows = conn.execute(
            """
            SELECT p.*,
                   c.case_number,
                   t.type_name AS proceeding_type_name
            FROM proceedings p
            LEFT JOIN cases c ON c.id = p.case_id
            LEFT JOIN proceeding_types t
                ON t.id = p.proceeding_type_id
            WHERE p.proceeding_title LIKE ?
               OR p.description LIKE ?
               OR p.notes LIKE ?
               OR c.case_number LIKE ?
            ORDER BY p.proceeding_date DESC
            """,
            (pattern, pattern, pattern, pattern)
        ).fetchall()

    return [_to_dict(row) for row in rows]


def update_proceeding(proceeding_id, **fields):
    allowed_fields = {
        "case_id",
        "hearing_id",
        "proceeding_type_id",
        "proceeding_title",
        "proceeding_date",
        "description",
        "responsible_person",
        "notes"
    }

    updates = {
        key: value
        for key, value in fields.items()
        if key in allowed_fields
    }

    if not updates:
        raise ValueError("د بدلون لپاره معتبر معلومات نشته.")

    if "proceeding_title" in updates:
        if not updates["proceeding_title"] or not updates["proceeding_title"].strip():
            raise ValueError("د اجراآتو عنوان اړین دی.")
        updates["proceeding_title"] = updates["proceeding_title"].strip()

    if "proceeding_date" in updates and not updates["proceeding_date"]:
        raise ValueError("د اجراآتو نېټه اړینه ده.")

    set_clause = ", ".join(
        f"{column} = ?" for column in updates
    )
    values = list(updates.values())
    values.append(proceeding_id)

    with database_connection() as conn:
        with transaction(conn):
            cursor = conn.execute(
                f"""
                UPDATE proceedings
                SET {set_clause},
                    updated_at = CURRENT_TIMESTAMP
                WHERE id = ?
                """,
                values
            )

            if cursor.rowcount == 0:
                raise ValueError("قضایي اجراآت ونه موندل شو.")

    return get_proceeding(proceeding_id)


def delete_proceeding(proceeding_id):
    """
    اجراآت د حذف پر ځای د بیاکتنې لپاره ساتي.
    """
    with database_connection() as conn:
        with transaction(conn):
            row = conn.execute(
                """
                SELECT *
                FROM proceedings
                WHERE id = ?
                """,
                (proceeding_id,)
            ).fetchone()

            if not row:
                raise ValueError("قضایي اجراآت ونه موندل شو.")

            conn.execute(
                """
                INSERT INTO recycle_bin (
                    record_type,
                    record_id,
                    record_data
                )
                VALUES (?, ?, ?)
                """,
                (
                    "proceeding",
                    proceeding_id,
                    str(dict(row))
                )
            )

            conn.execute(
                """
                DELETE FROM proceedings
                WHERE id = ?
                """,
                (proceeding_id,)
            )

    return True


def count_proceedings(case_id=None):
    with database_connection() as conn:
        if case_id is None:
            row = conn.execute(
                "SELECT COUNT(*) AS total FROM proceedings"
            ).fetchone()
        else:
            row = conn.execute(
                """
                SELECT COUNT(*) AS total
                FROM proceedings
                WHERE case_id = ?
                """,
                (case_id,)
            ).fetchone()

    return row["total"]
    
