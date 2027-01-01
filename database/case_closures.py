"""د دوسیو د ختمولو مدیریت — د schema.sql له جوړښت سره سم."""
from database.connection import database_connection, transaction


def _dict(row):
    return dict(row) if row else None


def _validate_closed_category(conn, subcategory_id):
    row = conn.execute("""SELECT child.id,child.parent_id,root.name AS root_name,child.is_active
        FROM categories child JOIN categories root ON root.id=child.parent_id
        WHERE child.id=?""", (subcategory_id,)).fetchone()
    if not row or not row["is_active"] or row["root_name"].strip() != "خارج شوې دوسيې":
        raise ValueError("د ختمولو فرعي کټګوري باید د «خارج شوې دوسيې» له کټګورۍ څخه وي.")
    return row["parent_id"]


def create_case_closure(case_id, closing_type, closing_date, closing_subcategory_id=None,
                        order_number=None, order_date=None, explanation=None,
                        full_notes=None, judge_name=None, closed_by=None, **legacy):
    if not case_id or not closing_type or not closing_date:
        raise ValueError("دوسیه، د ختمولو ډول او نېټه اړین دي.")
    with database_connection() as conn:
        with transaction(conn):
            case = conn.execute("SELECT id FROM cases WHERE id=? AND is_deleted=0", (case_id,)).fetchone()
            if not case:
                raise ValueError("فعاله دوسیه ونه موندل شوه.")
            root_id = None
            if closing_subcategory_id is not None:
                root_id = _validate_closed_category(conn, closing_subcategory_id)
            cur = conn.execute("""INSERT INTO case_closures
                (case_id,closing_subcategory_id,closing_type,closing_date,order_number,order_date,explanation,full_notes,judge_name,closed_by)
                VALUES (?,?,?,?,?,?,?,?,?,?)""",
                (case_id,closing_subcategory_id,closing_type.strip(),closing_date,order_number,order_date,
                 explanation,full_notes,judge_name,closed_by))
            closure_id = cur.lastrowid
            if root_id is not None:
                conn.execute("""UPDATE cases SET category_id=?,subcategory_id=?,is_closed=1,
                    procedural_status='closed',updated_at=CURRENT_TIMESTAMP WHERE id=?""",
                    (root_id,closing_subcategory_id,case_id))
            else:
                conn.execute("""UPDATE cases SET is_closed=1,procedural_status='closed',
                    updated_at=CURRENT_TIMESTAMP WHERE id=?""", (case_id,))
    return get_case_closure(closure_id)


def get_case_closure(closure_id):
    with database_connection() as conn:
        return _dict(conn.execute("SELECT * FROM case_closures WHERE id=?", (closure_id,)).fetchone())


def get_case_closure_by_case(case_id):
    with database_connection() as conn:
        rows = conn.execute("SELECT * FROM case_closures WHERE case_id=? ORDER BY closing_date DESC,id DESC", (case_id,)).fetchall()
    return [_dict(row) for row in rows]


def list_case_closures():
    with database_connection() as conn:
        rows = conn.execute("""SELECT cc.*,c.case_number,c.case_title FROM case_closures cc
            JOIN cases c ON c.id=cc.case_id ORDER BY cc.closing_date DESC,cc.id DESC""").fetchall()
    return [_dict(row) for row in rows]


def search_case_closures(search_text):
    pattern = f"%{(search_text or '').strip()}%"
    with database_connection() as conn:
        rows = conn.execute("""SELECT cc.*,c.case_number,c.case_title FROM case_closures cc
            JOIN cases c ON c.id=cc.case_id WHERE c.case_number LIKE ? OR c.case_title LIKE ?
            OR cc.closing_type LIKE ? OR cc.order_number LIKE ? OR cc.explanation LIKE ?
            ORDER BY cc.closing_date DESC""", (pattern,pattern,pattern,pattern,pattern)).fetchall()
    return [_dict(row) for row in rows]


def update_case_closure(closure_id, closing_type, closing_date, order_number=None,
                        order_date=None, explanation=None, full_notes=None, judge_name=None):
    if not closing_type or not closing_date:
        raise ValueError("د ختمولو ډول او نېټه اړین دي.")
    with database_connection() as conn:
        with transaction(conn):
            cur = conn.execute("""UPDATE case_closures SET closing_type=?,closing_date=?,order_number=?,
                order_date=?,explanation=?,full_notes=?,judge_name=? WHERE id=?""",
                (closing_type.strip(),closing_date,order_number,order_date,explanation,full_notes,judge_name,closure_id))
            if not cur.rowcount:
                raise ValueError("د ختمولو ثبت ونه موندل شو.")
    return get_case_closure(closure_id)


def delete_case_closure(closure_id):
    with database_connection() as conn:
        with transaction(conn):
            row = conn.execute("SELECT case_id FROM case_closures WHERE id=?", (closure_id,)).fetchone()
            if not row:
                return False
            conn.execute("DELETE FROM case_closures WHERE id=?", (closure_id,))
            conn.execute("UPDATE cases SET is_closed=0,procedural_status='in_progress',updated_at=CURRENT_TIMESTAMP WHERE id=?", (row["case_id"],))
            return True


def count_case_closures():
    with database_connection() as conn:
        return conn.execute("SELECT COUNT(*) FROM case_closures").fetchone()[0]
