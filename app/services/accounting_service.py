
from datetime import date
from decimal import Decimal, InvalidOperation
import math

from database.db import get_connection
from database.clearance_engine import generate_clearance_records_with_cursor


def get_accounting_records(term):
    """Retrieve Accounting records with student and clearance information."""

    connection = get_connection()

    try:
        cursor = connection.cursor()

        cursor.execute("""
            SELECT
                a.id,
                a.student_no,
                s.first_name,
                s.last_name,
                s.program,
                s.year_level,
                s.status,
                a.assessed,
                a.paid,
                a.balance,
                a.last_payment_date,
                c.accounting_status
            FROM accounting_records a
            JOIN students s
                ON a.student_no = s.student_no
            LEFT JOIN clearance_records c
                ON a.student_no = c.student_no
                AND a.term = c.term
            WHERE a.term = ?
            ORDER BY s.last_name, s.first_name
        """, (term,))

        return cursor.fetchall()

    finally:
        connection.close()


def record_accounting_payment(
    record_id,
    payment_amount,
    payment_date,
    actor_user_id,
    actor_username,
    actor_role,
    actor_office
):
    """Record a payment, audit the staff action, and recalculate clearance."""

    if isinstance(payment_amount, bool):
        raise ValueError("Invalid payment amount.")

    try:
        amount = Decimal(str(payment_amount))
    except (InvalidOperation, ValueError):
        raise ValueError("Invalid payment amount.")

    if not amount.is_finite() or amount <= 0:
        raise ValueError("Payment amount must be greater than zero.")

    try:
        date.fromisoformat(payment_date)
    except (TypeError, ValueError):
        raise ValueError("Payment date must use YYYY-MM-DD format.")

    connection = get_connection()

    try:
        cursor = connection.cursor()

        record = cursor.execute("""
            SELECT
                a.student_no,
                a.assessed,
                a.paid,
                a.term,
                s.status
            FROM accounting_records a
            JOIN students s
                ON a.student_no = s.student_no
            WHERE a.id = ?
        """, (record_id,)).fetchone()

        if record is None:
            raise ValueError("Accounting record not found.")

        student_no = record[0]
        assessed = Decimal(str(record[1]))
        paid = Decimal(str(record[2]))
        term = record[3]
        student_status = record[4]

        if student_status != "ENROLLED":
            raise ValueError("Only enrolled students can record payments.")

        new_paid = paid + amount

        if new_paid > assessed:
            raise ValueError("Payment exceeds the remaining balance.")

        new_balance = assessed - new_paid

        accounting_status = (
            "HOLD" if new_balance > 0 else "CLEARED"
        )

        cursor.execute("""
            UPDATE accounting_records
            SET
                paid = ?,
                balance = ?,
                last_payment_date = ?
            WHERE id = ?
        """, (
            float(new_paid),
            float(new_balance),
            payment_date,
            record_id
        ))

        cursor.execute("""
            INSERT INTO audit_logs (
                actor_user_id,
                actor_username,
                actor_role,
                actor_office,
                student_no,
                term,
                action,
                details
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
        """, (
            actor_user_id,
            actor_username,
            actor_role,
            actor_office,
            student_no,
            term,
            "UPDATED",
            (
                f"Accounting payment recorded: {amount}; "
                f"Payment date: {payment_date}; "
                f"Previous balance: {paid}; "
                f"New balance: {new_balance}; "
                f"Resulting Accounting status: {accounting_status}."
            )
        ))

        generate_clearance_records_with_cursor(cursor, term)

        connection.commit()

        return float(new_balance)

    except Exception:
        connection.rollback()
        raise

    finally:
        connection.close()

