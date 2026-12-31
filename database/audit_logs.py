
"""
د محکمې د دوسیو مدیریت
Audit Logs Management Module

مسوولیتونه:
- د کاروونکو د فعالیتونو ثبت
- د معلوماتو د پخوانیو او نویو ارزښتونو ساتل
- د دوسیو او نورو ریکارډونو د فعالیتونو تاریخچه
- د کاروونکو د فعالیتونو لټون
- د نېټې او عمل له مخې فلټر کول
- د وروستیو فعالیتونو ترلاسه کول
- د فعالیتونو شمېر او احصائیه

یادونه:
- د موجود audit_logs جدول څخه استفاده کوي.
- نوی جدول یا کالم نه جوړوي.
- د فعالیتونو د عادي حذف او بدلولو API نه لري.
"""

import json
from datetime import date, datetime
from decimal import Decimal
from typing import Any, Optional

from database.connection import database_connection, transaction


# ============================================================
# CONSTANTS
# ============================================================

DEFAULT_LIMIT = 50
MAX_LIMIT = 500

SENSITIVE_KEYS = {
    "password",
    "password_hash",
    "current_password",
    "new_password",
    "confirm_password",
    "pin",
    "otp",
    "token",
    "access_token",
    "refresh_token",
    "secret",
    "secret_key",
    "api_key",
}


# ============================================================
# VALIDATION AND HELPERS
# ============================================================

def _validate_positive_id(value, field_name):
    """د ID مثبتوالی تاییدوي."""

    if value is None:
        return

    if isinstance(value, bool):
        raise ValueError(f"{field_name} باید مثبت عدد وي.")

    try:
        number = int(value)
    except (TypeError, ValueError):
        raise ValueError(f"{field_name} باید صحیح عدد وي.")

    if number <= 0:
        raise ValueError(f"{field_name} باید له صفر څخه لوی وي.")


def _validate_limit(limit):
    """د ترلاسه کېدونکو ریکارډونو شمېر محدودوي."""

    if isinstance(limit, bool):
        raise ValueError("Limit باید صحیح عدد وي.")

    try:
        limit = int(limit)
    except (TypeError, ValueError):
        raise ValueError("Limit باید صحیح عدد وي.")

    if not 1 <= limit <= MAX_LIMIT:
        raise ValueError(
            f"Limit باید د 1 او {MAX_LIMIT} ترمنځ وي."
        )

    return limit


def _validate_offset(offset):
    """د Pagination Offset تاییدوي."""

    if isinstance(offset, bool):
        raise ValueError("Offset باید صحیح عدد وي.")

    try:
        offset = int(offset)
    except (TypeError, ValueError):
        raise ValueError("Offset باید صحیح عدد وي.")

    if offset < 0:
        raise ValueError("Offset منفي کېدای نه شي.")

    return offset


def _normalize_text(value, field_name):
    """د متن اړین ارزښت تاییدوي."""

    if not isinstance(value, str):
        raise ValueError(f"{field_name} باید متن وي.")

    value = value.strip()

    if not value:
        raise ValueError(f"{field_name} تش کېدای نه شي.")

    return value


def _sanitize_data(value):
    """
    حساس معلومات د Audit Log له ذخیرې څخه پټوي.
    په ځانګړي ډول Password، PIN او Token.
    """

    if isinstance(value, dict):
        result = {}

        for key, item in value.items():
            key_text = str(key).strip().lower()

            if key_text in SENSITIVE_KEYS:
                result[str(key)] = "[REDACTED]"
            else:
                result[str(key)] = _sanitize_data(item)

        return result

    if isinstance(value, (list, tuple)):
        return [_sanitize_data(item) for item in value]

    return value


def _json_encode(value):
    """معلومات په خوندي JSON بڼه بدلوي."""

    if value is None:
        return None

    safe_value = _sanitize_data(value)

    return json.dumps(
        safe_value,
        ensure_ascii=False,
        default=str
    )


def _decode_json(value):
    """JSON بېرته Python معلوماتو ته اړوي."""

    if value is None:
        return None

    try:
        return json.loads(value)
    except (TypeError, ValueError, json.JSONDecodeError):
        return value


def _row_to_dict(row):
    """د SQLite Row په Dictionary بدلول."""

    if row is None:
        return None

    result = dict(row)

    result["old_values"] = _decode_json(
        result.get("old_values")
    )

    result["new_values"] = _decode_json(
        result.get("new_values")
    )

    return result


def _get_connection_context():
    """د ډیټابیس اتصال برابروي."""

    return database_connection()


# ============================================================
# 1. CREATE AUDIT LOG
# ============================================================

def log_action(
    user_id,
    entity_type,
    entity_id,
    action,
    old_values=None,
    new_values=None,
    description=None,
    connection=None
):
    """
    د کاروونکي فعالیت ثبتوي.

    Parameters:
        user_id:
            د کاروونکي ID.

        entity_type:
            د ریکارډ ډول، لکه:
            case, person, hearing, proceeding.

        entity_id:
            د اړوند ریکارډ ID.

        action:
            د ترسره شوي عمل نوم:
            create, update, delete, restore,
            login, logout, transfer, close.

        old_values:
            پخواني معلومات.

        new_values:
            نوي معلومات.

        description:
            د فعالیت تشریح.

        connection:
            اختیاري موجود SQLite Connection.

    Returns:
        د نوي Audit Log ID.
    """

    _validate_positive_id(user_id, "user_id")
    _validate_positive_id(entity_id, "entity_id")

    entity_type = _normalize_text(
        entity_type, "entity_type"
    )

    action = _normalize_text(action, "action")

    if description is not None:
        if not isinstance(description, str):
            raise ValueError("Description باید متن وي.")

        description = description.strip() or None

    old_json = _json_encode(old_values)
    new_json = _json_encode(new_values)

    query = """
        INSERT INTO audit_logs (
            user_id,
            entity_type,
            entity_id,
            action,
            old_values,
            new_values,
            description
        )
        VALUES (?, ?, ?, ?, ?, ?, ?)
    """

    params = (
        user_id,
        entity_type,
        entity_id,
        action,
        old_json,
        new_json,
        description
    )

    if connection is not None:
        with transaction(connection):
            cursor = connection.execute(query, params)
            return cursor.lastrowid

    with _get_connection_context() as conn:
        with transaction(conn):
            cursor = conn.execute(query, params)
            return cursor.lastrowid


# ============================================================
# 2. GET AUDIT LOG BY ID
# ============================================================

def get_audit_log_by_id(log_id):
    """د ځانګړي فعالیت معلومات ترلاسه کوي."""

    _validate_positive_id(log_id, "log_id")

    query = """
        SELECT
            id,
            user_id,
            entity_type,
            entity_id,
            action,
            old_values,
            new_values,
            description,
            action_date
        FROM audit_logs
        WHERE id = ?
    """

    with _get_connection_context() as conn:
        row = conn.execute(query, (log_id,)).fetchone()

        return _row_to_dict(row)


# ============================================================
# 3. SEARCH AUDIT LOGS
# ============================================================

def search_audit_logs(
    user_id=None,
    entity_type=None,
    entity_id=None,
    action=None,
    date_from=None,
    date_to=None,
    limit=DEFAULT_LIMIT,
    offset=0
):
    """
    د مختلفو شرایطو له مخې فعالیتونه لټوي.

    د لټون شرایط اختیاري دي.
    """

    _validate_positive_id(user_id, "user_id")
    _validate_positive_id(entity_id, "entity_id")

    limit = _validate_limit(limit)
    offset = _validate_offset(offset)

    conditions = []
    params = []

    if user_id is not None:
        conditions.append("user_id = ?")
        params.append(user_id)

    if entity_type is not None:
        conditions.append("entity_type = ?")
        params.append(
            _normalize_text(entity_type, "entity_type")
        )

    if entity_id is not None:
        conditions.append("entity_id = ?")
        params.append(entity_id)

    if action is not None:
        conditions.append("action = ?")
        params.append(
            _normalize_text(action, "action")
        )

    if date_from is not None:
        if not isinstance(date_from, (str, date, datetime)):
            raise ValueError("date_from ناسم دی.")

        conditions.append("action_date >= ?")
        params.append(str(date_from))

    if date_to is not None:
        if not isinstance(date_to, (str, date, datetime)):
            raise ValueError("date_to ناسم دی.")

        conditions.append("action_date <= ?")
        params.append(str(date_to))

    where_clause = ""

    if conditions:
        where_clause = "WHERE " + " AND ".join(conditions)

    query = f"""
        SELECT
            id,
            user_id,
            entity_type,
            entity_id,
            action,
            old_values,
            new_values,
            description,
            action_date
        FROM audit_logs
        {where_clause}
        ORDER BY action_date DESC, id DESC
        LIMIT ? OFFSET ?
    """

    params.extend([limit, offset])

    with _get_connection_context() as conn:
        rows = conn.execute(query, params).fetchall()

        return [_row_to_dict(row) for row in rows]


# ============================================================
# 4. GET ENTITY HISTORY
# ============================================================

def get_entity_history(
    entity_type,
    entity_id,
    limit=DEFAULT_LIMIT,
    offset=0
):
    """
    د یوه ځانګړي ریکارډ بشپړه فعالیتي تاریخچه
    د Pagination په مرسته ترلاسه کوي.
    """

    return search_audit_logs(
        entity_type=entity_type,
        entity_id=entity_id,
        limit=limit,
        offset=offset
    )


# ============================================================
# 5. GET CASE HISTORY
# ============================================================

def get_case_history(
    case_id,
    limit=DEFAULT_LIMIT,
    offset=0
):
    """د یوې دوسیې د فعالیتونو تاریخچه."""

    return get_entity_history(
        entity_type="case",
        entity_id=case_id,
        limit=limit,
        offset=offset
    )


# ============================================================
# 6. GET USER HISTORY
# ============================================================

def get_user_history(
    user_id,
    limit=DEFAULT_LIMIT,
    offset=0
):
    """د یوه کاروونکي ټول ثبت شوي فعالیتونه."""

    return search_audit_logs(
        user_id=user_id,
        limit=limit,
        offset=offset
    )


# ============================================================
# 7. GET RECENT ACTIVITIES
# ============================================================

def get_recent_activities(limit=20):
    """وروستي فعالیتونه ترلاسه کوي."""

    limit = _validate_limit(limit)

    query = """
        SELECT
            id,
            user_id,
            entity_type,
            entity_id,
            action,
            old_values,
            new_values,
            description,
            action_date
        FROM audit_logs
        ORDER BY action_date DESC, id DESC
        LIMIT ?
    """

    with _get_connection_context() as conn:
        rows = conn.execute(query, (limit,)).fetchall()

        return [_row_to_dict(row) for row in rows]


# ============================================================
# 8. COUNT AUDIT LOGS
# ============================================================

def count_audit_logs(
    user_id=None,
    entity_type=None,
    entity_id=None,
    action=None,
    date_from=None,
    date_to=None
):
    """د ټاکلو شرایطو مطابق د فعالیتونو شمېر."""

    _validate_positive_id(user_id, "user_id")
    _validate_positive_id(entity_id, "entity_id")

    conditions = []
    params = []

    if user_id is not None:
        conditions.append("user_id = ?")
        params.append(user_id)

    if entity_type is not None:
        conditions.append("entity_type = ?")
        params.append(
            _normalize_text(entity_type, "entity_type")
        )

    if entity_id is not None:
        conditions.append("entity_id = ?")
        params.append(entity_id)

    if action is not None:
        conditions.append("action = ?")
        params.append(
            _normalize_text(action, "action")
        )

    if date_from is not None:
        conditions.append("action_date >= ?")
        params.append(str(date_from))

    if date_to is not None:
        conditions.append("action_date <= ?")
        params.append(str(date_to))

    where_clause = ""

    if conditions:
        where_clause = "WHERE " + " AND ".join(conditions)

    query = f"""
        SELECT COUNT(*)
        FROM audit_logs
        {where_clause}
    """

    with _get_connection_context() as conn:
        row = conn.execute(query, params).fetchone()

        return row[0]


# ============================================================
# 9. USER ACTIVITY SUMMARY
# ============================================================

def get_user_activity_summary(
    date_from=None,
    date_to=None
):
    """
    د کاروونکو د فعالیتونو احصائیه.

    د هر کاروونکي نوم، ID او د فعالیتونو شمېر.
    """

    conditions = []
    params = []

    if date_from is not None:
        conditions.append("a.action_date >= ?")
        params.append(str(date_from))

    if date_to is not None:
        conditions.append("a.action_date <= ?")
        params.append(str(date_to))

    where_clause = ""

    if conditions:
        where_clause = "WHERE " + " AND ".join(conditions)

    query = f"""
        SELECT
            a.user_id,
            u.username,
            u.full_name,
            COUNT(a.id) AS total_activities
        FROM audit_logs AS a
        LEFT JOIN users AS u
            ON u.id = a.user_id
        {where_clause}
        GROUP BY
            a.user_id,
            u.username,
            u.full_name
        ORDER BY total_activities DESC
    """

    with _get_connection_context() as conn:
        rows = conn.execute(query, params).fetchall()

        return [dict(row) for row in rows]


# ============================================================
# 10. ACTION SUMMARY
# ============================================================

def get_action_summary(
    entity_type=None,
    date_from=None,
    date_to=None
):
    """د مختلفو عملونو شمېر ترلاسه کوي."""

    conditions = []
    params = []

    if entity_type is not None:
        conditions.append("entity_type = ?")
        params.append(
            _normalize_text(entity_type, "entity_type")
        )

    if date_from is not None:
        conditions.append("action_date >= ?")
        params.append(str(date_from))

    if date_to is not None:
        conditions.append("action_date <= ?")
        params.append(str(date_to))

    where_clause = ""

    if conditions:
        where_clause = "WHERE " + " AND ".join(conditions)

    query = f"""
        SELECT
            action,
            COUNT(*) AS total
        FROM audit_logs
        {where_clause}
        GROUP BY action
        ORDER BY total DESC
    """

    with _get_connection_context() as conn:
        rows = conn.execute(query, params).fetchall()

        return [dict(row) for row in rows]


# ============================================================
# 11. ENTITY TYPE SUMMARY
# ============================================================

def get_entity_type_summary():
    """د هرې برخې د ثبت شویو فعالیتونو شمېر."""

    query = """
        SELECT
            entity_type,
            COUNT(*) AS total
        FROM audit_logs
        GROUP BY entity_type
        ORDER BY total DESC
    """

    with _get_connection_context() as conn:
        rows = conn.execute(query).fetchall()

        return [dict(row) for row in rows]


# ============================================================
# 12. CHECK AUDIT LOG EXISTS
# ============================================================

def audit_log_exists(log_id):
    """ګوري چې ځانګړی فعالیت موجود دی که نه."""

    _validate_positive_id(log_id, "log_id")

    query = """
        SELECT 1
        FROM audit_logs
        WHERE id = ?
        LIMIT 1
    """

    with _get_connection_context() as conn:
        row = conn.execute(query, (log_id,)).fetchone()

        return row is not None


# ============================================================
# END OF AUDIT LOGS MODULE
# ============================================================
