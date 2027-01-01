"""
د محکمې د دوسیو مدیریت
Cases Management Module

Features:
- Register cases
- Update case information
- Search and list cases
- Soft delete and restore cases
- Manage user-specific favorites
- Case statistics
- Recycle bin integration
- Transaction-safe operations
"""

import json

from database.connection import (
    database_connection,
    transaction
)


# ============================================================
# 1. INTERNAL HELPERS
# ============================================================

def _case_dict(row):
    return dict(row) if row is not None else None


def _validate_id(value, field_name="ID"):
    if (
        isinstance(value, bool)
        or not isinstance(value, int)
        or value < 1
    ):
        raise ValueError(
            f"{field_name} must be a positive integer."
        )


def _validate_pagination(limit=100, offset=0):
    if (
        isinstance(limit, bool)
        or not isinstance(limit, int)
        or not 1 <= limit <= 1000
    ):
        raise ValueError(
            "Limit must be between 1 and 1000."
        )

    if (
        isinstance(offset, bool)
        or not isinstance(offset, int)
        or offset < 0
    ):
        raise ValueError(
            "Offset must be zero or greater."
        )


def _validate_boolean(value, field_name):
    if type(value) not in (int, bool) or value not in (0, 1):
        raise ValueError(
            f"{field_name} must be 0 or 1."
        )


def _validate_category_assignment(conn, category_id, subcategory_id):
    """Ensure a selected subcategory belongs to the selected root category."""
    if category_id is None:
        if subcategory_id is not None:
            raise ValueError("فرعي کټګوري باید له اصلي کټګورۍ سره وټاکل شي.")
        return

    _validate_id(category_id, "Category ID")
    category = conn.execute(
        """
        SELECT id, parent_id, is_active
        FROM categories
        WHERE id = ?
        """,
        (category_id,)
    ).fetchone()

    if category is None or category["parent_id"] is not None or not category["is_active"]:
        raise ValueError("اصلي کټګوري ناسمه یا غیرفعاله ده.")

    if subcategory_id is not None:
        _validate_id(subcategory_id, "Subcategory ID")
        subcategory = conn.execute(
            """
            SELECT id, parent_id, is_active
            FROM categories
            WHERE id = ?
            """,
            (subcategory_id,)
        ).fetchone()
        if (
            subcategory is None
            or subcategory["parent_id"] != category_id
            or not subcategory["is_active"]
        ):
            raise ValueError("فرعي کټګوري له ټاکل شوې اصلي کټګورۍ سره تړاو نه لري.")


# ============================================================
# 2. CREATE CASE
# ============================================================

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
    if not isinstance(case_number, str) or not case_number.strip():
        raise ValueError("د دوسیې شمېره اړینه ده.")

    if not isinstance(case_title, str) or not case_title.strip():
        raise ValueError("د دوسیې عنوان اړین دی.")

    with database_connection() as conn:
        with transaction(conn):

            _validate_category_assignment(
                conn, category_id, subcategory_id
            )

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


# ============================================================
# 3. GET SINGLE CASE
# ============================================================

def get_case(case_id):
    _validate_id(case_id, "Case ID")

    with database_connection() as conn:

        row = conn.execute(
            """
            SELECT *
            FROM cases
            WHERE id = ?
              AND is_deleted = 0
            """,
            (case_id,)
        ).fetchone()

    return _case_dict(row)


# ============================================================
# 4. UPDATE CASE
# ============================================================

def update_case(case_id, **fields):

    _validate_id(case_id, "Case ID")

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
        "is_closed"
    }

    if not fields:
        raise ValueError(
            "د بدلون لپاره معلومات نه دي ورکړل شوي."
        )

    invalid = set(fields) - allowed_fields

    if invalid:
        raise ValueError(
            f"ناسم کالمونه: {', '.join(sorted(invalid))}"
        )

    if "case_number" in fields:

        value = fields["case_number"]

        if not isinstance(value, str) or not value.strip():
            raise ValueError(
                "د دوسیې شمېره اړینه ده."
            )

        fields["case_number"] = value.strip()

    if "case_title" in fields:

        value = fields["case_title"]

        if not isinstance(value, str) or not value.strip():
            raise ValueError(
                "د دوسیې عنوان اړین دی."
            )

        fields["case_title"] = value.strip()

    if "is_closed" in fields:
        _validate_boolean(
            fields["is_closed"],
            "is_closed"
        )

    assignments = ", ".join(
        f"{field} = ?" for field in fields
    )

    values = list(fields.values())

    with database_connection() as conn:
        with transaction(conn):

            current = conn.execute(
                """
                SELECT category_id, subcategory_id
                FROM cases
                WHERE id = ? AND is_deleted = 0
                """,
                (case_id,)
            ).fetchone()
            if current is None:
                raise ValueError("دوسیه ونه موندل شوه.")

            _validate_category_assignment(
                conn,
                fields.get("category_id", current["category_id"]),
                fields.get("subcategory_id", current["subcategory_id"])
            )

            cursor = conn.execute(
                f"""
                UPDATE cases
                SET {assignments},
                    updated_at = CURRENT_TIMESTAMP
                WHERE id = ?
                  AND is_deleted = 0
                """,
                (*values, case_id)
            )

            if cursor.rowcount == 0:
                raise ValueError(
                    "دوسیه ونه موندل شوه."
                )

    return get_case(case_id)


# ============================================================
# 5. SEARCH CASES
# ============================================================

def search_cases(
    search_text,
    limit=100,
    offset=0
):
    _validate_pagination(limit, offset)

    search_text = (
        search_text.strip()
        if isinstance(search_text, str)
        else ""
    )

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
                pattern,
                pattern,
                pattern,
                pattern,
                pattern,
                pattern,
                pattern,
                limit,
                offset
            )
        ).fetchall()

    return [
        _case_dict(row)
        for row in rows
    ]


# ============================================================
# 6. LIST CASES
# ============================================================

def list_cases(limit=100, offset=0):

    _validate_pagination(limit, offset)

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

    return [
        _case_dict(row)
        for row in rows
    ]


# ============================================================
# 7. CASES BY CATEGORY
# ============================================================

def get_cases_by_category(
    category_id,
    limit=100,
    offset=0
):
    _validate_id(category_id, "Category ID")
    _validate_pagination(limit, offset)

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

    return [
        _case_dict(row)
        for row in rows
    ]


# ============================================================
# 8. CASES BY STATUS
# ============================================================

def get_cases_by_status(
    status,
    limit=100,
    offset=0
):
    if not isinstance(status, str) or not status.strip():
        raise ValueError(
            "د دوسیې وضعیت اړین دی."
        )

    _validate_pagination(limit, offset)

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
            (status.strip(), limit, offset)
        ).fetchall()

    return [
        _case_dict(row)
        for row in rows
    ]


# ============================================================
# 9. SOFT DELETE CASE
# ============================================================

def delete_case(
    case_id,
    deleted_by=None
):
    _validate_id(case_id, "Case ID")

    if deleted_by is not None:
        _validate_id(deleted_by, "User ID")

    with database_connection() as conn:
        with transaction(conn):

            row = conn.execute(
                """
                SELECT *
                FROM cases
                WHERE id = ?
                  AND is_deleted = 0
                """,
                (case_id,)
            ).fetchone()

            if not row:
                raise ValueError(
                    "دوسیه ونه موندل شوه."
                )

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
                (
                    case_id,
                    original_data,
                    deleted_by
                )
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


# ============================================================
# 10. RESTORE CASE
# ============================================================

def restore_case(case_id):

    _validate_id(case_id, "Case ID")

    with database_connection() as conn:
        with transaction(conn):

            row = conn.execute(
                """
                SELECT id
                FROM cases
                WHERE id = ?
                  AND is_deleted = 1
                """,
                (case_id,)
            ).fetchone()

            if not row:
                raise ValueError(
                    "حذف شوې دوسیه ونه موندل شوه."
                )

            recycle_record = conn.execute(
                """
                SELECT id
                FROM recycle_bin
                WHERE entity_type = 'cases'
                  AND entity_id = ?
                  AND is_restored = 0
                ORDER BY id DESC
                LIMIT 1
                """,
                (case_id,)
            ).fetchone()

            conn.execute(
                """
                UPDATE cases
                SET is_deleted = 0,
                    deleted_at = NULL,
                    updated_at = CURRENT_TIMESTAMP
                WHERE id = ?
                """,
                (case_id,)
            )

            if recycle_record:

                conn.execute(
                    """
                    UPDATE recycle_bin
                    SET is_restored = 1,
                        restored_at = CURRENT_TIMESTAMP
                    WHERE id = ?
                    """,
                    (recycle_record["id"],)
                )

    return get_case(case_id)


# ============================================================
# 11. GET DELETED CASES
# ============================================================

def get_deleted_cases(
    limit=100,
    offset=0
):
    _validate_pagination(limit, offset)

    with database_connection() as conn:

        rows = conn.execute(
            """
            SELECT *
            FROM cases
            WHERE is_deleted = 1
            ORDER BY deleted_at DESC, id DESC
            LIMIT ? OFFSET ?
            """,
            (limit, offset)
        ).fetchall()

    return [
        _case_dict(row)
        for row in rows
    ]


# ============================================================
# 12. ADD FAVORITE
# ============================================================

def add_favorite(
    case_id,
    user_id
):
    _validate_id(case_id, "Case ID")
    _validate_id(user_id, "User ID")

    with database_connection() as conn:
        with transaction(conn):

            case = conn.execute(
                """
                SELECT id
                FROM cases
                WHERE id = ?
                  AND is_deleted = 0
                """,
                (case_id,)
            ).fetchone()

            if not case:
                raise ValueError(
                    "دوسیه ونه موندل شوه."
                )

            conn.execute(
                """
                INSERT INTO favorites (
                    user_id,
                    case_id
                )
                VALUES (?, ?)
                ON CONFLICT(user_id, case_id)
                DO NOTHING
                """,
                (user_id, case_id)
            )

            # is_favorite is an aggregate indicator:
            # 1 = at least one user has favorited the case.

            conn.execute(
                """
                UPDATE cases
                SET is_favorite = 1
                WHERE id = ?
                """,
                (case_id,)
            )

    return True


# ============================================================
# 13. REMOVE FAVORITE
# ============================================================

def remove_favorite(
    case_id,
    user_id
):
    _validate_id(case_id, "Case ID")
    _validate_id(user_id, "User ID")

    with database_connection() as conn:
        with transaction(conn):

            conn.execute(
                """
                DELETE FROM favorites
                WHERE case_id = ?
                  AND user_id = ?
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

            conn.execute(
                """
                UPDATE cases
                SET is_favorite = ?
                WHERE id = ?
                """,
                (
                    1 if remaining > 0 else 0,
                    case_id
                )
            )

    return True


# ============================================================
# 14. GET USER FAVORITE CASES
# ============================================================

def get_favorite_cases(
    user_id,
    limit=100,
    offset=0
):
    _validate_id(user_id, "User ID")
    _validate_pagination(limit, offset)

    with database_connection() as conn:

        rows = conn.execute(
            """
            SELECT c.*
            FROM cases AS c
            INNER JOIN favorites AS f
                ON f.case_id = c.id
            WHERE f.user_id = ?
              AND c.is_deleted = 0
            ORDER BY f.created_at DESC, f.id DESC
            LIMIT ? OFFSET ?
            """,
            (user_id, limit, offset)
        ).fetchall()

    return [
        _case_dict(row)
        for row in rows
    ]


# ============================================================
# 15. COUNT CASES
# ============================================================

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


# ============================================================
# 16. CASE STATISTICS
# ============================================================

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

        summary = conn.execute(
            """
            SELECT
                COUNT(*) AS total,
                COALESCE(
                    SUM(
                        CASE
                            WHEN is_closed = 1 THEN 1
                            ELSE 0
                        END
                    ),
                    0
                ) AS closed
            FROM cases
            WHERE is_deleted = 0
            """
        ).fetchone()

    total = summary["total"]
    closed = summary["closed"]
    by_status = {
        row["procedural_status"]: row["total"]
        for row in rows
    }

    ret
