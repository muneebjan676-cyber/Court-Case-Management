
"""
د محکمې د دوسیو مدیریت
Reminders Management Module

مسوولیتونه:
- د یادونې ثبت
- د یادونې اصلاح
- د یادونې ترلاسه کول
- د یادونو لېست
- د راتلونکو او بشپړو شویو یادونو ترلاسه کول
- د یادونې بشپړول او بېرته فعالول
- د یادونې حذف
- د یادونو احصائیې

Database Table:
    reminders
"""

from database.connection import (
    database_connection,
    transaction
)


# ============================================================
# CONSTANTS
# ============================================================

ALLOWED_UPDATE_FIELDS = {
    "case_id",
    "hearing_id",
    "task_id",
    "title",
    "reminder_date",
    "reminder_type",
    "is_completed",
    "notes",
}


# ============================================================
# INTERNAL HELPERS
# ============================================================

def _validate_id(value, field_name="ID"):
    """د ID اعتبار تاییدوي."""

    if isinstance(value, bool):
        raise ValueError(f"{field_name} باید مثبت عدد وي.")

    try:
        value = int(value)
    except (TypeError, ValueError):
        raise ValueError(f"{field_name} باید عددي وي.")

    if value <= 0:
        raise ValueError(f"{field_name} باید له صفر څخه لوی وي.")

    return value


def _validate_optional_id(value, field_name):
    """اختیاري ID تاییدوي."""

    if value is None:
        return None

    return _validate_id(value, field_name)


def _validate_text(value, field_name, required=False):
    """د متن اعتبار تاییدوي."""

    if value is None:
        if required:
            raise ValueError(f"{field_name} حتمي دی.")
        return None

    if not isinstance(value, str):
        raise ValueError(f"{field_name} باید متن وي.")

    value = value.strip()

    if required and not value:
        raise ValueError(f"{field_name} تش کېدای نه شي.")

    return value or None


def _validate_completed(value):
    """د بشپړېدو حالت تاییدوي."""

    if value not in (0, 1, False, True):
        raise ValueError(
            "د یادونې حالت باید 0 یا 1 وي."
        )

    return int(value)


def _validate_pagination(limit, offset):
    """د لېست محدودیتونه تاییدوي."""

    if isinstance(limit, bool) or isinstance(offset, bool):
        raise ValueError("Limit او Offset باید عددي وي.")

    try:
        limit = int(limit)
        offset = int(offset)
    except (TypeError, ValueError):
        raise ValueError("Limit او Offset باید عددي وي.")

    if limit <= 0 or limit > 1000:
        raise ValueError(
            "Limit باید له 1 څخه تر 1000 پورې وي."
        )

    if offset < 0:
        raise ValueError("Offset منفي کېدای نه شي.")

    return limit, offset


def _reminder_dict(row):
    """SQLite Row په Dictionary بدلوي."""

    if row is None:
        return None

    return dict(row)


# ============================================================
# CREATE REMINDER
# ============================================================

def create_reminder(
    title,
    reminder_date,
    case_id=None,
    hearing_id=None,
    task_id=None,
    reminder_type=None,
    notes=None
):
    """
    نوې یادونه ثبتوي.

    case_id، hearing_id او task_id اختیاري دي.

    Returns:
        int: د نوې یادونې ID
    """

    title = _validate_text(
        title,
        "د یادونې عنوان",
        required=True
    )

    reminder_date = _validate_text(
        reminder_date,
        "د یادونې نېټه",
        required=True
    )

    case_id = _validate_optional_id(
        case_id,
        "د دوسیې ID"
    )

    hearing_id = _validate_optional_id(
        hearing_id,
        "د جلسې ID"
    )

    task_id = _validate_optional_id(
        task_id,
        "د دندې ID"
    )

    reminder_type = _validate_text(
        reminder_type,
        "د یادونې ډول"
    )

    notes = _validate_text(
        notes,
        "یادښتونه"
    )

    conn = database_connection()

    try:
        with transaction(conn):

            cursor = conn.execute(
                """
                INSERT INTO reminders (
                    case_id,
                    hearing_id,
                    task_id,
                    title,
                    reminder_date,
                    reminder_type,
                    notes
                )
                VALUES (?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    case_id,
                    hearing_id,
                    task_id,
                    title,
                    reminder_date,
                    reminder_type,
                    notes
                )
            )

            return cursor.lastrowid

    finally:
        conn.close()


# ============================================================
# GET REMINDER
# ============================================================

def get_reminder(reminder_id):
    """د ID له مخې یوه یادونه ترلاسه کوي."""

    reminder_id = _validate_id(
        reminder_id,
        "د یادونې ID"
    )

    conn = database_connection()

    try:
        row = conn.execute(
            """
            SELECT *
            FROM reminders
            WHERE id = ?
            """,
            (reminder_id,)
        ).fetchone()

        return _reminder_dict(row)

    finally:
        conn.close()


# ============================================================
# GET ALL REMINDERS
# ============================================================

def get_all_reminders(
    is_completed=None,
    case_id=None,
    hearing_id=None,
    task_id=None,
    limit=100,
    offset=0
):
    """
    د ټولو یادونو لېست ترلاسه کوي.

    د بشپړېدو حالت او اړوندو جدولونو له مخې فلټر لري.
    """

    limit, offset = _validate_pagination(
        limit,
        offset
    )

    conditions = []
    params = []

    if is_completed is not None:
        is_completed = _validate_completed(
            is_completed
        )

        conditions.append("is_completed = ?")
        params.append(is_completed)

    if case_id is not None:
        case_id = _validate_id(
            case_id,
            "د دوسیې ID"
        )

        conditions.append("case_id = ?")
        params.append(case_id)

    if hearing_id is not None:
        hearing_id = _validate_id(
            hearing_id,
            "د جلسې ID"
        )

        conditions.append("hearing_id = ?")
        params.append(hearing_id)

    if task_id is not None:
        task_id = _validate_id(
            task_id,
            "د دندې ID"
        )

        conditions.append("task_id = ?")
        params.append(task_id)

    query = "SELECT * FROM reminders"

    if conditions:
        query += " WHERE " + " AND ".join(conditions)

    query += """
        ORDER BY reminder_date ASC, id DESC
        LIMIT ? OFFSET ?
    """

    params.extend([limit, offset])

    conn = database_connection()

    try:
        rows = conn.execute(
            query,
            params
        ).fetchall()

        return [
            _reminder_dict(row)
            for row in rows
        ]

    finally:
        conn.close()


# ============================================================
# GET PENDING REMINDERS
# ============================================================

def get_pending_reminders(limit=100, offset=0):
    """ټولې ناتکمیل شوې یادونې ترلاسه کوي."""

    return get_all_reminders(
        is_completed=0,
        limit=limit,
        offset=offset
    )


# ============================================================
# GET COMPLETED REMINDERS
# ============================================================

def get_completed_reminders(limit=100, offset=0):
    """ټولې بشپړې شوې یادونې ترلاسه کوي."""

    return get_all_reminders(
        is_completed=1,
        limit=limit,
        offset=offset
    )


# ============================================================
# GET REMINDERS BY DATE
# ============================================================

def get_reminders_by_date(
    reminder_date,
    is_completed=None
):
    """د ټاکلې نېټې یادونې ترلاسه کوي."""

    reminder_date = _validate_text(
        reminder_date,
        "د یادونې نېټه",
        required=True
    )

    if is_completed is not None:
        is_completed = _validate_completed(
            is_completed
        )

    conn = database_connection()

    try:
        query = """
            SELECT *
            FROM reminders
            WHERE reminder_date = ?
        """

        params = [reminder_date]

        if is_completed is not None:
            query += " AND is_completed = ?"
            params.append(is_completed)

        query += " ORDER BY id DESC"

        rows = conn.execute(
            query,
            params
        ).fetchall()

        return [
            _reminder_dict(row)
            for row in rows
        ]

    finally:
        conn.close()


# ============================================================
# GET UPCOMING REMINDERS
# ============================================================

def get_upcoming_reminders(
    from_date,
    limit=100,
    offset=0
):
    """
    له ټاکلې نېټې څخه وروسته یا په هماغه نېټه
    ناتکمیل شوې یادونې ترلاسه کوي.

    from_date باید د Database له نېټې بڼې سره
    مطابقت ولري.
    """

    from_date = _validate_text(
        from_date,
        "د پیل نېټه",
        required=True
    )

    limit, offset = _validate_pagination(
        limit,
        offset
    )

    conn = database_connection()

    try:
        rows = conn.execute(
            """
            SELECT *
            FROM reminders
            WHERE reminder_date >= ?
              AND is_completed = 0
            ORDER BY reminder_date ASC
            LIMIT ? OFFSET ?
            """,
            (
                from_date,
                limit,
                offset
            )
        ).fetchall()

        return [
            _reminder_dict(row)
            for row in rows
        ]

    finally:
        conn.close()


# ============================================================
# UPDATE REMINDER
# ============================================================

def update_reminder(reminder_id, **fields):
    """د یادونې ټاکل شوي معلومات اصلاح کوي."""

    reminder_id = _validate_id(
        reminder_id,
        "د یادونې ID"
    )

    if not fields:
        raise ValueError(
            "د اصلاح لپاره معلومات نه دي ورکړل شوي."
        )

    invalid_fields = (
        set(fields.keys()) - ALLOWED_UPDATE_FIELDS
    )

    if invalid_fields:
        raise ValueError(
            "نااجازه شوي معلومات: "
            + ", ".join(sorted(invalid_fields))
        )

    if "case_id" in fields:
        fields["case_id"] = _validate_optional_id(
            fields["case_id"],
            "د دوسیې ID"
        )

    if "hearing_id" in fields:
        fields["hearing_id"] = _validate_optional_id(
            fields["hearing_id"],
            "د جلسې ID"
        )

    if "task_id" in fields:
        fields["task_id"] = _validate_optional_id(
            fields["task_id"],
            "د دندې ID"
        )

    if "title" in fields:
        fields["title"] = _validate_text(
            fields["title"],
            "د یادونې عنوان",
            required=True
        )

    if "reminder_date" in fields:
        fields["reminder_date"] = _validate_text(
            fields["reminder_date"],
            "د یادونې نېټه",
            required=True
        )

    if "reminder_type" in fields:
        fields["reminder_type"] = _validate_text(
            fields["reminder_type"],
            "د یادونې ډول"
        )

    if "notes" in fields:
        fields["notes"] = _validate_text(
            fields["notes"],
            "یادښتونه"
        )

    if "is_completed" in fields:
        fields["is_completed"] = _validate_completed(
            fields["is_completed"]
        )

    assignments = ", ".join(
        f"{field} = ?"
        for field in fields
    )

    values = list(fields.values())
    values.append(reminder_id)

    conn = database_connection()

    try:
        with transaction(conn):

            cursor = conn.execute(
                f"""
                UPDATE reminders
                SET {assignments}
                WHERE id = ?
                """,
                values
            )

            if cursor.rowcount == 0:
                raise ValueError("یادونه پیدا نه شوه.")

            return True

    finally:
        conn.close()


# ============================================================
# MARK REMINDER COMPLETED
# ============================================================

def complete_reminder(reminder_id):
    """یادونه بشپړه شوې نښه کوي."""

    return update_reminder(
        reminder_id,
        is_completed=1
    )


# ============================================================
# REOPEN REMINDER
# ============================================================

def reopen_reminder(reminder_id):
    """بشپړه شوې یادونه بېرته ناتکمیله کوي."""

    return update_reminder(
        reminder_id,
        is_completed=0
    )


# ============================================================
# DELETE REMINDER
# ============================================================

def delete_reminder(reminder_id):
    """یادونه له Database څخه حذف کوي."""

    reminder_id = _validate_id(
        reminder_id,
        "د یادونې ID"
    )

    conn = database_connection()

    try:
        with transaction(conn):

            cursor = conn.execute(
                """
                DELETE FROM reminders
                WHERE id = ?
                """,
                (reminder_id,)
            )

            if cursor.rowcount == 0:
                raise ValueError("یادونه پیدا نه شوه.")

            return True

    finally:
        conn.close()


# ============================================================
# COUNT REMINDERS
# ============================================================

def count_reminders(is_completed=None):
    """د یادونو شمېر ترلاسه کوي."""

    conn = database_connection()

    try:
        query = """
            SELECT COUNT(*)
            FROM reminders
        """

        params = []

        if is_completed is not None:
            is_completed = _validate_completed(
                is_completed
            )

            query += " WHERE is_completed = ?"
            params.append(is_completed)

        row = conn.execute(
            query,
            params
        ).fetchone()

        return row[0]

    finally:
        conn.close()


# ============================================================
# REMINDER STATISTICS
# ============================================================

def get_reminder_statistics():
    """د یادونو عمومي احصائیې ترلاسه کوي."""

    conn = database_connection()

    try:
        row = conn.execute(
            """
            SELECT
                COUNT(*) AS total_reminders,

                SUM(
                    CASE
                        WHEN is_completed = 0 THEN 1
                        ELSE 0
                    END
                ) AS pending_reminders,

                SUM(
                    CASE
                        WHEN is_completed = 1 THEN 1
                        ELSE 0
                    END
                ) AS completed_reminders

            FROM reminders
            """
        ).fetchone()

        result = dict(row)

        for key in (
            "pending_reminders",
            "completed_reminders"
        ):
            if result[key] is None:
                result[key] = 0

        return result

    finally:
        conn.close()
        
