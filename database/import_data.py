
import json
from pathlib import Path

from .db import get_connection


# Get the main project directory
PROJECT_ROOT = Path(__file__).resolve().parent.parent

# Registrar student data
REGISTRAR_FILE = PROJECT_ROOT / "starter_kit" / "registrar_students.json"

ACTIVE_CLEARANCE_TERM = "1S 2026-2027"


def load_registrar_students():
    """Load student records from the Registrar JSON file."""

    with open(REGISTRAR_FILE, "r", encoding="utf-8") as file:
        data = json.load(file)

    students = data["students"]

    if not isinstance(students, list):
        raise ValueError("Registrar students data must be a list.")

    print(f"Registrar students loaded: {len(students)}")

    return students


# ==========================================
# TRANSACTION-AWARE INSERTION FUNCTIONS
# ==========================================

def insert_registrar_records_with_cursor(cursor, students):
    """Insert or update Registrar students using an existing cursor."""

    for student in students:
        cursor.execute("""
            INSERT INTO students (
                student_no,
                first_name,
                last_name,
                program,
                year_level,
                email,
                status
            )
            VALUES (?, ?, ?, ?, ?, ?, ?)

            ON CONFLICT(student_no) DO UPDATE SET
                first_name = excluded.first_name,
                last_name = excluded.last_name,
                program = excluded.program,
                year_level = excluded.year_level,
                email = excluded.email,
                status = excluded.status
        """, (
            student["student_id"],
            student["first_name"],
            student["last_name"],
            student["program_code"],
            student["year_level"],
            student["email"],
            student["status"]
        ))

    print(f"Registrar records processed: {len(students)}")

    return len(students)


def insert_library_records_with_cursor(cursor, records):
    """Insert or update Library records using an existing cursor."""

    for record in records:
        student_no = record["studentNo"]
        unreturned_books = int(record["unreturnedBooks"])
        unpaid_fines = float(record["unpaidFines"])

        if unreturned_books > 0 or unpaid_fines > 0:
            clearance_status = "HOLD"
        else:
            clearance_status = "CLEARED"

        cursor.execute("""
            INSERT INTO library_records (
                student_no,
                term,
                unreturned_books,
                unpaid_fines,
                clearance_status
            )
            VALUES (?, ?, ?, ?, ?)

            ON CONFLICT(student_no, term) DO UPDATE SET
                unreturned_books = excluded.unreturned_books,
                unpaid_fines = excluded.unpaid_fines,
                clearance_status = excluded.clearance_status
        """, (
            student_no,
            ACTIVE_CLEARANCE_TERM,
            unreturned_books,
            unpaid_fines,
            clearance_status
        ))

    print(f"Library records processed: {len(records)}")

    return len(records)


def insert_accounting_records_with_cursor(cursor, records):
    """Insert or update Accounting records using an existing cursor."""

    for record in records:
        cursor.execute("""
            INSERT INTO accounting_records (
                student_no,
                term,
                assessed,
                paid,
                balance,
                last_payment_date
            )
            VALUES (?, ?, ?, ?, ?, ?)

            ON CONFLICT(student_no, term) DO UPDATE SET
                assessed = excluded.assessed,
                paid = excluded.paid,
                balance = excluded.balance,
                last_payment_date = excluded.last_payment_date
        """, (
            record["StudentNo"],
            record["Term"],
            float(record["Assessed"].replace(",", "")),
            float(record["Paid"].replace(",", "")),
            float(record["Balance"].replace(",", "")),
            record["LastPaymentDate"]
        ))

    print(f"Accounting records processed: {len(records)}")

    return len(records)


# ==========================================
# ORIGINAL PUBLIC FUNCTIONS
# ==========================================

def insert_registrar_students(students):
    """Insert or update Registrar students in SQLite."""

    connection = get_connection()

    try:
        cursor = connection.cursor()

        insert_registrar_records_with_cursor(cursor, students)

        connection.commit()

    except Exception:
        connection.rollback()
        raise

    finally:
        connection.close()


def insert_library_records(records):
    """Insert or update Library records in SQLite."""

    connection = get_connection()

    try:
        cursor = connection.cursor()

        insert_library_records_with_cursor(cursor, records)

        connection.commit()

    except Exception:
        connection.rollback()
        raise

    finally:
        connection.close()


def insert_accounting_records(records):
    """Insert or update Accounting records in SQLite."""

    connection = get_connection()

    try:
        cursor = connection.cursor()

        insert_accounting_records_with_cursor(cursor, records)

        connection.commit()

    except Exception:
        connection.rollback()
        raise

    finally:
        connection.close()
