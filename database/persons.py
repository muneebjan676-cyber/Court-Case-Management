
"""
د محکمې د دوسیو مدیریت
Persons Management Module

Responsibilities:
- Register persons
- Update person information
- Search persons
- Retrieve person information
- List deleted persons
- Restore deleted persons
- Soft delete instead of permanent deletion
- Validate input data
"""

from database.connection import (
    database_connection,
    transaction
)


# ============================================================
# 1. VALIDATION HELPERS
# ============================================================

def _person_dict(row):
    """Convert SQLite row to dictionary."""
    return dict(row) if row is not None else None


def _validate_person(full_name):
    """Validate the person's full name."""

    if not isinstance(full_name, str) or not full_name.strip():
        raise ValueError("د شخص بشپړ نوم اړین دی.")

    if len(full_name.strip()) > 200:
        raise ValueError(
            "د شخص نوم له ۲۰۰ تورو زیات نه شي کېدای."
        )


def _clean_optional_text(value, field_name):
    """Validate and normalize optional text fields."""

    if value is None:
        return None

    if not isinstance(value, str):
        raise ValueError(
            f"{field_name} باید متني معلومات وي."
        )

    value = value.strip()

    return value if value else None


def _validate_person_id(person_id):
    """Validate person ID."""

    if (
        isinstance(person_id, bool)
        or not isinstance(person_id, int)
        or person_id <= 0
    ):
        raise ValueError("د شخص ID ناسم دی.")


def _validate_pagination(limit, offset):
    """Validate pagination parameters."""

    if (
        isinstance(limit, bool)
        or not isinstance(limit, int)
        or limit < 1
        or limit > 1000
    ):
        raise ValueError(
            "د پایلو شمېر باید د ۱ او ۱۰۰۰ ترمنځ وي."
        )

    if (
        isinstance(offset, bool)
        or not isinstance(offset, int)
        or offset < 0
    ):
        raise ValueError(
            "Offset باید صفر یا مثبت عدد وي."
        )


# ============================================================
# 2. CREATE PERSON
# ============================================================

def create_person(
    full_name,
    father_name=None,
    grandfather_name=None,
    national_id=None,
    phone=None,
    address=None,
    notes=None
):
    """Register a new person."""

    _validate_person(full_name)

    father_name = _clean_optional_text(
        father_name, "د پلار نوم"
    )

    grandfather_name = _clean_optional_text(
        grandfather_name, "د نیکه نوم"
    )

    national_id = _clean_optional_text(
        national_id, "تذکرې شمېره"
    )

    phone = _clean_optional_text(
        phone, "د اړیکې شمېره"
    )

    address = _clean_optional_text(
        address, "پته"
    )

    notes = _clean_optional_text(
        notes, "یادښتونه"
    )

    with database_connection() as conn:

        with transaction(conn):

            cursor = conn.execute(
                """
                INSERT INTO persons (
                    full_name,
                    father_name,
                    grandfather_name,
                    national_id,
                    phone,
                    address,
                    notes
                )
                VALUES (?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    full_name.strip(),
                    father_name,
                    grandfather_name,
                    national_id,
                    phone,
                    address,
                    notes
                )
            )

            person_id = cursor.lastrowid

    return get_person(person_id)


# ============================================================
# 3. GET PERSON
# ============================================================

def get_person(person_id):
    """Get an active person by ID."""

    _validate_person_id(person_id)

    with database_connection() as conn:

        row = conn.execute(
            """
            SELECT *
            FROM persons
            WHERE id = ?
              AND is_deleted = 0
            """,
            (person_id,)
        ).fetchone()

    return _person_dict(row)


# ============================================================
# 4. UPDATE PERSON
# ============================================================

def update_person(
    person_id,
    full_name,
    father_name=None,
    grandfather_name=None,
    national_id=None,
    phone=None,
    address=None,
    notes=None
):
    """Update person information."""

    _validate_person_id(person_id)
    _validate_person(full_name)

    father_name = _clean_optional_text(
        father_name, "د پلار نوم"
    )

    grandfather_name = _clean_optional_text(
        grandfather_name, "د نیکه نوم"
    )

    national_id = _clean_optional_text(
        national_id, "تذکرې شمېره"
    )

    phone = _clean_optional_text(
        phone, "د اړیکې شمېره"
    )

    address = _clean_optional_text(
        address, "پته"
    )

    notes = _clean_optional_text(
        notes, "یادښتونه"
    )

    with database_connection() as conn:

        with transaction(conn):

            cursor = conn.execute(
                """
                UPDATE persons
                SET
                    full_name = ?,
                    father_name = ?,
                    grandfather_name = ?,
                    national_id = ?,
                    phone = ?,
                    address = ?,
                    notes = ?,
                    updated_at = CURRENT_TIMESTAMP
                WHERE id = ?
                  AND is_deleted = 0
                """,
                (
                    full_name.strip(),
                    father_name,
                    grandfather_name,
                    national_id,
                    phone,
                    address,
                    notes,
                    person_id
                )
            )

            if cursor.rowcount == 0:
                raise ValueError("شخص ونه موندل شو.")

    return get_person(person_id)


# ============================================================
# 5. SEARCH PERSONS
# ============================================================

def search_persons(
    search_text,
    limit=100,
    offset=0
):
    """
    Search active persons by:
    - Full name
    - Father name
    - Grandfather name
    - National ID
    - Phone
    """

    _validate_pagination(limit, offset)

    if search_text is None:
        search_text = ""

    if not isinstance(search_text, str):
        raise ValueError("د لټون متن باید متني وي.")

    search_text = search_text.strip()

    if not search_text:
        return list_persons(
            limit=limit,
            offset=offset
        )

    pattern = f"%{search_text}%"

    with database_connection() as conn:

        rows = conn.execute(
            """
            SELECT *
            FROM persons
            WHERE is_deleted = 0
              AND (
                  full_name LIKE ?
                  OR father_name LIKE ?
                  OR grandfather_name LIKE ?
                  OR national_id LIKE ?
                  OR phone LIKE ?
              )
            ORDER BY full_name COLLATE NOCASE
            LIMIT ? OFFSET ?
            """,
            (
                pattern,
                pattern,
                pattern,
                pattern,
                pattern,
                limit,
                offset
            )
        ).fetchall()

    return [_person_dict(row) for row in rows]


# ============================================================
# 6. LIST PERSONS
# ============================================================

def list_persons(
    limit=100,
    offset=0
):
    """Get active persons with pagination."""

    _validate_pagination(limit, offset)

    with database_connection() as conn:

        rows = conn.execute(
            """
            SELECT *
            FROM persons
            WHERE is_deleted = 0
            ORDER BY id DESC
            LIMIT ? OFFSET ?
            """,
            (limit, offset)
        ).fetchall()

    return [_person_dict(row) for row in rows]


# ============================================================
# 7. COUNT ACTIVE PERSONS
# ============================================================

def count_persons():
    """Count all active persons."""

    with database_connection() as conn:

        row = conn.execute(
            """
            SELECT COUNT(*) AS total
            FROM persons
            WHERE is_deleted = 0
            """
        ).fetchone()

    return row["total"]


# ============================================================
# 8. SOFT DELETE PERSON
# ============================================================

def delete_person(person_id):
    """
    Soft delete a person.
    The database record is not permanently removed.
    """

    _validate_person_id(person_id)

    with database_connection() as conn:

        with transaction(conn):

            cursor = conn.execute(
                """
                UPDATE persons
                SET
                    is_deleted = 1,
                    deleted_at = CURRENT_TIMESTAMP,
                    updated_at = CURRENT_TIMESTAMP
                WHERE id = ?
                  AND is_deleted = 0
                """,
                (person_id,)
            )

            if cursor.rowcount == 0:
                raise ValueError("شخص ونه موندل شو.")

    return True


# ============================================================
# 9. GET DELETED PERSONS
# ============================================================

def get_deleted_persons(
    limit=100,
    offset=0
):
    """Get deleted persons with pagination."""

    _validate_pagination(limit, offset)

    with database_connection() as conn:

        rows = conn.execute(
            """
            SELECT *
            FROM persons
            WHERE is_deleted = 1
            ORDER BY deleted_at DESC, id DESC
            LIMIT ? OFFSET ?
            """,
            (limit, offset)
        ).fetchall()

    return [_person_dict(row) for row in rows]


# ============================================================
# 10. RESTORE PERSON
# ============================================================

def restore_person(person_id):
    """Restore a soft-deleted person."""

    _validate_person_id(person_id)

    with database_connection() as conn:

        with transaction(conn):

            cursor = conn.execute(
                """
                UPDATE persons
                SET
                    is_deleted = 0,
                    deleted_at = NULL,
                    updated_at = CURRENT_TIMESTAMP
                WHERE id = ?
                  AND is_deleted = 1
                """,
                (person_id,)
            )

            if cursor.rowcount == 0:
                raise ValueError(
                    "حذف شوی شخص ونه موندل شو."
                )

    return get_person(person_id)


# ============================================================
# 11. COUNT DELETED PERSONS
# ============================================================

def count_deleted_persons():
    """Count all soft-deleted persons."""

    with database_connection() as conn:

        row = conn.execute(
            """
            SELECT COUNT(*) AS total
            FROM persons
            WHERE is_deleted = 1
            """
        ).fetchone()

    return row["total"]


# ============================================================
# END OF PERSONS MANAGEMENT MODULE
# ============================================================
