"""د یادونو بشپړ مدیریت د SQLite schema او connection manager سره سم."""
from database.connection import database_connection, transaction

ALLOWED_UPDATE_FIELDS={"case_id","hearing_id","task_id","title","reminder_date","reminder_type","is_completed","notes"}


def _id(value,label="ID"):
    if isinstance(value,bool):raise ValueError(f"{label} باید مثبت عدد وي.")
    try:value=int(value)
    except (TypeError,ValueError):raise ValueError(f"{label} باید عددي وي.")
    if value<=0:raise ValueError(f"{label} باید له صفر څخه لوی وي.")
    return value


def _optional_id(value,label):
    return None if value is None else _id(value,label)


def _text(value,label,required=False):
    if value is None:
        if required:raise ValueError(f"{label} حتمي دی.")
        return None
    if not isinstance(value,str):raise ValueError(f"{label} باید متن وي.")
    value=value.strip()
    if required and not value:raise ValueError(f"{label} تش کېدای نه شي.")
    return value or None


def _completed(value):
    if value not in (0,1,False,True):raise ValueError("د یادونې حالت باید 0 یا 1 وي.")
    return int(value)


def _pagination(limit,offset):
    limit=int(limit);offset=int(offset)
    if not 1<=limit<=1000 or offset<0:raise ValueError("د لېست محدودیت ناسم دی.")
    return limit,offset


def _dict(row):
    return dict(row) if row else None


def create_reminder(title,reminder_date,case_id=None,hearing_id=None,task_id=None,reminder_type=None,notes=None):
    title=_text(title,"د یادونې عنوان",True);reminder_date=_text(reminder_date,"د یادونې نېټه",True)
    case_id=_optional_id(case_id,"د دوسیې ID");hearing_id=_optional_id(hearing_id,"د جلسې ID");task_id=_optional_id(task_id,"د دندې ID")
    reminder_type=_text(reminder_type,"د یادونې ډول");notes=_text(notes,"یادښتونه")
    with database_connection() as conn:
        with transaction(conn):
            cur=conn.execute("""INSERT INTO reminders(case_id,hearing_id,task_id,title,reminder_date,reminder_type,notes)
                VALUES(?,?,?,?,?,?,?)""",(case_id,hearing_id,task_id,title,reminder_date,reminder_type,notes))
            return cur.lastrowid


def get_reminder(reminder_id):
    reminder_id=_id(reminder_id,"د یادونې ID")
    with database_connection() as conn:
        return _dict(conn.execute("SELECT * FROM reminders WHERE id=?",(reminder_id,)).fetchone())


def get_all_reminders(is_completed=None,case_id=None,hearing_id=None,task_id=None,limit=100,offset=0):
    limit,offset=_pagination(limit,offset)
    conditions=[];params=[]
    if is_completed is not None:conditions.append("is_completed=?");params.append(_completed(is_completed))
    for field,value,label in [("case_id",case_id,"د دوسیې ID"),("hearing_id",hearing_id,"د جلسې ID"),("task_id",task_id,"د دندې ID")]:
        if value is not None:conditions.append(field+"=?");params.append(_id(value,label))
    query="SELECT * FROM reminders"
    if conditions:query+=" WHERE "+" AND ".join(conditions)
    query+=" ORDER BY reminder_date ASC,id DESC LIMIT ? OFFSET ?";params.extend([limit,offset])
    with database_connection() as conn:
        return [_dict(row) for row in conn.execute(query,params).fetchall()]


def get_pending_reminders(limit=100,offset=0):
    return get_all_reminders(is_completed=0,limit=limit,offset=offset)


def get_completed_reminders(limit=100,offset=0):
    return get_all_reminders(is_completed=1,limit=limit,offset=offset)


def get_reminders_by_date(reminder_date,is_completed=None):
    reminder_date=_text(reminder_date,"د یادونې نېټه",True)
    query="SELECT * FROM reminders WHERE reminder_date=?";params=[reminder_date]
    if is_completed is not None:query+=" AND is_completed=?";params.append(_completed(is_completed))
    query+=" ORDER BY id DESC"
    with database_connection() as conn:
        return [_dict(row) for row in conn.execute(query,params).fetchall()]


def get_upcoming_reminders(from_date,limit=100,offset=0):
    from_date=_text(from_date,"د پیل نېټه",True);limit,offset=_pagination(limit,offset)
    with database_connection() as conn:
        rows=conn.execute("""SELECT * FROM reminders WHERE reminder_date>=? AND is_completed=0
            ORDER BY reminder_date ASC LIMIT ? OFFSET ?""",(from_date,limit,offset)).fetchall()
    return [_dict(row) for row in rows]


def update_reminder(reminder_id,**fields):
    reminder_id=_id(reminder_id,"د یادونې ID")
    if not fields:raise ValueError("د اصلاح لپاره معلومات نه دي ورکړل شوي.")
    invalid=set(fields)-ALLOWED_UPDATE_FIELDS
    if invalid:raise ValueError("نااجازه شوي معلومات: "+", ".join(sorted(invalid)))
    for key,label in [("case_id","د دوسیې ID"),("hearing_id","د جلسې ID"),("task_id","د دندې ID")]:
        if key in fields:fields[key]=_optional_id(fields[key],label)
    if "title" in fields:fields["title"]=_text(fields["title"],"د یادونې عنوان",True)
    if "reminder_date" in fields:fields["reminder_date"]=_text(fields["reminder_date"],"د یادونې نېټه",True)
    if "reminder_type" in fields:fields["reminder_type"]=_text(fields["reminder_type"],"د یادونې ډول")
    if "notes" in fields:fields["notes"]=_text(fields["notes"],"یادښتونه")
    if "is_completed" in fields:fields["is_completed"]=_completed(fields["is_completed"])
    assignments=", ".join(f"{field}=?" for field in fields)
    with database_connection() as conn:
        with transaction(conn):
            cur=conn.execute(f"UPDATE reminders SET {assignments} WHERE id=?",[*fields.values(),reminder_id])
            if not cur.rowcount:raise ValueError("یادونه پیدا نه شوه.")
    return get_reminder(reminder_id)


def complete_reminder(reminder_id):
    return update_reminder(reminder_id,is_completed=1)


def reopen_reminder(reminder_id):
    return update_reminder(reminder_id,is_completed=0)


def delete_reminder(reminder_id):
    reminder_id=_id(reminder_id,"د یادونې ID")
    with database_connection() as conn:
        with transaction(conn):
            cur=conn.execute("DELETE FROM reminders WHERE id=?",(reminder_id,))
            if not cur.rowcount:raise ValueError("یادونه پیدا نه شوه.")
    return True


def count_reminders(is_completed=None):
    query="SELECT COUNT(*) FROM reminders";params=[]
    if is_completed is not None:query+=" WHERE is_completed=?";params.append(_completed(is_completed))
    with database_connection() as conn:return conn.execute(query,params).fetchone()[0]


def get_reminder_statistics():
    with database_connection() as conn:
        row=conn.execute("""SELECT COUNT(*) AS total_reminders,
            SUM(CASE WHEN is_completed=0 THEN 1 ELSE 0 END) AS pending_reminders,
            SUM(CASE WHEN is_completed=1 THEN 1 ELSE 0 END) AS completed_reminders
            FROM reminders""").fetchone()
    result=dict(row)
    for key in ("pending_reminders","completed_reminders"):
        if result[key] is None:result[key]=0
    return result
