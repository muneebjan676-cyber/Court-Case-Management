
"""
د دندو او کاري یادونې مدیریت

- د نوې دندې ثبتول
- د دندې سمول
- د دندو لېست
- د دندې پلټنه
- د دندې معلومات ترلاسه کول
- د دندې بشپړول
- د دندې حذف
- د یوې دوسیې اړوند دندې
- د دندو د حالت له مخې لېست
- د دندو شمېر
"""

from database.connection import database_connection, transaction


def _to_dict(row):
    return dict(row) if row else None


def create_task(
    task_title,
    description=None,
    case_id=None,
    due_date=None,
    priority="normal",
    assigned_to=None,
    created_by=None
):
    if not task_title or not task_title.strip():
        raise ValueError("د دندې عنوان اړین دی.")

    if priority not in ("low", "normal", "high", "urgent"):
        raise ValueError("د دندې لومړیتوب ناسم دی.")

    with database_connection() as conn:
        with transaction(conn):
            cursor = conn.execute(
                """
                INSERT INTO tasks (
                    task_title,
                    description,
                    case_id,
                    due_date,
                    priority,
                    assigned_to,
                    created_by
                )
                VALUES (?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    task_title.strip(),
                    description,
                    case_id,
                    due_date,
                    priority,
                    assigned_to,
                    created_by
                )
            )

            task_id = cursor.lastrowid

    return get_task(task_id)


def get_task(task_id):
    with database_connection() as conn:
        row = conn.execute(
            """
            SELECT *
            FROM tasks
            WHERE id = ?
            """,
            (task_id,)
        ).fetchone()

    return _to_dict(row)


def list_tasks(case_id=None):
    with database_connection() as conn:
        if case_id is None:
            rows = conn.execute(
                """
                SELECT *
                FROM tasks
                ORDER BY
                    CASE priority
                        WHEN 'urgent' THEN 1
                        WHEN 'high' THEN 2
                        WHEN 'normal' THEN 3
                        WHEN 'low' THEN 4
                    END,
                    due_date ASC,
                    id DESC
                """
            ).fetchall()
        else:
            rows = conn.execute(
                """
                SELECT *
                FROM tasks
                WHERE case_id = ?
                ORDER BY due_date ASC, id DESC
                """,
                (case_id,)
            ).fetchall()

    return [_to_dict(row) for row in rows]


def search_tasks(search_text):
    pattern = f"%{(search_text or '').strip()}%"

    with database_connection() as conn:
        rows = conn.execute(
            """
            SELECT *
            FROM tasks
            WHERE
                task_title LIKE ?
                OR description LIKE ?
            ORDER BY id DESC
            """,
            (pattern, pattern)
        ).fetchall()

    return [_to_dict(row) for row in rows]


def update_task(
    task_id,
    task_title,
    description=None,
    due_date=None,
    priority="normal",
    assigned_to=None
):
    if not task_title or not task_title.strip():
        raise ValueError("د دندې عنوان اړین دی.")

    if priority not in ("low", "normal", "high", "urgent"):
        raise ValueError("د دندې لومړیتوب ناسم دی.")

    with database_connection() as conn:
        with transaction(conn):
            cursor = conn.execute(
                """
                UPDATE tasks
                SET
                    task_title = ?,
                    description = ?,
                    due_date = ?,
                    priority = ?,
                    assigned_to = ?,
                    updated_at = CURRENT_TIMESTAMP
                WHERE id = ?
                """,
                (
                    task_title.strip(),
                    description,
                    due_date,
                    priority,
                    assigned_to,
                    task_id
                )
            )

            if cursor.rowcount == 0:
                raise ValueError("دنده ونه موندل شوه.")

    return get_task(task_id)


def set_task_status(task_id, status):
    allowed_statuses = (
        "pending",
        "in_progress",
        "completed",
        "cancelled"
    )

    if status not in allowed_statuses:
        raise ValueError("د دندې حالت ناسم دی.")

    with database_connection() as conn:
        with transaction(conn):
            cursor = conn.execute(
                """
                UPDATE tasks
                SET
                    status = ?,
                    updated_at = CURRENT_TIMESTAMP
                WHERE id = ?
                """,
                (status, task_id)
            )

            if cursor.rowcount == 0:
                raise ValueError("دنده ونه موندل شوه.")

    return get_task(task_id)


def complete_task(task_id):
    return set_task_status(task_id, "completed")


def list_tasks_by_status(status):
    with database_connection() as conn:
        rows = conn.execute(
            """
            SELECT *
            FROM tasks
            WHERE status = ?
            ORDER BY due_date ASC, id DESC
            """,
            (status,)
        ).fetchall()

    return [_to_dict(row) for row in rows]


def delete_task(task_id):
    with database_connection() as conn:
        with transaction(conn):
            cursor = conn.execute(
                """
                DELETE FROM tasks
                WHERE id = ?
                """,
                (task_id,)
            )

            if cursor.rowcount == 0:
                raise ValueError("دنده ونه موندل شوه.")

    return True


def count_tasks(status=None):
    with database_connection() as conn:
        if status is None:
            row = conn.execute(
                """
                SELECT COUNT(*) AS total
                FROM tasks
                """
            ).fetchone()
        else:
            row = conn.execute(
                """
                SELECT COUNT(*) AS total
                FROM tasks
                WHERE status = ?
                """,
                (status,)
            ).fetchone()

    return row["total"]
    
