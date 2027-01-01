"""
د محکمې د دوسیو مدیریت
Case category and subcategory management.

System categories are retained; users may add, rename, activate, and
deactivate categories. A category with linked cases or active children
cannot be deactivated.
"""

from database.connection import database_connection, transaction


def _validate_name(name):
    if not isinstance(name, str):
        raise ValueError("د کټګورۍ نوم باید متن وي.")
    name = name.strip()
    if not name:
        raise ValueError("د کټګورۍ نوم اړین دی.")
    if len(name) > 120:
        raise ValueError("د کټګورۍ نوم تر ۱۲۰ تورو اوږد نه شي کېدای.")
    return name


def _validate_id(value, field_name="category_id"):
    if isinstance(value, bool) or not isinstance(value, int) or value < 1:
        raise ValueError(f"{field_name} باید مثبت عدد وي.")
    return value


def get_category(category_id):
    _validate_id(category_id)
    with database_connection() as conn:
        row = conn.execute(
            "SELECT * FROM categories WHERE id = ?", (category_id,)
        ).fetchone()
    return dict(row) if row else None


def list_categories(parent_id=None, include_inactive=False):
    if parent_id is not None:
        _validate_id(parent_id, "parent_id")
    query = "SELECT * FROM categories WHERE parent_id IS ?"
    params = [parent_id]
    if not include_inactive:
        query += " AND is_active = 1"
    query += " ORDER BY sort_order, name COLLATE NOCASE, id"
    with database_connection() as conn:
        rows = conn.execute(query, params).fetchall()
    return [dict(row) for row in rows]


def list_category_tree(include_inactive=False):
    roots = list_categories(None, include_inactive=include_inactive)
    result = []
    for root in roots:
        item = dict(root)
        item["children"] = list_categories(
            root["id"], include_inactive=include_inactive
        )
        result.append(item)
    return result


def create_category(name, parent_id=None, sort_order=0):
    name = _validate_name(name)
    if parent_id is not None:
        _validate_id(parent_id, "parent_id")
    if isinstance(sort_order, bool) or not isinstance(sort_order, int):
        raise ValueError("sort_order باید عدد صحیح وي.")

    with database_connection() as conn:
        with transaction(conn):
            if parent_id is not None:
                parent = conn.execute(
                    "SELECT id, parent_id, is_active FROM categories WHERE id = ?",
                    (parent_id,)
                ).fetchone()
                if (
                    parent is None
                    or parent["parent_id"] is not None
                    or not parent["is_active"]
                ):
                    raise ValueError(
                        "فرعي کټګوري باید د یوې فعالې اصلي کټګورۍ لاندې جوړه شي."
                    )

            duplicate = conn.execute(
                """
                SELECT id FROM categories
                WHERE parent_id IS ?
                  AND name = ? COLLATE NOCASE
                """,
                (parent_id, name)
            ).fetchone()
            if duplicate:
                raise ValueError("په همدې کچه دا نوم مخکې ثبت شوی دی.")

            cursor = conn.execute(
                """
                INSERT INTO categories
                    (name, parent_id, sort_order, is_system, is_active)
                VALUES (?, ?, ?, 0, 1)
                """,
                (name, parent_id, sort_order)
            )
            category_id = cursor.lastrowid
    return get_category(category_id)


def rename_category(category_id, new_name):
    _validate_id(category_id)
    new_name = _validate_name(new_name)
    with database_connection() as conn:
        with transaction(conn):
            current = conn.execute(
                "SELECT parent_id FROM categories WHERE id = ?",
                (category_id,)
            ).fetchone()
            if current is None:
                raise ValueError("کټګوري ونه موندل شوه.")
            duplicate = conn.execute(
                """
                SELECT id FROM categories
                WHERE parent_id IS ?
                  AND name = ? COLLATE NOCASE
                  AND id <> ?
                """,
                (current["parent_id"], new_name, category_id)
            ).fetchone()
            if duplicate:
                raise ValueError("په همدې کچه دا نوم مخکې ثبت شوی دی.")
            conn.execute(
                "UPDATE categories SET name = ? WHERE id = ?",
                (new_name, category_id)
            )
    return get_category(category_id)


def set_category_active(category_id, is_active):
    _validate_id(category_id)
    if not isinstance(is_active, bool):
        raise ValueError("is_active باید True یا False وي.")

    with database_connection() as conn:
        with transaction(conn):
            category = conn.execute(
                "SELECT id FROM categories WHERE id = ?",
                (category_id,)
            ).fetchone()
            if category is None:
                raise ValueError("کټګوري ونه موندل شوه.")

            if not is_active:
                child = conn.execute(
                    """
                    SELECT 1 FROM categories
                    WHERE parent_id = ? AND is_active = 1 LIMIT 1
                    """,
                    (category_id,)
                ).fetchone()
                linked_case = conn.execute(
                    """
                    SELECT 1 FROM cases
                    WHERE is_deleted = 0
                      AND (category_id = ? OR subcategory_id = ?)
                    LIMIT 1
                    """,
                    (category_id, category_id)
                ).fetchone()
                if child:
                    raise ValueError("لومړی د دې کټګورۍ فعالې فرعي کټګورۍ غیرفعالې کړئ.")
                if linked_case:
                    raise ValueError("دا کټګوري له دوسیو سره تړلې ده؛ غیرفعاله کېدای نه شي.")

            conn.execute(
                "UPDATE categories SET is_active = ? WHERE id = ?",
                (1 if is_active else 0, category_id)
            )
    return get_category(category_id)
