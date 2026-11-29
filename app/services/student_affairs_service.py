import re
from database.db import get_connection
from database.clearance_engine import generate_clearance_records_with_cursor


def get_student_affairs_records(term):
    """Retrieve students and their Student Affairs obligations."""

    connection = get_connection()

    try:
        cursor = connection.cursor()

        cursor.execute("""
            SELECT
                s.student_no,
                s.first_name,
                s.last_name,
                s.program,
                s.year_level,
                s.status,
                COUNT(
                    CASE
                        WHEN r.status = 'OUTSTANDING' THEN 1
                    END
                ) AS outstanding_count
            FROM students s
            LEFT JOIN student_affairs_records r
                ON s.student_no = r.student_no
                AND r.term = ?
            GROUP BY
                s.student_no,
                s.first_name,
                s.last_name,
                s.program,
                s.year_level,
                s.status
            ORDER BY s.last_name, s.first_name
        """, (term,))

        return cursor.fetchall()

    finally:
        connection.close()



def add_student_affairs_obligation(
    student_no,
    term,
    obligation_type,
    description,
    actor_user_id,
    actor_username,
    actor_role,
    actor_office
):
    """Record a new Student Affairs obligation and audit the action."""

    allowed_types = ("ORGANIZATION", "EQUIPMENT")

    obligation_type = obligation_type.strip().upper()
    description = description.strip()

    if not re.fullmatch(r"\d{4}-\d{5}", student_no):
        raise ValueError("Invalid student number format.")

    if obligation_type not in allowed_types:
        raise ValueError("Invalid obligation type.")

    if not description:
        raise ValueError("Obligation description is required.")

    if len(description) > 500:
        raise ValueError(
            "Obligation description must not exceed 500 characters."
        )

    connection = get_connection()

    try:
        cursor = connection.cursor()

        student = cursor.execute("""
            SELECT student_no
            FROM students
            WHERE student_no = ?
        """, (student_no,)).fetchone()

        if student is None:
            raise ValueError("Student not found.")

        cursor.execute("""
            INSERT INTO student_affairs_records (
                student_no,
                term,
                obligation_type,
                description,
                status
            )
            VALUES (?, ?, ?, ?, 'OUTSTANDING')
        """, (
            student_no,
            term,
            obligation_type,
            description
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
            "HOLD",
            (
                f"Student Affairs obligation created. "
                f"Type: {obligation_type}; "
                f"Description: {description}."
            )
        ))

        generate_clearance_records_with_cursor(cursor, term)

        connection.commit()

        return True

    except Exception:
        connection.rollback()
        raise

    finally:
        connection.close()




def clear_student_affairs_obligation(
    record_id,
    actor_user_id,
    actor_username,
    actor_role,
    actor_office
):
    """Clear a Student Affairs obligation and audit the action."""

    connection = get_connection()

    try:
        cursor = connection.cursor()

        record = cursor.execute("""
            SELECT student_no, term, obligation_type, description
            FROM student_affairs_records
            WHERE id = ?
            AND status = 'OUTSTANDING'
        """, (record_id,)).fetchone()

        if record is None:
            raise ValueError(
                "Obligation not found or already cleared."
            )

        student_no, term, obligation_type, description = record

        cursor.execute("""
            UPDATE student_affairs_records
            SET
                status = 'CLEARED',
                updated_at = CURRENT_TIMESTAMP
            WHERE id = ?
            AND status = 'OUTSTANDING'
        """, (record_id,))

        if cursor.rowcount == 0:
            raise ValueError(
                "Obligation not found or already cleared."
            )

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
                f"Student Affairs obligation cleared. "
                f"Type: {obligation_type}; "
                f"Description: {description}."
            )
        ))

        generate_clearance_records_with_cursor(cursor, term)

        connection.commit()

        return True

    except Exception:
        connection.rollback()
        raise

    finally:
        connection.close()



def review_student_affairs_clearance(
    student_no,
    term,
    actor_user_id,
    actor_username,
    actor_role,
    actor_office
):
    """Approve Student Affairs clearance and audit the decision."""

    connection = get_connection()

    try:
        cursor = connection.cursor()

        student = cursor.execute("""
            SELECT status
            FROM students
            WHERE student_no = ?
        """, (student_no,)).fetchone()

        if student is None:
            raise ValueError("Student not found.")

        if student[0] != "ENROLLED":
            raise ValueError(
                "Only enrolled students can receive clearance approval."
            )

        outstanding = cursor.execute("""
            SELECT COUNT(*)
            FROM student_affairs_records
            WHERE student_no = ?
            AND term = ?
            AND status = 'OUTSTANDING'
        """, (student_no, term)).fetchone()[0]

        if outstanding > 0:
            raise ValueError(
                "Cannot approve clearance. Outstanding obligations remain."
            )

        cursor.execute("""
            INSERT INTO student_affairs_clearances (
                student_no,
                term,
                clearance_status,
                reviewed_at,
                updated_at
            )
            VALUES (?, ?, 'CLEARED', CURRENT_TIMESTAMP, CURRENT_TIMESTAMP)

            ON CONFLICT(student_no, term) DO UPDATE SET
                clearance_status = 'CLEARED',
                reviewed_at = CURRENT_TIMESTAMP,
                updated_at = CURRENT_TIMESTAMP
        """, (student_no, term))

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
            "CLEARED",
            "Student Affairs clearance officially approved."
        ))

        generate_clearance_records_with_cursor(cursor, term)

        connection.commit()

        return True

    except Exception:
        connection.rollback()
        raise

    finally:
        connection.close()


def get_student_affairs_obligations(term):
    """Retrieve individual Student Affairs obligations."""

    connection = get_connection()

    try:
        cursor = connection.cursor()

        cursor.execute("""
            SELECT
                r.id,
                r.student_no,
                s.first_name,
                s.last_name,
                r.obligation_type,
                r.description,
                r.status
            FROM student_affairs_records r
            JOIN students s
                ON r.student_no = s.student_no
            WHERE r.term = ?
            ORDER BY r.status, s.last_name, s.first_name
        """, (term,))

        return cursor.fetchall()

    finally:
        connection.close()