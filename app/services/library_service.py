
from database.db import get_connection
from database.clearance_engine import generate_clearance_records_with_cursor


def get_library_records(term):
    """Retrieve Library records with student information."""

    connection = get_connection()

    try:
        cursor = connection.cursor()

        cursor.execute("""
            SELECT
                l.id,
                l.student_no,
                s.first_name,
                s.last_name,
                s.program,
                s.year_level,
                s.status,
                l.unreturned_books,
                l.unpaid_fines,
                l.clearance_status
            FROM library_records l
            JOIN students s
                ON l.student_no = s.student_no
            WHERE l.term = ?
            ORDER BY s.last_name, s.first_name
        """, (term,))

        return cursor.fetchall()

    finally:
        connection.close()


def update_library_record(
    record_id,
    unreturned_books,
    unpaid_fines,
    actor_user_id,
    actor_username,
    actor_role,
    actor_office
):
    """Update a Library record and save its audit entry."""

    if (
        isinstance(unreturned_books, bool)
        or not isinstance(unreturned_books, int)
        or unreturned_books < 0
    ):
        raise ValueError(
            "Unreturned books must be a non-negative integer."
        )

    if (
        isinstance(unpaid_fines, bool)
        or not isinstance(unpaid_fines, (int, float))
        or unpaid_fines < 0
    ):
        raise ValueError(
            "Unpaid fines must be a non-negative amount."
        )

    if unpaid_fines != unpaid_fines or unpaid_fines == float("inf"):
        raise ValueError("Invalid unpaid fines amount.")

    if unpaid_fines == float("-inf"):
        raise ValueError("Invalid unpaid fines amount.")

    connection = get_connection()

    try:
        cursor = connection.cursor()

        record = cursor.execute("""
            SELECT student_no, term
            FROM library_records
            WHERE id = ?
        """, (record_id,)).fetchone()

        if record is None:
            raise ValueError("Library record not found.")

        student_no, term = record

        clearance_status = (
            "HOLD"
            if unreturned_books > 0 or unpaid_fines > 0
            else "CLEARED"
        )

        cursor.execute("""
            UPDATE library_records
            SET
                unreturned_books = ?,
                unpaid_fines = ?,
                clearance_status = ?
            WHERE id = ?
        """, (
            unreturned_books,
            unpaid_fines,
            clearance_status,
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
            clearance_status,
            (
                f"Library record updated. "
                f"Unreturned books: {unreturned_books}; "
                f"Unpaid fines: {unpaid_fines}."
            )
        ))

        generate_clearance_records_with_cursor(cursor, term)

        connection.commit()

        return clearance_status

    except Exception:
        connection.rollback()
        raise

    finally:
        connection.close()
