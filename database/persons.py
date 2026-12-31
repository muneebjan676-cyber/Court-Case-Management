
"""
د محکمې د دوسیو مدیریت
Persons Management Module

مسوولیتونه:
- د اشخاصو ثبت
- د اشخاصو معلوماتو سمون
- د اشخاصو پلټنه
- د اشخاصو معلومات ترلاسه کول
- د حذف شوو اشخاصو کتنه
- د اشخاصو بېرته راګرځول
- د حذف پر ځای Soft Delete
"""

from database.connection import database_connection, transaction


def _person_dict(row):
    """Convert SQLite row to dictionary."""
    return dict(row) if row else None


def _validate_person(full_name):
    if not isinstance(full_name, str) or not full_name.strip():
        raise ValueError("د شخص بشپړ نوم اړین دی.")

    if len(full_name.strip()) > 200:
        raise ValueError("د شخص نوم له ۲۰۰ تورو زیات نه شي کېدای.")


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


def get_person(person_id):
    """Get a person by ID."""

    with database_connection() as conn:
        row = conn.execute(
            """
            SELECT *
            FROM persons
            WHERE id = ? AND is_deleted = 0
            """,
            (person_id,)
        ).fetchone()

    return _person_dict(row)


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

    _validate_person(full_name)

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
                WHERE id = ? AND is_deleted = 0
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


def search_persons(
    search_text,
    limit=100,
    offset=0
):
    """Search persons by name, father name, ID or phone."""

    search_text = (search_text or "").strip()

    if limit < 1 or limit > 1000:
        raise ValueError("د پایلو شمېر باید د ۱ او ۱۰۰۰ ترمنځ وي.")

    if offset < 0:
        raise ValueError("Offset منفي نه شي کېدای.")

    if not search_text:
        return list_persons(limit=limit, offset=offset)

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


def list_persons(limit=100, offset=0):
    """Get all active persons with pagination."""

    if limit < 1 or limit > 1000:
        raise ValueError("د پایلو شمېر باید د ۱ او ۱۰۰۰ ترمنځ وي.")

    if offset < 0:
        raise ValueError("Offset منفي نه شي کېدای.")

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


def count_persons():
    """Count active persons."""

    with database_connection() as conn:
        row = conn.execute(
            """
            SELECT COUNT(*) AS total
            FROM persons
            WHERE is_deleted = 0
            """
        ).fetchone()

    return row["total"]


def delete_person(person_id):
    """Soft delete a person."""

    with database_connection() as conn:
        with transaction(conn):
            cursor = conn.execute(
                """
                UPDATE persons
                SET
                    is_deleted = 1,
                    deleted_at = CURRENT_TIMESTAMP,
                    updated_at = CURRENT_TIMESTAMP
                WHERE id = ? AND is_deleted = 0
                """,
                (person_id,)
            )

            if cursor.rowcount == 0:
                raise ValueError("شخص ونه موندل شو.")

    return True


def get_deleted_persons(limit=100, offset=0):
    """Get deleted persons."""

    if limit < 1 or limit > 1000:
        raise ValueError("د پایلو شمېر باید د ۱ او ۱۰۰۰ ترمنځ وي.")

    if offset < 0:
        raise ValueError("Offset منفي نه شي کېدای.")

    with database_connection() as conn:
        rows = conn.execute(
            """
            SELECT *
            FROM persons
            WHERE is_deleted = 1
            ORDER BY deleted_at DESC
            LIMIT ? OFFSET ?
            """,
            (limit, offset)
        ).fetchall()

    return [_person_dict(row) for row in rows]


def restore_person(person_id):
    """Restore a soft-deleted person."""

    with database_connection() as conn:
        with transaction(conn):
            cursor = conn.execute(
                """
                UPDATE persons
                SET
                    is_deleted = 0,
                    deleted_at = NULL,
                    updated_at = CURRENT_TIMESTAMP
                WHERE id = ? AND is_deleted = 1
                """,
                (person_id,)
            )

            if cursor.rowcount == 0:
                raise ValueError("حذف شوی شخص ونه موندل شو.")

    return get_person(person_id)


def count_deleted_persons():
    """Count deleted persons."""

    with database_connection() as conn:
        row = conn.execute(
            """
            SELECT COUNT(*) AS total
            FROM persons
            WHERE is_deleted = 1
            """
        ).fetchone()

    return row["total"]
    
