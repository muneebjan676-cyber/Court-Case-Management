
"""
د محکمې د دوسیو مدیریت
Settings Management Module

مسوولیتونه:
- د سیستم تنظیماتو ثبتول
- د تنظیماتو ارزښت بدلول
- د یوې امستنې ترلاسه کول
- د ټولو تنظیماتو ترلاسه کول
- د امستنې حذف کول
- د امستنې موجودیت معلومول

یادونه:
دا ماډیول د settings موجود جدول کاروي.
نوی جدول نه جوړوي او Schema نه بدلوي.
"""

from database.connection import database_connection, transaction


# ============================================================
# 1. VALIDATION
# ============================================================

def _validate_key(setting_key):
    if not isinstance(setting_key, str) or not setting_key.strip():
        raise ValueError("setting_key اړین دی.")

    return setting_key.strip()


def _validate_value(setting_value):
    if setting_value is None:
        return None

    if not isinstance(setting_value, str):
        return str(setting_value)

    return setting_value


def _validate_description(description):
    if description is None:
        return None

    if not isinstance(description, str):
        return str(description)

    return description.strip() or None


# ============================================================
# 2. ADD SETTING
# ============================================================

def add_setting(setting_key, setting_value, description=None):
    """
    نوی تنظیم ثبتوي.

    که setting_key مخکې موجود وي، خطا ورکوي.
    """

    setting_key = _validate_key(setting_key)
    setting_value = _validate_value(setting_value)
    description = _validate_description(description)

    with database_connection() as conn:
        with transaction(conn):
            cursor = conn.execute(
                """
                INSERT INTO settings (
                    setting_key,
                    setting_value,
                    description,
                    updated_at
                )
                VALUES (?, ?, ?, CURRENT_TIMESTAMP)
                """,
                (
                    setting_key,
                    setting_value,
                    description
                )
            )

            return cursor.lastrowid


# ============================================================
# 3. SET OR UPDATE SETTING
# ============================================================

def set_setting(setting_key, setting_value, description=None):
    """
    که تنظیم موجود وي، ارزښت یې بدلوي.
    که موجود نه وي، نوی تنظیم جوړوي.
    """

    setting_key = _validate_key(setting_key)
    setting_value = _validate_value(setting_value)
    description = _validate_description(description)

    with database_connection() as conn:
        with transaction(conn):
            conn.execute(
                """
                INSERT INTO settings (
                    setting_key,
                    setting_value,
                    description,
                    updated_at
                )
                VALUES (?, ?, ?, CURRENT_TIMESTAMP)

                ON CONFLICT(setting_key)
                DO UPDATE SET
                    setting_value = excluded.setting_value,
                    description = COALESCE(
                        excluded.description,
                        settings.description
                    ),
                    updated_at = CURRENT_TIMESTAMP
                """,
                (
                    setting_key,
                    setting_value,
                    description
                )
            )

            row = conn.execute(
                """
                SELECT *
                FROM settings
                WHERE setting_key = ?
                """,
                (setting_key,)
            ).fetchone()

    return dict(row)


# ============================================================
# 4. GET SETTING BY KEY
# ============================================================

def get_setting(setting_key, default=None):
    setting_key = _validate_key(setting_key)

    with database_connection() as conn:
        row = conn.execute(
            """
            SELECT setting_value
            FROM settings
            WHERE setting_key = ?
            """,
            (setting_key,)
        ).fetchone()

    if row is None:
        return default

    return row["setting_value"]


# ============================================================
# 5. GET SETTING DETAILS
# ============================================================

def get_setting_details(setting_key):
    setting_key = _validate_key(setting_key)

    with database_connection() as conn:
        row = conn.execute(
            """
            SELECT *
            FROM settings
            WHERE setting_key = ?
            """,
            (setting_key,)
        ).fetchone()

    return dict(row) if row else None


# ============================================================
# 6. GET ALL SETTINGS
# ============================================================

def get_all_settings():
    with database_connection() as conn:
        rows = conn.execute(
            """
            SELECT *
            FROM settings
            ORDER BY setting_key ASC
            """
        ).fetchall()

    return [dict(row) for row in rows]


# ============================================================
# 7. GET SETTINGS AS DICTIONARY
# ============================================================

def get_settings_dict():
    with database_connection() as conn:
        rows = conn.execute(
            """
            SELECT setting_key, setting_value
            FROM settings
            ORDER BY setting_key ASC
            """
        ).fetchall()

    return {
        row["setting_key"]: row["setting_value"]
        for row in rows
    }


# ============================================================
# 8. UPDATE SETTING
# ============================================================

def update_setting(
    setting_key,
    setting_value,
    description=None
):
    """
    یوازې موجود تنظیم بدلوي.
    که موجود نه وي، False بېرته ورکوي.
    """

    setting_key = _validate_key(setting_key)
    setting_value = _validate_value(setting_value)
    description = _validate_description(description)

    with database_connection() as conn:
        with transaction(conn):
            row = conn.execute(
                """
                SELECT id
                FROM settings
                WHERE setting_key = ?
                """,
                (setting_key,)
            ).fetchone()

            if row is None:
                return False

            if description is None:
                conn.execute(
                    """
                    UPDATE settings
                    SET setting_value = ?,
                        updated_at = CURRENT_TIMESTAMP
                    WHERE setting_key = ?
                    """,
                    (
                        setting_value,
                        setting_key
                    )
                )
            else:
                conn.execute(
                    """
                    UPDATE settings
                    SET setting_value = ?,
                        description = ?,
                        updated_at = CURRENT_TIMESTAMP
                    WHERE setting_key = ?
                    """,
                    (
                        setting_value,
                        description,
                        setting_key
                    )
                )

            return True


# ============================================================
# 9. DELETE SETTING
# ============================================================

def delete_setting(setting_key):
    setting_key = _validate_key(setting_key)

    with database_connection() as conn:
        with transaction(conn):
            cursor = conn.execute(
                """
                DELETE FROM settings
                WHERE setting_key = ?
                """,
                (setting_key,)
            )

            return cursor.rowcount > 0


# ============================================================
# 10. CHECK SETTING EXISTS
# ============================================================

def setting_exists(setting_key):
    setting_key = _validate_key(setting_key)

    with database_connection() as conn:
        row = conn.execute(
            """
            SELECT 1
            FROM settings
            WHERE setting_key = ?
            LIMIT 1
            """,
            (setting_key,)
        ).fetchone()

    return row is not None


# ============================================================
# 11. COUNT SETTINGS
# ============================================================

def count_settings():
    with database_connection() as conn:
        row = conn.execute(
            """
            SELECT COUNT(*) AS total
            FROM settings
            """
        ).fetchone()

    return row["total"] or 0


# ============================================================
# 12. GET SETTINGS BY KEY PREFIX
# ============================================================

def get_settings_by_prefix(prefix):
    if not isinstance(prefix, str) or not prefix:
        raise ValueError("prefix اړین دی.")

    with database_connection() as conn:
        rows = conn.execute(
            """
            SELECT *
            FROM settings
            WHERE setting_key LIKE ? ESCAPE '\\'
            ORDER BY setting_key ASC
            """,
            (
                prefix.replace("\\", "\\\\")
                      .replace("%", "\\%")
                      .replace("_", "\\_") + "%",
            )
        ).fetchall()

    return [dict(row) for row in rows]
    
