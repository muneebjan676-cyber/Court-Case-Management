
"""
د محکمې د دوسیو مدیریت
Recycle Bin Management Module

مسوولیتونه:
- د حذف شویو معلوماتو ثبتول
- د حذف شویو معلوماتو لټون
- د حذف شویو معلوماتو ترلاسه کول
- د بېرته راګرځولو حالت ثبتول
- د حذف شویو معلوماتو د ثبتونو دایمي پاکول
- د Recycle Bin احصائیې

یادونه:
دا ماډیول د recycle_bin موجود جدول کاروي.
نوی جدول نه جوړوي او Schema نه بدلوي.
"""

import json
from datetime import date, datetime
from decimal import Decimal
from typing import Any, Optional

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


def _validate_entity_type(entity_type):
    if not isinstance(entity_type, str) or not entity_type.strip():
        raise ValueError("entity_type اړین دی.")

    return entity_type.strip()


# ============================================================
# 2. DATA CONVERSION
# ============================================================

def _json_default(value):
    if isinstance(value, (date, datetime)):
        return value.isoformat()

    if isinstance(value, Decimal):
        return str(value)

    if isinstance(value, bytes):
        return value.hex()

    raise TypeError(
        f"دا ډول معلومات JSON ته نه شي اړول کېدای: {type(value)}"
    )


def _encode_data(data):
    if isinstance(data, str):
        try:
            parsed = json.loads(data)
            return json.dumps(
                parsed,
                ensure_ascii=False,
                default=_json_default
            )
        except json.JSONDecodeError:
            return json.dumps(
                {"value": data},
                ensure_ascii=False
            )

    if not isinstance(data, dict):
        raise ValueError("original_data باید Dictionary وي.")

    return json.dumps(
        data,
        ensure_ascii=False,
        default=_json_default
    )


def _decode_data(data):
    if not data:
        return {}

    try:
        return json.loads(data)
    except (json.JSONDecodeError, TypeError):
        return {"value": data}


def _row_to_dict(row):
    if row is None:
        return None

    result = dict(row)
    result["original_data"] = _decode_data(
        result.get("original_data")
    )

    return result


# ============================================================
# 3. ADD TO RECYCLE BIN
# ============================================================

def add_to_recycle_bin(
    entity_type,
    entity_id,
    original_data,
    deleted_by=None,
    connection=None
):
    """
    د حذف شوي ریکارډ معلومات Recycle Bin ته ثبتوي.

    original_data:
        د حذف شوي ریکارډ بشپړ معلومات.

    deleted_by:
        د حذف کوونکي کاروونکي ID.
    """

    entity_type = _validate_entity_type(entity_type)
    entity_id = _validate_positive_id(entity_id, "entity_id")

    if not isinstance(original_data, (dict, str)):
        raise ValueError("original_data باید Dictionary یا JSON String وي.")

    if deleted_by is not None:
        deleted_by = _validate_positive_id(
            deleted_by,
            "deleted_by"
        )

    encoded_data = _encode_data(original_data)

    if connection is None:
        with database_connection() as conn:
            with transaction(conn):
                cursor = conn.execute(
                    """
                    INSERT INTO recycle_bin (
                        entity_type,
                        entity_id,
                        original_data,
                        deleted_by,
                        deleted_at,
                        is_restored
                    )
                    VALUES (?, ?, ?, ?, CURRENT_TIMESTAMP, 0)
                    """,
                    (
                        entity_type,
                        entity_id,
                        encoded_data,
                        deleted_by
                    )
                )

                return cursor.lastrowid

    with transaction(connection):
        cursor = connection.execute(
            """
            INSERT INTO recycle_bin (
                entity_type,
                entity_id,
                original_data,
                deleted_by,
                deleted_at,
                is_restored
            )
            VALUES (?, ?, ?, ?, CURRENT_TIMESTAMP, 0)
            """,
            (
                entity_type,
                entity_id,
                encoded_data,
                deleted_by
            )
        )

        return cursor.lastrowid


# ============================================================
# 4. GET ITEM BY ID
# ============================================================

def get_recycle_bin_item(item_id):
    item_id = _validate_positive_id(item_id, "item_id")

    with database_connection() as conn:
        row = conn.execute(
            """
            SELECT *
            FROM recycle_bin
            WHERE id = ?
            """,
            (item_id,)
        ).fetchone()

    return _row_to_dict(row)


# ============================================================
# 5. SEARCH RECYCLE BIN
# ============================================================

def search_recycle_bin(
    entity_type=None,
    entity_id=None,
    deleted_by=None,
    is_restored=None,
    date_from=None,
    date_to=None,
    limit=DEFAULT_LIMIT,
    offset=0
):
    limit = _validate_limit(limit)
    offset = _validate_offset(offset)

    conditions = []
    params = []

    if entity_type is not None:
        conditions.append("entity_type = ?")
        params.append(_validate_entity_type(entity_type))

    if entity_id is not None:
        conditions.append("entity_id = ?")
        params.append(
            _validate_positive_id(entity_id, "entity_id")
        )

    if deleted_by is not None:
        conditions.append("deleted_by = ?")
        params.append(
            _validate_positive_id(deleted_by, "deleted_by")
        )

    if is_restored is not None:
        if not isinstance(is_restored, bool):
            raise ValueError("is_restored باید True یا False وي.")

        conditions.append("is_restored = ?")
        params.append(1 if is_restored else 0)

    if date_from is not None:
        if not isinstance(date_from, str) or not date_from.strip():
            raise ValueError("date_from باید معتبر تاریخ وي.")

        conditions.append("date(deleted_at) >= date(?)")
        params.append(date_from.strip())

    if date_to is not None:
        if not isinstance(date_to, str) or not date_to.strip():
            raise ValueError("date_to باید معتبر تاریخ وي.")

        conditions.append("date(deleted_at) <= date(?)")
        params.append(date_to.strip())

    where_clause = ""

    if conditions:
        where_clause = "WHERE " + " AND ".join(conditions)

    sql = f"""
        SELECT *
        FROM recycle_bin
        {where_clause}
        ORDER BY deleted_at DESC, id DESC
        LIMIT ? OFFSET ?
    """

    params.extend([limit, offset])

    with database_connection() as conn:
        rows = conn.execute(sql, params).fetchall()

    return [_row_to_dict(row) for row in rows]


# ============================================================
# 6. GET ENTITY DELETION HISTORY
# ============================================================

def get_entity_recycle_history(entity_type, entity_id):
    entity_type = _validate_entity_type(entity_type)
    entity_id = _validate_positive_id(entity_id, "entity_id")

    with database_connection() as conn:
        rows = conn.execute(
            """
            SELECT *
            FROM recycle_bin
            WHERE entity_type = ?
              AND entity_id = ?
            ORDER BY deleted_at DESC, id DESC
            """,
            (entity_type, entity_id)
        ).fetchall()

    return [_row_to_dict(row) for row in rows]


# ============================================================
# 7. MARK AS RESTORED
# ============================================================

def mark_as_restored(item_id, connection=None):
    """
    د اصلي ریکارډ له بریالي بېرته ثبتولو وروسته
    د Recycle Bin ریکارډ د بېرته راګرځول شوي په توګه نښه کوي.
    """

    item_id = _validate_positive_id(item_id, "item_id")

    if connection is None:
        with database_connection() as conn:
            with transaction(conn):
                row = conn.execute(
                    """
                    SELECT id, is_restored
                    FROM recycle_bin
                    WHERE id = ?
                    """,
                    (item_id,)
                ).fetchone()

                if row is None:
                    raise ValueError("د Recycle Bin ریکارډ ونه موندل شو.")

                if row["is_restored"]:
                    raise ValueError("دا ریکارډ مخکې بېرته راګرځول شوی دی.")

                conn.execute(
                    """
                    UPDATE recycle_bin
                    SET is_restored = 1,
                        restored_at = CURRENT_TIMESTAMP
                    WHERE id = ?
                    """,
                    (item_id,)
                )

                return True

    with transaction(connection):
        row = connection.execute(
            """
            SELECT id, is_restored
            FROM recycle_bin
            WHERE id = ?
            """,
            (item_id,)
        ).fetchone()

        if row is None:
            raise ValueError("د Recycle Bin ریکارډ ونه موندل شو.")

        if row["is_restored"]:
            raise ValueError("دا ریکارډ مخکې بېرته راګرځول شوی دی.")

        connection.execute(
            """
            UPDATE recycle_bin
            SET is_restored = 1,
                restored_at = CURRENT_TIMESTAMP
            WHERE id = ?
            """,
            (item_id,)
        )

        return True


# ============================================================
# 8. PERMANENTLY DELETE RECYCLE BIN ITEM
# ============================================================

def permanently_delete_item(item_id, connection=None):
    """
    یوازې د Recycle Bin ثبت په دایمي ډول حذفوي.
    د اصلي جدول ریکارډ نه حذفوي.
    """

    item_id = _validate_positive_id(item_id, "item_id")

    if connection is None:
        with database_connection() as conn:
            with transaction(conn):
                cursor = conn.execute(
                    """
                    DELETE FROM recycle_bin
                    WHERE id = ?
                    """,
                    (item_id,)
                )

                return cursor.rowcount > 0

    with transaction(connection):
        cursor = connection.execute(
            """
            DELETE FROM recycle_bin
            WHERE id = ?
            """,
            (item_id,)
        )

        return cursor.rowcount > 0


# ============================================================
# 9. EMPTY RECYCLE BIN
# ============================================================

def empty_recycle_bin(restored_only=False, connection=None):
    """
    د Recycle Bin ثبتونه پاکوي.

    restored_only=True:
        یوازې بېرته راګرځول شوي ثبتونه پاکوي.

    restored_only=False:
        ټول ثبتونه پاکوي.
    """

    if not isinstance(restored_only, bool):
        raise ValueError("restored_only باید True یا False وي.")

    condition = "WHERE is_restored = 1" if restored_only else ""

    sql = f"""
        DELETE FROM recycle_bin
        {condition}
    """

    if connection is None:
        with database_connection() as conn:
            with transaction(conn):
                cursor = conn.execute(sql)
                return cursor.rowcount

    with transaction(connection):
        cursor = connection.execute(sql)
        return cursor.rowcount


# ============================================================
# 10. RECYCLE BIN STATISTICS
# ============================================================

def get_recycle_bin_statistics():
    with database_connection() as conn:
        row = conn.execute(
            """
            SELECT
                COUNT(*) AS total_items,

                SUM(
                    CASE
                        WHEN is_restored = 0 THEN 1
                        ELSE 0
                    END
                ) AS deleted_items,

                SUM(
                    CASE
                        WHEN is_restored = 1 THEN 1
                        ELSE 0
                    END
                ) AS restored_items

            FROM recycle_bin
            """
        ).fetchone()

    return {
        "total_items": row["total_items"] or 0,
        "deleted_items": row["deleted_items"] or 0,
        "restored_items": row["restored_items"] or 0
    }


# ============================================================
# 11. COUNT RECYCLE BIN ITEMS
# ============================================================

def count_recycle_bin_items(
    entity_type=None,
    is_restored=None
):
    conditions = []
    params = []

    if entity_type is not None:
        conditions.append("entity_type = ?")
        params.append(_validate_entity_type(entity_type))

    if is_restored is not None:
        if not isinstance(is_restored, bool):
            raise ValueError("is_restored باید True یا False وي.")

        conditions.append("is_restored = ?")
        params.append(1 if is_restored else 0)

    where_clause = ""

    if conditions:
        where_clause = "WHERE " + " AND ".join(conditions)

    sql = f"""
        SELECT COUNT(*) AS total
        FROM recycle_bin
        {where_clause}
    """

    with database_connection() as conn:
        row = conn.execute(sql, params).fetchone()

    return row["total"] or 0
    
