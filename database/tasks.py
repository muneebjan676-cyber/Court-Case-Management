"""دندو د مدیریت دندې — د schema.sql له کالمونو سره سمون لري."""
from database.connection import database_connection, transaction

VALID_PRIORITIES = {"low", "normal", "high", "urgent"}
VALID_STATUSES = {"pending", "in_progress", "completed", "cancelled"}


def _dict(row):
    return dict(row) if row else None


def create_task(task_title, description=None, case_id=None, due_date=None,
                priority="normal", assigned_to=None, created_by=None):
    title = (task_title or "").strip()
    if not title:
        raise ValueError("د دندې عنوان اړین دی.")
    if priority not in VALID_PRIORITIES:
        raise ValueError("د دندې لومړیتوب ناسم دی.")
    with database_connection() as conn:
        with transaction(conn):
            cur = conn.execute("""INSERT INTO tasks
                (title,description,case_id,due_date,priority,assigned_user_id)
                VALUES (?,?,?,?,?,?)""",
                (title,description,case_id,due_date,priority,assigned_to))
            task_id = cur.lastrowid
    return get_task(task_id)


def get_task(task_id):
    with database_connection() as conn:
        return _dict(conn.execute("SELECT * FROM tasks WHERE id=? AND is_deleted=0", (task_id,)).fetchone())


def list_tasks(case_id=None):
    with database_connection() as conn:
        if case_id is None:
            rows = conn.execute("""SELECT * FROM tasks WHERE is_deleted=0
                ORDER BY CASE priority WHEN 'urgent' THEN 1 WHEN 'high' THEN 2
                WHEN 'normal' THEN 3 ELSE 4 END,due_date ASC,id DESC""").fetchall()
        else:
            rows = conn.execute("""SELECT * FROM tasks WHERE is_deleted=0 AND case_id=?
                ORDER BY due_date ASC,id DESC""", (case_id,)).fetchall()
    return [_dict(row) for row in rows]


def search_tasks(search_text):
    pattern = f"%{(search_text or '').strip()}%"
    with database_connection() as conn:
        rows = conn.execute("""SELECT * FROM tasks WHERE is_deleted=0
            AND (title LIKE ? OR description LIKE ?) ORDER BY id DESC""",
            (pattern,pattern)).fetchall()
    return [_dict(row) for row in rows]


def update_task(task_id, task_title, description=None, due_date=None,
                priority="normal", assigned_to=None):
    title = (task_title or "").strip()
    if not title:
        raise ValueError("د دندې عنوان اړین دی.")
    if priority not in VALID_PRIORITIES:
        raise ValueError("د دندې لومړیتوب ناسم دی.")
    with database_connection() as conn:
        with transaction(conn):
            cur = conn.execute("""UPDATE tasks SET title=?,description=?,due_date=?,
                priority=?,assigned_user_id=?,updated_at=CURRENT_TIMESTAMP
                WHERE id=? AND is_deleted=0""",
                (title,description,due_date,priority,assigned_to,task_id))
            if not cur.rowcount:
                raise ValueError("دنده ونه موندل شوه.")
    return get_task(task_id)


def set_task_status(task_id, status):
    if status not in VALID_STATUSES:
        raise ValueError("د دندې حالت ناسم دی.")
    with database_connection() as conn:
        with transaction(conn):
            cur = conn.execute("""UPDATE tasks SET completion_status=?,
                updated_at=CURRENT_TIMESTAMP WHERE id=? AND is_deleted=0""",
                (status,task_id))
            if not cur.rowcount:
                raise ValueError("دنده ونه موندل شوه.")
    return get_task(task_id)


def complete_task(task_id):
    return set_task_status(task_id, "completed")


def list_tasks_by_status(status):
    if status not in VALID_STATUSES:
        raise ValueError("د دندې حالت ناسم دی.")
    with database_connection() as conn:
        rows = conn.execute("""SELECT * FROM tasks WHERE is_deleted=0
            AND completion_status=? ORDER BY due_date ASC,id DESC""", (status,)).fetchall()
    return [_dict(row) for row in rows]


def delete_task(task_id):
    with database_connection() as conn:
        with transaction(conn):
            cur = conn.execute("""UPDATE tasks SET is_deleted=1,
                updated_at=CURRENT_TIMESTAMP WHERE id=? AND is_deleted=0""", (task_id,))
            if not cur.rowcount:
                raise ValueError("دنده ونه موندل شوه.")
    return True


def count_tasks(status=None):
    if status is not None and status not in VALID_STATUSES:
        raise ValueError("د دندې حالت ناسم دی.")
    with database_connection() as conn:
        if status is None:
            return conn.execute("SELECT COUNT(*) FROM tasks WHERE is_deleted=0").fetchone()[0]
        return conn.execute("SELECT COUNT(*) FROM tasks WHERE is_deleted=0 AND completion_status=?", (status,)).fetchone()[0]
