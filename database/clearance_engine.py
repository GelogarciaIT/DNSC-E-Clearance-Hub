
from datetime import date

from .db import get_connection
from .holiday_service import calculate_clearance_deadline


# Clearance period agreed by the project team.
CLEARANCE_WORKING_DAYS = 10


def determine_overall_status(
    student_status,
    library_status,
    accounting_status,
    student_affairs_status
):
    """Determine the student's overall clearance status."""

    if student_status == "LOA":
        return "NOT_APPLICABLE"

    office_statuses = (
        library_status,
        accounting_status,
        student_affairs_status
    )

    if "HOLD" in office_statuses:
        return "HOLD"

    if "PENDING" in office_statuses:
        return "PENDING"

    return "CLEARED"


def generate_clearance_records_with_cursor(cursor, term):
    """Generate clearance records using an existing database cursor.

    This function does not commit, roll back, or close the connection.
    The caller controls the transaction.
    """

    students = cursor.execute("""
        SELECT student_no, status
        FROM students
    """).fetchall()

    for student_no, student_status in students:

        # GET LIBRARY STATUS
        library = cursor.execute("""
            SELECT clearance_status
            FROM library_records
            WHERE student_no = ? AND term = ?
        """, (student_no, term)).fetchone()

        library_status = library[0] if library else "PENDING"

        # GET ACCOUNTING STATUS
        accounting = cursor.execute("""
            SELECT balance
            FROM accounting_records
            WHERE student_no = ? AND term = ?
        """, (student_no, term)).fetchone()

        if accounting is None:
            accounting_status = "PENDING"
        elif accounting[0] > 0:
            accounting_status = "HOLD"
        else:
            accounting_status = "CLEARED"

        # GET STUDENT AFFAIRS STATUS
        affairs_clearance = cursor.execute("""
            SELECT clearance_status
            FROM student_affairs_clearances
            WHERE student_no = ? AND term = ?
        """, (student_no, term)).fetchone()

        outstanding_obligations = cursor.execute("""
            SELECT COUNT(*)
            FROM student_affairs_records
            WHERE student_no = ?
            AND term = ?
            AND status = 'OUTSTANDING'
        """, (student_no, term)).fetchone()[0]

        if outstanding_obligations > 0:
            student_affairs_status = "HOLD"
        elif affairs_clearance is None:
            student_affairs_status = "PENDING"
        else:
            student_affairs_status = affairs_clearance[0]

        # HANDLE LOA STUDENTS
        if student_status == "LOA":
            library_status = "NOT_APPLICABLE"
            accounting_status = "NOT_APPLICABLE"
            student_affairs_status = "NOT_APPLICABLE"

        # DETERMINE OVERALL STATUS
        overall_status = determine_overall_status(
            student_status,
            library_status,
            accounting_status,
            student_affairs_status
        )

        # GET EXISTING DEADLINE
        existing_record = cursor.execute("""
            SELECT clearance_deadline
            FROM clearance_records
            WHERE student_no = ? AND term = ?
        """, (student_no, term)).fetchone()

        existing_deadline = (
            existing_record[0] if existing_record else None
        )

        # ASSIGN OR PRESERVE DEADLINE
        if student_status == "LOA":
            clearance_deadline = None

        elif existing_deadline:
            clearance_deadline = existing_deadline

        else:
            clearance_deadline = calculate_clearance_deadline(
                date.today(),
                CLEARANCE_WORKING_DAYS
            ).isoformat()

        # SAVE CLEARANCE RECORD
        cursor.execute("""
            INSERT INTO clearance_records (
                student_no,
                term,
                library_status,
                accounting_status,
                student_affairs_status,
                overall_status,
                clearance_deadline
            )
            VALUES (?, ?, ?, ?, ?, ?, ?)

            ON CONFLICT(student_no, term) DO UPDATE SET
                library_status = excluded.library_status,
                accounting_status = excluded.accounting_status,
                student_affairs_status = excluded.student_affairs_status,
                overall_status = excluded.overall_status,
                clearance_deadline = excluded.clearance_deadline,
                updated_at = CURRENT_TIMESTAMP
        """, (
            student_no,
            term,
            library_status,
            accounting_status,
            student_affairs_status,
            overall_status,
            clearance_deadline
        ))

    print(
        f"Successfully generated clearance records "
        f"for {len(students)} students!"
    )

    return len(students)


def generate_clearance_records(term):
    """Generate or update clearance records for all students.

    Existing deadlines are preserved.
    Missing deadlines are assigned using 10 working days.
    LOA students have no clearance deadline.
    """

    connection = get_connection()

    try:
        cursor = connection.cursor()

        count = generate_clearance_records_with_cursor(
            cursor,
            term
        )

        connection.commit()

        return count

    except Exception:
        connection.rollback()
        raise

    finally:
        connection.close()
