
"""
د محکمې د دوسیو مدیریت
Claims Management Module

مسوولیتونه:
- په یوه دوسیه کې د څو دعوو ثبتول
- د دعوو معلومات اصلاح کول
- د دعوې د ID له مخې ترلاسه کول
- د دوسیې له مخې د ټولو دعوو ترلاسه کول
- د دعوو لټون
- د دعوو شمېرنه
- د دعوو مالي مجموعې او احصائیې
- د حذف شوې دوسیې لپاره د دعوې د ثبت او اصلاح مخنیوی
"""

import sqlite3

from database.connection import (
    database_connection,
    transaction
)


# ============================================================
# CONSTANTS
# ============================================================

ALLOWED_UPDATE_FIELDS = {
    "claim_amount",
    "currency",
    "claim_subject",
    "claim_reason",
    "transaction_details",
    "explanation",
    "notes",
}


SEARCH_FIELDS = (
    "claim_subject",
    "claim_reason",
    "transaction_details",
    "explanation",
    "notes",
)


# ============================================================
# INTERNAL HELPERS
# ============================================================

def _claim_dict(row):
    """SQLite Row په عادي Dictionary بدلوي."""
    if row is None:
        return None

    return dict(row)


def _validate_id(value, field_name="ID"):
    """د ID اعتبار تاییدوي."""
    if isinstance(value, bool):
        raise ValueError(f"{field_name} باید مثبت عدد وي.")

    try:
        value = int(value)
    except (TypeError, ValueError):
        raise ValueError(f"{field_name} باید عدد وي.")

    if value <= 0:
        raise ValueError(f"{field_name} باید له صفر څخه لوی وي.")

    return value


def _validate_amount(amount):
    """د دعوې د مبلغ اعتبار تاییدوي."""
    if amount is None:
        return None

    if isinstance(amount, bool):
        raise ValueError("د دعوې مبلغ سم نه دی.")

    try:
        amount = float(amount)
    except (TypeError, ValueError):
        raise ValueError("د دعوې مبلغ باید عددي وي.")

    if amount < 0:
        raise ValueError("د دعوې مبلغ منفي کېدای نه شي.")

    return amount


def _validate_currency(currency):
    """د اسعارو کوډ تاییدوي."""
    if currency is None:
        return "AFN"

    if not isinstance(currency, str):
        raise ValueError("د اسعارو نوم باید متن وي.")

    currency = currency.strip().upper()

    if not currency:
        raise ValueError("د اسعارو نوم تش کېدای نه شي.")

    if len(currency) > 10:
        raise ValueError("د اسعارو نوم ډېر اوږد دی.")

    return currency


def _validate_pagination(limit, offset):
    """د لټون او پاڼو د محدودیتونو اعتبار تاییدوي."""
    if isinstance(limit, bool) or isinstance(offset, bool):
        raise ValueError("Limit او Offset باید عددي وي.")

    try:
        limit = int(limit)
        offset = int(offset)
    except (TypeError, ValueError):
        raise ValueError("Limit او Offset باید عددي وي.")

    if limit <= 0 or limit > 1000:
        raise ValueError("Limit باید له 1 څخه تر 1000 پورې وي.")

    if offset < 0:
        raise ValueError("Offset منفي کېدای نه شي.")

    return limit, offset


def _active_case_exists(conn, case_id):
    """تاییدوي چې دوسیه موجوده او فعاله ده."""
    row = conn.execute(
        """
        SELECT id
        FROM cases
        WHERE id = ?
          AND is_deleted = 0
        """,
        (case_id,)
    ).fetchone()

    return row is not None


# ============================================================
# CREATE CLAIM
# ============================================================

def create_claim(
    case_id,
    claim_amount=None,
    currency="AFN",
    claim_subject=None,
    claim_reason=None,
    transaction_details=None,
    explanation=None,
    notes=None
):
    """
    په موجوده فعاله دوسیه کې نوې دعوه ثبتوي.

    په یوه دوسیه کې د څو دعوو ثبتول ممکن دي.

    Returns:
        int: د نوې دعوې ID
    """

    case_id = _validate_id(case_id, "د دوسیې ID")
    claim_amount = _validate_amount(claim_amount)
    currency = _validate_currency(currency)

    conn = database_connection()

    try:
        with transaction(conn):

            if not _active_case_exists(conn, case_id):
                raise ValueError(
                    "دوسیه موجوده نه ده یا حذف شوې ده."
                )

            cursor = conn.execute(
                """
                INSERT INTO case_claims (
                    case_id,
                    claim_amount,
                    currency,
                    claim_subject,
                    claim_reason,
                    transaction_details,
                    explanation,
                    notes
                )
                VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    case_id,
                    claim_amount,
                    currency,
                    claim_subject,
                    claim_reason,
                    transaction_details,
                    explanation,
                    notes
                )
            )

            return cursor.lastrowid

    finally:
        conn.close()


# ============================================================
# GET CLAIM
# ============================================================

def get_claim(claim_id):
    """د دعوې ID له مخې د فعالې دوسیې اړوند دعوه ترلاسه کوي."""

    claim_id = _validate_id(claim_id, "د دعوې ID")

    conn = database_connection()

    try:
        row = conn.execute(
            """
            SELECT cc.*
            FROM case_claims AS cc
            INNER JOIN cases AS c
                ON c.id = cc.case_id
            WHERE cc.id = ?
              AND c.is_deleted = 0
            """,
            (claim_id,)
        ).fetchone()

        return _claim_dict(row)

    finally:
        conn.close()


# ============================================================
# GET CLAIMS BY CASE
# ============================================================

def get_claims_by_case(case_id, limit=100, offset=0):
    """د یوې فعالې دوسیې ټولې دعوې ترلاسه کوي."""

    case_id = _validate_id(case_id, "د دوسیې ID")
    limit, offset = _validate_pagination(limit, offset)

    conn = database_connection()

    try:
        if not _active_case_exists(conn, case_id):
            return []

        rows = conn.execute(
            """
            SELECT *
            FROM case_claims
            WHERE case_id = ?
            ORDER BY id DESC
            LIMIT ? OFFSET ?
            """,
            (case_id, limit, offset)
        ).fetchall()

        return [_claim_dict(row) for row in rows]

    finally:
        conn.close()


# ============================================================
# UPDATE CLAIM
# ============================================================

def update_claim(claim_id, **fields):
    """
    د دعوې ټاکل شوي معلومات اصلاح کوي.

    case_id د عادي اصلاح له لارې نه بدلېږي.
    """

    claim_id = _validate_id(claim_id, "د دعوې ID")

    if not fields:
        raise ValueError("د اصلاح لپاره هېڅ معلومات نه دي ورکړل شوي.")

    invalid_fields = set(fields.keys()) - ALLOWED_UPDATE_FIELDS

    if invalid_fields:
        raise ValueError(
            "نااجازه شوي معلومات: "
            + ", ".join(sorted(invalid_fields))
        )

    if "claim_amount" in fields:
        fields["claim_amount"] = _validate_amount(
            fields["claim_amount"]
        )

    if "currency" in fields:
        fields["currency"] = _validate_currency(
            fields["currency"]
        )

    conn = database_connection()

    try:
        with transaction(conn):

            row = conn.execute(
                """
                SELECT cc.id
                FROM case_claims AS cc
                INNER JOIN cases AS c
                    ON c.id = cc.case_id
                WHERE cc.id = ?
                  AND c.is_deleted = 0
                """,
                (claim_id,)
            ).fetchone()

            if row is None:
                raise ValueError(
                    "دعوه پیدا نه شوه یا اړونده دوسیه حذف شوې ده."
                )

            assignments = ", ".join(
                f"{field} = ?" for field in fields
            )

            values = list(fields.values())
            values.append(claim_id)

            cursor = conn.execute(
                f"""
                UPDATE case_claims
                SET {assignments},
                    updated_at = CURRENT_TIMESTAMP
                WHERE id = ?
                """,
                values
            )

            return cursor.rowcount > 0

    finally:
        conn.close()


# ============================================================
# DELETE CLAIM
# ============================================================

def delete_claim(claim_id):
    """
    دعوه په خوندي ډول د Recycle Bin له لارې حذفوي.

    د حذف معلومات په recycle_bin کې ساتل کېږي.
    """

    claim_id = _validate_id(claim_id, "د دعوې ID")

    conn = database_connection()

    try:
        with transaction(conn):

            row = conn.execute(
                """
                SELECT cc.*
                FROM case_claims AS cc
                INNER JOIN cases AS c
                    ON c.id = cc.case_id
                WHERE cc.id = ?
                  AND c.is_deleted = 0
                """,
                (claim_id,)
            ).fetchone()

            if row is None:
                raise ValueError("دعوه پیدا نه شوه.")

            import json

            original_data = json.dumps(
                dict(row),
                ensure_ascii=False,
                default=str
            )

            conn.execute(
                """
                INSERT INTO recycle_bin (
                    table_name,
                    record_id,
                    original_data
                )
                VALUES (?, ?, ?)
                """,
                (
                    "case_claims",
                    claim_id,
                    original_data
                )
            )

            conn.execute(
                """
                DELETE FROM case_claims
                WHERE id = ?
                """,
                (claim_id,)
            )

            return True

    finally:
        conn.close()


# ============================================================
# SEARCH CLAIMS
# ============================================================

def search_claims(
    search_text,
    case_id=None,
    limit=100,
    offset=0
):
    """د دعوو په اړوندو معلوماتو کې لټون کوي."""

    limit, offset = _validate_pagination(limit, offset)

    if search_text is None or not str(search_text).strip():
        return []

    search_text = str(search_text).strip()
    search_pattern = f"%{search_text}%"

    conditions = [
        "c.is_deleted = 0"
    ]

    params = []

    if case_id is not None:
        case_id = _validate_id(case_id, "د دوسیې ID")
        conditions.append("cc.case_id = ?")
        params.append(case_id)

    search_conditions = []

    for field in SEARCH_FIELDS:
        search_conditions.append(f"cc.{field} LIKE ?")
        params.append(search_pattern)

    search_conditions.extend([
        "CAST(cc.id AS TEXT) LIKE ?",
        "CAST(cc.case_id AS TEXT) LIKE ?",
        "CAST(c.case_number AS TEXT) LIKE ?"
    ])

    params.extend([
        search_pattern,
        search_pattern,
        search_pattern
    ])

    where_clause = " AND ".join(conditions)
    search_clause = " OR ".join(search_conditions)

    conn = database_connection()

    try:
        rows = conn.execute(
            f"""
            SELECT cc.*
            FROM case_claims AS cc
            INNER JOIN cases AS c
                ON c.id = cc.case_id
            WHERE {where_clause}
              AND ({search_clause})
            ORDER BY cc.id DESC
            LIMIT ? OFFSET ?
            """,
            (*params, limit, offset)
        ).fetchall()

        return [_claim_dict(row) for row in rows]

    finally:
        conn.close()


# ============================================================
# COUNT CLAIMS
# ============================================================

def count_claims(case_id=None):
    """د ټولو دعوو یا د یوې دوسیې د دعوو شمېر ترلاسه کوي."""

    conn = database_connection()

    try:
        query = """
            SELECT COUNT(*)
            FROM case_claims AS cc
            INNER JOIN cases AS c
                ON c.id = cc.case_id
            WHERE c.is_deleted = 0
        """

        params = []

        if case_id is not None:
            case_id = _validate_id(case_id, "د دوسیې ID")
            query += " AND cc.case_id = ?"
            params.append(case_id)

        row = conn.execute(query, params).fetchone()

        return row[0]

    finally:
        conn.close()


# ============================================================
# CLAIM STATISTICS
# ============================================================

def get_claim_statistics(case_id=None):
    """د دعوو عمومي احصائیې ترلاسه کوي."""

    conn = database_connection()

    try:
        query = """
            SELECT
                COUNT(cc.id) AS total_claims,
                COUNT(cc.claim_amount) AS claims_with_amount,
                COALESCE(SUM(cc.claim_amount), 0)
                    AS total_claim_amount
            FROM case_claims AS cc
            INNER JOIN cases AS c
                ON c.id = cc.case_id
            WHERE c.is_deleted = 0
        """

        params = []

        if case_id is not None:
            case_id = _validate_id(case_id, "د دوسیې ID")
            query += " AND cc.case_id = ?"
            params.append(case_id)

        row = conn.execute(query, params).fetchone()

        return _claim_dict(row)

    finally:
        conn.close()


# ============================================================
# TOTAL CLAIM AMOUNT
# ============================================================

def get_total_claim_amount(currency="AFN", case_id=None):
    """
    د ټاکل شوو اسعارو ټول مبلغ ترلاسه کوي.

    بېلابېل اسعار په یوه مجموع کې نه جمع کوي.
    """

    currency = _validate_currency(currency)

    conn = database_connection()

    try:
        query = """
            SELECT
                COUNT(*) AS total_claims,
                COALESCE(SUM(cc.claim_amount), 0)
                    AS total_amount
            FROM case_claims AS cc
            INNER JOIN cases AS c
                ON c.id = cc.case_id
            WHERE c.is_deleted = 0
              AND UPPER(cc.currency) = ?
        """

        params = [currency]

        if case_id is not None:
            case_id = _validate_id(case_id, "د دوسیې ID")
            query += " AND cc.case_id = ?"
            params.append(case_id)

        row = conn.execute(query, params).fetchone()

        return _claim_dict(row)

    finally:
        conn.close()
        
