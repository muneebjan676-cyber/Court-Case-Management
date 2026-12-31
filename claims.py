
"""
د محکمې د دوسیو مدیریت
Claims Management Module

- د دعوې ثبت
- د دعوې معلوماتو سمون
- د دعوې ترلاسه کول
- د دوسیې د دعوو لېست
- د دعوو حذف
- د دعوو احصائیه
"""

from database.connection import database_connection, transaction


def _to_dict(row):
    return dict(row) if row else None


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
    if not case_id:
        raise ValueError("د دوسیې پېژندشمېره اړینه ده.")

    if claim_amount is not None and claim_amount < 0:
        raise ValueError("د دعوې مبلغ منفي نه شي کېدای.")

    with database_connection() as conn:
        with transaction(conn):
            case = conn.execute(
                """
                SELECT id FROM cases
                WHERE id = ? AND is_deleted = 0
                """,
                (case_id,)
            ).fetchone()

            if not case:
                raise ValueError("دوسیه ونه موندل شوه.")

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

            claim_id = cursor.lastrowid

    return get_claim(claim_id)


def get_claim(claim_id):
    with database_connection() as conn:
        row = conn.execute(
            """
            SELECT *
            FROM case_claims
            WHERE id = ?
            """,
            (claim_id,)
        ).fetchone()

    return _to_dict(row)


def get_case_claims(case_id):
    with database_connection() as conn:
        rows = conn.execute(
            """
            SELECT *
            FROM case_claims
            WHERE case_id = ?
            ORDER BY id DESC
            """,
            (case_id,)
        ).fetchall()

    return [_to_dict(row) for row in rows]


def update_claim(claim_id, **fields):
    allowed_fields = {
        "claim_amount",
        "currency",
        "claim_subject",
        "claim_reason",
        "transaction_details",
        "explanation",
        "notes"
    }

    if not fields:
        raise ValueError("د بدلون معلومات نه دي ورکړل شوي.")

    invalid = set(fields) - allowed_fields

    if invalid:
        raise ValueError("ناسم کالمونه: " + ", ".join(invalid))

    if "claim_amount" in fields:
        amount = fields["claim_amount"]
        if amount is not None and amount < 0:
            raise ValueError("د دعوې مبلغ منفي نه شي کېدای.")

    assignments = ", ".join(
        f"{field} = ?" for field in fields
    )

    with database_connection() as conn:
        with transaction(conn):
            cursor = conn.execute(
                f"""
                UPDATE case_claims
                SET {assignments},
                    updated_at = CURRENT_TIMESTAMP
                WHERE id = ?
                """,
                (*fields.values(), claim_id)
            )

            if cursor.rowcount == 0:
                raise ValueError("دعوه ونه موندل شوه.")

    return get_claim(claim_id)


def delete_claim(claim_id):
    with database_connection() as conn:
        with transaction(conn):
            cursor = conn.execute(
                """
                DELETE FROM case_claims
                WHERE id = ?
                """,
                (claim_id,)
            )

            if cursor.rowcount == 0:
                raise ValueError("دعوه ونه موندل شوه.")

    return True


def count_case_claims(case_id):
    with database_connection() as conn:
        row = conn.execute(
            """
            SELECT COUNT(*) AS total
            FROM case_claims
            WHERE case_id = ?
            """,
            (case_id,)
        ).fetchone()

    return row["total"]


def get_claim_statistics():
    with database_connection() as conn:
        row = conn.execute(
            """
            SELECT
                COUNT(*) AS total_claims,
                COALESCE(SUM(claim_amount), 0) AS total_amount
            FROM case_claims
            """
        ).fetchone()

    return _to_dict(row)
    
