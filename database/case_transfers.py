"""د دوسیو د انتقال تاریخچه — د schema.sql له جوړښت سره سم."""
from database.connection import database_connection, transaction


def _dict(row):
    return dict(row) if row else None


def _category_pair(conn, category_id, subcategory_id, label):
    if category_id is None:
        if subcategory_id is not None:
            raise ValueError(f"{label}: فرعي کټګوري باید له اصلي کټګورۍ سره وټاکل شي.")
        return
    root = conn.execute("SELECT id,parent_id,is_active FROM categories WHERE id=?", (category_id,)).fetchone()
    if not root or root["parent_id"] is not None or not root["is_active"]:
        raise ValueError(f"{label}: اصلي کټګوري ناسمه یا غیرفعاله ده.")
    if subcategory_id is not None:
        child = conn.execute("SELECT id,parent_id,is_active FROM categories WHERE id=?", (subcategory_id,)).fetchone()
        if not child or child["parent_id"] != category_id or not child["is_active"]:
            raise ValueError(f"{label}: فرعي کټګوري له اصلي کټګورۍ سره تړاو نه لري.")


def create_case_transfer(case_id, transfer_date, previous_category_id=None,
                         new_category_id=None, previous_subcategory_id=None,
                         new_subcategory_id=None, transfer_reason=None,
                         notes=None, transferred_by=None, **legacy):
    if not case_id or not transfer_date:
        raise ValueError("دوسیه او د انتقال نېټه اړین دي.")
    with database_connection() as conn:
        with transaction(conn):
            case = conn.execute("SELECT id,category_id,subcategory_id FROM cases WHERE id=? AND is_deleted=0", (case_id,)).fetchone()
            if not case:
                raise ValueError("فعاله دوسیه ونه موندل شوه.")
            if previous_category_id is None:
                previous_category_id = case["category_id"]
            if previous_subcategory_id is None:
                previous_subcategory_id = case["subcategory_id"]
            _category_pair(conn, previous_category_id, previous_subcategory_id, "مخکینی")
            _category_pair(conn, new_category_id, new_subcategory_id, "نوی")
            cursor = conn.execute(
                """INSERT INTO case_transfers
                (case_id,previous_category_id,new_category_id,previous_subcategory_id,new_subcategory_id,transfer_date,transfer_reason,transferred_by,notes)
                VALUES (?,?,?,?,?,?,?,?,?)""",
                (case_id,previous_category_id,new_category_id,previous_subcategory_id,new_subcategory_id,
                 transfer_date,transfer_reason,transferred_by,notes)
            )
            transfer_id = cursor.lastrowid
            if new_category_id is not None:
                conn.execute("UPDATE cases SET category_id=?,subcategory_id=?,updated_at=CURRENT_TIMESTAMP WHERE id=?",
                             (new_category_id,new_subcategory_id,case_id))
    return get_case_transfer(transfer_id)


def get_case_transfer(transfer_id):
    with database_connection() as conn:
        return _dict(conn.execute("SELECT * FROM case_transfers WHERE id=?", (transfer_id,)).fetchone())


def list_case_transfers(case_id=None):
    with database_connection() as conn:
        if case_id is None:
            rows = conn.execute("SELECT ct.*,c.case_number,c.case_title FROM case_transfers ct JOIN cases c ON c.id=ct.case_id ORDER BY ct.transfer_date DESC,ct.id DESC").fetchall()
        else:
            rows = conn.execute("SELECT ct.*,c.case_number,c.case_title FROM case_transfers ct JOIN cases c ON c.id=ct.case_id WHERE ct.case_id=? ORDER BY ct.transfer_date DESC,ct.id DESC", (case_id,)).fetchall()
    return [_dict(row) for row in rows]


def search_case_transfers(search_text):
    pattern = f"%{(search_text or '').strip()}%"
    with database_connection() as conn:
        rows = conn.execute("""SELECT ct.*,c.case_number,c.case_title FROM case_transfers ct
            JOIN cases c ON c.id=ct.case_id
            WHERE c.case_number LIKE ? OR c.case_title LIKE ? OR ct.transfer_reason LIKE ? OR ct.notes LIKE ?
            ORDER BY ct.transfer_date DESC""", (pattern,pattern,pattern,pattern)).fetchall()
    return [_dict(row) for row in rows]


def update_case_transfer(transfer_id, transfer_date, transfer_reason=None, notes=None):
    if not transfer_date:
        raise ValueError("د انتقال نېټه اړینه ده.")
    with database_connection() as conn:
        with transaction(conn):
            cur = conn.execute("UPDATE case_transfers SET transfer_date=?,transfer_reason=?,notes=? WHERE id=?",
                               (transfer_date,transfer_reason,notes,transfer_id))
            if not cur.rowcount:
                raise ValueError("د انتقال ثبت ونه موندل شو.")
    return get_case_transfer(transfer_id)


def delete_case_transfer(transfer_id):
    with database_connection() as conn:
        with transaction(conn):
            cur = conn.execute("DELETE FROM case_transfers WHERE id=?", (transfer_id,))
            return cur.rowcount > 0


def count_case_transfers(case_id=None):
    with database_connection() as conn:
        if case_id is None:
            return conn.execute("SELECT COUNT(*) FROM case_transfers").fetchone()[0]
        return conn.execute("SELECT COUNT(*) FROM case_transfers WHERE case_id=?", (case_id,)).fetchone()[0]
