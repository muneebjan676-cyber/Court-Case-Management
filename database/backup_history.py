
"""
د محکمې د دوسیو مدیریت
Backup History Management Module

مسوولیتونه:
- د Backup ثبتول
- د Backup معلومات ترلاسه کول
- د Backup لټون
- د Backup تاریخچه
- د Backup شمېرل
- د Backup ډول له مخې فلټر کول
- د Backup ثبت حذف کول

یادونه:
دا ماډیول د backup_history موجود جدول کاروي.
نوی جدول نه جوړوي او Schema نه بدلوي.
دا ماډیول یوازې د Backup تاریخچه اداره کوي؛
د Backup فایل جوړول او بېرته Restore کول جلا عملیات دي.
"""

from database.connection import database_connection, transaction


DEFAULT_LIMIT = 50
MAX_LIMIT = 500


# ============================================================
# 1. VALIDATION
# ============================================================

def _validate_positive_id(value, field_name="id"):
    if isinstance(value, bool) or not isinstance(value, int) or value <= 0:
        raise ValueError(f"{field_name} باید مثبت عدد وي.")

    return value


def _validate_limit(limit):
    if isinstance(limit, bool) or not isinstance(limit, int):
        raise ValueError("limit باید عدد صحیح وي.")

    if limit < 1 or limit > MAX_LIMIT:
        raise ValueError(
            f"limit باید د 1 او {MAX_LIMIT} ترمنځ وي."
        )

    return limit


def _validate_offset(offset):
    if isinstance(offset, bool) or not isinstance(offset, int):
        raise ValueError("offset باید عدد صحیح وي.")

    if offset < 0:
        raise ValueError("offset منفي کېدای نه شي.")

    return offset


def _validate_required_text(value, field_name):
    if not isinstance(value, str) or not value.strip():
        raise ValueError(f"{field_name} اړین دی.")

    return value.strip()


def _validate_optional_text(value):
    if value is None:
        return None

    if not isinstance(value, str):
        return str(value)

    return value.strip() or None


def _validate_file_size(file_size):
    if file_size is None:
        return None

    if isinstance(file_size, bool) or not isinstance(file_size, int):
        raise ValueError("file_size باید عدد صحیح وي.")

    if file_size < 0:
        raise ValueError("file_size منفي کېدای نه شي.")

    return file_size


# ============================================================
# 2. ROW CONVERSION
# ============================================================

def _row_to_dict(row):
    return dict(row) if row else None


# ============================================================
# 3. ADD BACKUP HISTORY
# ============================================================

def add_backup_history(
    backup_name,
    backup_path,
    backup_type,
    file_size=None,
    file_hash=None,
    created_by=None,
    notes=None,
    backup_date=None
):
    """
    د جوړ شوي Backup معلومات ثبتوي.

    backup_name:
        د Backup نوم.

    backup_path:
        د Backup فایل بشپړ مسیر.

    backup_type:
        د Backup ډول؛ لکه manual یا automatic.

    file_size:
        د فایل اندازه په bytes کې.

    file_hash:
        د فایل د بشپړتیا د ارزونې Hash.

    created_by:
        د جوړوونکي کاروونکي ID.
    """

    backup_name = _validate_required_text(
        backup_name,
        "backup_name"
    )

    backup_path = _validate_required_text(
        backup_path,
        "backup_path"
    )

    backup_type = _validate_required_text(
        backup_type,
        "backup_type"
    )

    file_size = _validate_file_size(file_size)
    file_hash = _validate_optional_text(file_hash)
    notes = _validate_optional_text(notes)

    if created_by is not None:
        created_by = _validate_positive_id(
            created_by,
            "created_by"
        )

    if backup_date is not None:
        backup_date = _validate_required_text(
            backup_date,
            "backup_date"
        )

    with database_connection() as conn:
        with transaction(conn):
            cursor = conn.execute(
                """
                INSERT INTO backup_history (
                    backup_name,
                    backup_path,
                    backup_type,
                    file_size,
                    file_hash,
                    backup_date,
                    created_by,
                    notes
                )
                VALUES (
                    ?, ?, ?, ?, ?,
                    COALESCE(?, CURRENT_TIMESTAMP),
                    ?, ?
                )
                """,
                (
                    backup_name,
                    backup_path,
                    backup_type,
                    file_size,
                    file_hash,
                    backup_date,
                    created_by,
                    notes
                )
            )

            return cursor.lastrowid


# ============================================================
# 4. GET BACKUP BY ID
# ============================================================

def get_backup_by_id(backup_id):
    backup_id = _validate_positive_id(
        backup_id,
        "backup_id"
    )

    with database_connection() as conn:
        row = conn.execute(
            """
            SELECT *
            FROM backup_history
            WHERE id = ?
            """,
            (backup_id,)
        ).fetchone()

    return _row_to_dict(row)


# ============================================================
# 5. GET BACKUP BY NAME
# ============================================================

def get_backup_by_name(backup_name):
    backup_name = _validate_required_text(
        backup_name,
        "backup_name"
    )

    with database_connection() as conn:
        row = conn.execute(
            """
            SELECT *
            FROM backup_history
            WHERE backup_name = ?
            ORDER BY backup_date DESC, id DESC
            LIMIT 1
            """,
            (backup_name,)
        ).fetchone()

    return _row_to_dict(row)


# ============================================================
# 6. SEARCH BACKUPS
# ============================================================

def search_backups(
    backup_name=None,
    backup_type=None,
    created_by=None,
    date_from=None,
    date_to=None,
    limit=DEFAULT_LIMIT,
    offset=0
):
    limit = _validate_limit(limit)
    offset = _validate_offset(offset)

    conditions = []
    params = []

    if backup_name is not None:
        backup_name = _validate_required_text(
            backup_name,
            "backup_name"
        )

        conditions.append("backup_name LIKE ?")
        params.append(f"%{backup_name}%")

    if backup_type is not None:
        backup_type = _validate_required_text(
            backup_type,
            "backup_type"
        )

        conditions.append("backup_type = ?")
        params.append(backup_type)

    if created_by is not None:
        created_by = _validate_positive_id(
            created_by,
            "created_by"
        )

        conditions.append("created_by = ?")
        params.append(created_by)

    if date_from is not None:
        date_from = _validate_required_text(
            date_from,
            "date_from"
        )

        conditions.append("date(backup_date) >= date(?)")
        params.append(date_from)

    if date_to is not None:
        date_to = _validate_required_text(
            date_to,
            "date_to"
        )

        conditions.append("date(backup_date) <= date(?)")
        params.append(date_to)

    where_clause = ""

    if conditions:
        where_clause = "WHERE " + " AND ".join(conditions)

    sql = f"""
        SELECT *
        FROM backup_history
        {where_clause}
        ORDER BY backup_date DESC, id DESC
        LIMIT ? OFFSET ?
    """

    params.extend([limit, offset])

    with database_connection() as conn:
        rows = conn.execute(sql, params).fetchall()

    return [dict(row) for row in rows]


# ============================================================
# 7. GET RECENT BACKUPS
# ============================================================

def get_recent_backups(limit=10):
    limit = _validate_limit(limit)

    with database_connection() as conn:
        rows = conn.execute(
            """
            SELECT *
            FROM backup_history
            ORDER BY backup_date DESC, id DESC
            LIMIT ?
            """,
            (limit,)
        ).fetchall()

    return [dict(row) for row in rows]


# ============================================================
# 8. GET BACKUP HISTORY
# ============================================================

def get_backup_history(backup_type=None):
    if backup_type is not None:
        backup_type = _validate_required_text(
            backup_type,
            "backup_type"
        )

    with database_connection() as conn:
        if backup_type is None:
            rows = conn.execute(
                """
                SELECT *
                FROM backup_history
                ORDER BY backup_date DESC, id DESC
                """
            ).fetchall()
        else:
            rows = conn.execute(
                """
                SELECT *
                FROM backup_history
                WHERE backup_type = ?
                ORDER BY backup_date DESC, id DESC
                """,
                (backup_type,)
            ).fetchall()

    return [dict(row) for row in rows]


# ============================================================
# 9. DELETE BACKUP HISTORY RECORD
# ============================================================

def delete_backup_history(backup_id):
    """
    یوازې د Backup تاریخچه ثبت حذفوي.
    د Backup اصلي فایل نه حذفوي.
    """

    backup_id = _validate_positive_id(
        backup_id,
        "backup_id"
    )

    with database_connection() as conn:
        with transaction(conn):
            cursor = conn.execute(
                """
                DELETE FROM backup_history
                WHERE id = ?
                """,
                (backup_id,)
            )

            return cursor.rowcount > 0


# ============================================================
# 10. COUNT BACKUPS
# ============================================================

def count_backups(backup_type=None):
    with database_connection() as conn:
        if backup_type is None:
            row = conn.execute(
                """
                SELECT COUNT(*) AS total
                FROM backup_history
                """
            ).fetchone()
        else:
            backup_type = _validate_required_text(
                backup_type,
                "backup_type"
            )

            row = conn.execute(
                """
                SELECT COUNT(*) AS total
                FROM backup_history
                WHERE backup_type = ?
                """,
                (backup_type,)
            ).fetchone()

    return row["total"] or 0


# ============================================================
# 11. GET BACKUP STATISTICS
# ============================================================

def get_backup_statistics():
    with database_connection() as conn:
        total_row = conn.execute(
            """
            SELECT
                COUNT(*) AS total_backups,
                COALESCE(SUM(file_size), 0) AS total_size,
                MAX(backup_date) AS last_backup_date
            FROM backup_history
            """
        ).fetchone()

        type_rows = conn.execute(
            """
            SELECT
                backup_type,
                COUNT(*) AS total
            FROM backup_history
            GROUP BY backup_type
            ORDER BY backup_type
            """
        ).fetchall()

    return {
        "total_backups": total_row["total_backups"] or 0,
        "total_size": total_row["total_size"] or 0,
        "last_backup_date": total_row["last_backup_date"],
        "by_type": {
            row["backup_type"]: row["total"]
            for row in type_rows
        }
    }


# ============================================================
# 12. CHECK BACKUP EXISTS
# ============================================================

def backup_exists(backup_path):
    backup_path = _validate_required_text(
        backup_path,
        "backup_path"
    )

    with database_connection() as conn:
        row = conn.execute(
            """
            SELECT 1
            FROM backup_history
            WHERE backup_path = ?
            LIMIT 1
            """,
            (backup_path,)
        ).fetchone()

    return row is not None
    
