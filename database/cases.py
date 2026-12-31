
"""
د محکمې د دوسیو مدیریت
Cases Management Module

Features:
- Register cases
- Update case information
- Search and list cases
- Soft delete and restore cases
- Manage favorites
- Case statistics
"""

from database.connection import database_connection, transaction


def _case_dict(row):
    return dict(row) if row else None


def create_case(
    case_number,
    case_title,
    category_id=None,
    subcategory_id=None,
    registration_number=None,
    reference_number=None,
    case_type=None,
    case_subject=None,
    description=None,
    registration_date=None,
    solar_year=None,
    solar_month_id=None,
    number_range_id=None,
    procedural_status="new",
    priority="normal",
    country="افغانستان",
    province=None,
    court_name=None,
    judicial_zone=None,
    court_division=None,
    section=None,
    department=None,
    assigned_judge=None,
    assigned_employee=None,
    current_location=None,
    created_by=None
):
    if not case_number or not case_number.strip():
        raise ValueError("د دوسیې شمېره اړینه ده.")

    if not case_title or not case_title.strip():
        raise ValueError("د دوسیې عنوان اړین دی.")

    with database_connection() as conn:
        with transaction(conn):
            cursor = conn.execute(
                """
                INSERT INTO cases (
                    case_number,
                    registration_number,
                    reference_number,
                    case_title,
                    category_id,
                    subcategory_id,
                    case_type,
                    case_subject,
                    description,
                    registration_date,
                    solar_year,
                    solar_month_id,
                    number_range_id,
                    procedural_status,
                    priority,
                    country,
                    province,
                    court_name,
                    judicial_zone,
                    court_division,
                    section,
                    department,
                    assigned_judge,
                    assigned_employee,
                    current_location,
                    created_by
                )
                VALUES (
                    ?, ?, ?, ?, ?, ?, ?, ?, ?, ?,
                    ?, ?, ?, ?, ?, ?, ?, ?, ?, ?,
                    ?, ?, ?, ?, ?, ?
                )
                """,
                (
                    case_number.strip(),
                    registration_number,
                    reference_number,
                    case_title.strip(),
                    category_id,
                    subcategory_id,
                    case_type,
                    case_subject,
                    description,
                    registration_date,
                    solar_year,
                    solar_month_id,
                    number_range_id,
                    procedural_status,
                    priority,
                    country,
                    province,
                    court_name,
                    judicial_zone,
                    court_division,
                    section,
                    department,
                    assigned_judge,
                    assigned_employee,
                    current_location,
                    created_by
                )
            )

            case_id = cursor.lastrowid

    return get_case(case_id)


def get_case(case_id):
    with database_connection() as conn:
        row = conn.execute(
            """
            SELECT *
            FROM cases
            WHERE id = ? AND is_deleted = 0
            """,
            (case_id,)
        ).fetchone()

    return _case_dict(row)


def update_case(case_id, **fields):
    allowed_fields = {
        "case_number",
        "registration_number",
        "reference_number",
        "case_title",
        "category_id",
        "subcategory_id",
        "case_type",
        "case_subject",
        "description",
        "registration_date",
        "solar_year",
        "solar_month_id",
        "number_range_id",
        "procedural_status",
        "priority",
        "country",
        "province",
        "court_name",
        "judicial_zone",
        "court_division",
        "section",
        "department",
        "assigned_judge",
        "assigned_employee",
        "current_location",
        "is_favorite",
        "is_closed"
    }

    if not fields:
        raise ValueError("د بدلون لپاره معلومات نه دي ورکړل شوي.")

    invalid = set(fields) - allowed_fields

    if invalid:
        raise ValueError(f"ناسم کالمونه: {', '.join(invalid)}")

    if "case_number" in fields:
        if not fields["case_number"] or not fields["case_number"].strip():
            raise ValueError("د دوسیې شمېره اړینه ده.")

    if "case_title" in fields:
        if not fields["case_title"] or not fields["case_title"].strip():
            raise ValueError("د دوسیې عنوان اړین دی.")

    for field in ("is_favorite", "is_closed"):
        if field in fields and fields[field] not in (0, 1, False, True):
            raise ValueError(f"{field} باید ۰ یا ۱ وي.")

    assignments = ", ".join(
        f"{field} = ?" for field in fields
    )

    values = list(fields.values())

    with database_connection() as conn:
        with transaction(conn):
            cursor = conn.execute(
                f"""
                UPDATE cases
                SET {assignments},
                    updated_at = CURRENT_TIMESTAMP
                WHERE id = ? AND is_deleted = 0
                """,
                (*values, case_id)
            )

            if cursor.rowcount == 0:
                raise ValueError("دوسیه ونه موندل شوه.")

    return get_case(case_id)


def search_cases(search_text, limit=100, offset=0):
    if limit < 1 or limit > 1000 or offset < 0:
        raise ValueError("د پلټنې د پایلو شمېر ناسم دی.")

    search_text = (search_text or "").strip()

    if not search_text:
        return list_cases(limit, offset)

    pattern = f"%{search_text}%"

    with database_connection() as conn:
        rows = conn.execute(
            """
            SELECT *
            FROM cases
            WHERE is_deleted = 0
              AND (
                  case_number LIKE ?
                  OR registration_number LIKE ?
                  OR reference_number LIKE ?
                  OR case_title LIKE ?
                  OR case_subject LIKE ?
                  OR assigned_judge LIKE ?
                  OR assigned_employee LIKE ?
              )
            ORDER BY id DESC
            LIMIT ? OFFSET ?
            """,
            (
                pattern, pattern, pattern, pattern,
                pattern, pattern, pattern,
                limit, offset
            )
        ).fetchall()

    return [_case_dict(row) for row in rows]


def list_cases(limit=100, offset=0):
    if limit < 1 or limit > 1000 or offset < 0:
        raise ValueError("د پایلو شمېر ناسم دی.")

    with database_connection() as conn:
        rows = conn.execute(
            """
            SELECT *
            FROM cases
            WHERE is_deleted = 0
            ORDER BY id DESC
            LIMIT ? OFFSET ?
            """,
            (limit, offset)
        ).fetchall()

    return [_case_dict(row) for row in rows]


def get_cases_by_category(category_id, limit=100, offset=0):
    with database_connection() as conn:
        rows = conn.execute(
            """
            SELECT *
            FROM cases
            WHERE category_id = ?
              AND is_deleted = 0
            ORDER BY id DESC
            LIMIT ? OFFSET ?
            """,
            (category_id, limit, offset)
        ).fetchall()

    return [_case_dict(row) for row in rows]


def get_cases_by_status(status, limit=100, offset=0):
    with database_connection() as conn:
        rows = conn.execute(
            """
            SELECT *
            FROM cases
            WHERE procedural_status = ?
              AND is_deleted = 0
            ORDER BY id DESC
            LIMIT ? OFFSET ?
            """,
            (status, limit, offset)
        ).fetchall()

    return [_case_dict(row) for row in rows]


def delete_case(case_id, deleted_by=None):
    import json

    with database_connection() as conn:
        with transaction(conn):
            row = conn.execute(
                """
                SELECT *
                FROM cases
                WHERE id = ? AND is_deleted = 0
                """,
                (case_id,)
            ).fetchone()

            if not row:
                raise ValueError("دوسیه ونه موندل شوه.")

            original_data = json.dumps(
                dict(row),
                ensure_ascii=False
            )

            conn.execute(
                """
                INSERT INTO recycle_bin (
                    entity_type,
                    entity_id,
                    original_data,
                    deleted_by
                )
                VALUES ('cases', ?, ?, ?)
                """,
                (case_id, original_data, deleted_by)
            )

            conn.execute(
                """
                UPDATE cases
                SET is_deleted = 1,
                    deleted_at = CURRENT_TIMESTAMP,
                    updated_at = CURRENT_TIMESTAMP
                WHERE id = ?
                """,
                (case_id,)
            )

    return True


def restore_case(case_id):
    with database_connection() as conn:
        with transaction(conn):
            cursor = conn.execute(
                """
                UPDATE cases
                SET is_deleted = 0,
                    deleted_at = NULL,
                    updated_at = CURRENT_TIMESTAMP
                WHERE id = ? AND is_deleted = 1
                """,
                (case_id,)
            )

            if cursor.rowcount == 0:
                raise ValueError("حذف شوې دوسیه ونه موندل شوه.")

            conn.execute(
                """
                UPDATE recycle_bin
                SET is_restored = 1,
                    restored_at = CURRENT_TIMESTAMP
                WHERE entity_type = 'cases'
                  AND entity_id = ?
                  AND is_restored = 0
                """,
                (case_id,)
            )

    return get_case(case_id)


def get_deleted_cases(limit=100, offset=0):
    with database_connection() as conn:
        rows = conn.execute(
            """
            SELECT *
            FROM cases
            WHERE is_deleted = 1
            ORDER BY deleted_at DESC
            LIMIT ? OFFSET ?
            """,
            (limit, offset)
        ).fetchall()

    return [_case_dict(row) for row in rows]


def add_favorite(case_id, user_id):
    with database_connection() as conn:
        with transaction(conn):
            if not conn.execute(
                "SELECT id FROM cases WHERE id = ? AND is_deleted = 0",
                (case_id,)
            ).fetchone():
                raise ValueError("دوسیه ونه موندل شوه.")

            conn.execute(
                """
                INSERT INTO favorites (user_id, case_id)
                VALUES (?, ?)
                ON CONFLICT(user_id, case_id) DO NOTHING
                """,
                (user_id, case_id)
            )

            conn.execute(
                """
                UPDATE cases
                SET is_favorite = 1
                WHERE id = ?
                """,
                (case_id,)
            )

    return True


def remove_favorite(case_id, user_id):
    with database_connection() as conn:
        with transaction(conn):
            conn.execute(
                """
                DELETE FROM favorites
                WHERE case_id = ? AND user_id = ?
                """,
                (case_id, user_id)
            )

            remaining = conn.execute(
                """
                SELECT COUNT(*) AS total
                FROM favorites
                WHERE case_id = ?
                """,
                (case_id,)
            ).fetchone()["total"]

            if remaining == 0:
                conn.execute(
                    """
                    UPDATE cases
                    SET is_favorite = 0
                    WHERE id = ?
                    """,
                    (case_id,)
                )

    return True


def get_favorite_cases(user_id, limit=100, offset=0):
    with database_connection() as conn:
        rows = conn.execute(
            """
            SELECT c.*
            FROM cases c
            INNER JOIN favorites f ON f.case_id = c.id
            WHERE f.user_id = ?
              AND c.is_deleted = 0
            ORDER BY f.created_at DESC
            LIMIT ? OFFSET ?
            """,
            (user_id, limit, offset)
        ).fetchall()

    return [_case_dict(row) for row in rows]


def count_cases():
    with database_connection() as conn:
        row = conn.execute(
            """
            SELECT COUNT(*) AS total
            FROM cases
            WHERE is_deleted = 0
            """
        ).fetchone()

    return row["total"]


def get_case_statistics():
    with database_connection() as conn:
        rows = conn.execute(
            """
            SELECT
                procedural_status,
                COUNT(*) AS total
            FROM cases
            WHERE is_deleted = 0
            GROUP BY procedural_status
            ORDER BY total DESC
            """
        ).fetchall()

        total = conn.execute(
            """
            SELECT COUNT(*) AS total
            FROM cases
            WHERE is_deleted = 0
            """
        ).fetchone()["total"]

        closed = conn.execute(
            """
            SELECT COUNT(*) AS total
            FROM cases
            WHERE is_deleted = 0 AND is_closed = 1
            """
        ).fetchone()["total"]

    return {
        "total": total,
        "closed": closed,
        "open": total - closed,
        "by_status": [_case_dict(row) for row in rows]
    }
    
