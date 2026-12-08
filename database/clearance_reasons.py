
from .db import get_connection
from .clearance_engine import determine_overall_status


def get_clearance_details(student_no, term):
    """Retrieve current clearance statuses and explain their reasons."""

    connection = get_connection()

    try:
        cursor = connection.cursor()

        # 1. Get student information
        student = cursor.execute("""
            SELECT student_no, first_name, last_name, status
            FROM students
            WHERE student_no = ?
        """, (student_no,)).fetchone()

        if student is None:
            return None

        student_no, first_name, last_name, student_status = student

        # 2. Confirm that a clearance record exists
        clearance = cursor.execute("""
            SELECT id
            FROM clearance_records
            WHERE student_no = ? AND term = ?
        """, (student_no, term)).fetchone()

        if clearance is None:
            return None

        # 3. Get CURRENT Library status
        library = cursor.execute("""
            SELECT
                clearance_status,
                unreturned_books,
                unpaid_fines
            FROM library_records
            WHERE student_no = ? AND term = ?
        """, (student_no, term)).fetchone()

        library_status = library[0] if library else "PENDING"

        # 4. Get CURRENT Accounting status
        accounting = cursor.execute("""
            SELECT balance
            FROM accounting_records
            WHERE student_no = ? AND term = ?
        """, (student_no, term)).fetchone()

        if accounting is None:
            accounting_status = "PENDING"
        elif float(accounting[0]) > 0:
            accounting_status = "HOLD"
        else:
            accounting_status = "CLEARED"

        # 5. Get CURRENT Student Affairs status
        affairs_clearance = cursor.execute("""
            SELECT clearance_status
            FROM student_affairs_clearances
            WHERE student_no = ? AND term = ?
        """, (student_no, term)).fetchone()

        affairs_records = cursor.execute("""
            SELECT obligation_type, description
            FROM student_affairs_records
            WHERE student_no = ?
              AND term = ?
              AND status = 'OUTSTANDING'
        """, (student_no, term)).fetchall()

        if affairs_records:
            student_affairs_status = "HOLD"
        elif affairs_clearance is None:
            student_affairs_status = "PENDING"
        else:
            student_affairs_status = affairs_clearance[0]

        # 6. Handle LOA students
        if student_status == "LOA":
            library_status = "NOT_APPLICABLE"
            accounting_status = "NOT_APPLICABLE"
            student_affairs_status = "NOT_APPLICABLE"

        # 7. Calculate CURRENT overall status
        overall_status = determine_overall_status(
            student_status,
            library_status,
            accounting_status,
            student_affairs_status
        )

        reasons = {
            "library": [],
            "accounting": [],
            "student_affairs": [],
            "overall": []
        }

        # 8. Explain Library status
        if student_status == "LOA":
            reasons["library"].append(
                "Active Library clearance is not applicable while the student is on LOA."
            )

        elif library is None:
            reasons["library"].append(
                "Library record is currently unavailable."
            )

        else:
            _, books, fines = library

            if books > 0:
                reasons["library"].append(
                    f"{books} unreturned book(s)."
                )

            if fines > 0:
                reasons["library"].append(
                    f"Unpaid Library fines: PHP {fines:.2f}."
                )

            if library_status == "HOLD" and books == 0 and fines == 0:
                reasons["library"].append(
                    "Library has placed a clearance hold."
                )

            if library_status == "CLEARED" and books == 0 and fines == 0:
                reasons["library"].append(
                    "No outstanding Library obligations."
                )

            if library_status == "PENDING":
                reasons["library"].append(
                    "Library clearance is pending."
                )

        # 9. Explain Accounting status
        if student_status == "LOA":
            reasons["accounting"].append(
                "Active Accounting clearance is not applicable while the student is on LOA."
            )

        elif accounting is None:
            reasons["accounting"].append(
                "Accounting record is currently unavailable."
            )

        elif float(accounting[0]) > 0:
            reasons["accounting"].append(
                f"Outstanding Accounting balance: PHP {accounting[0]:.2f}."
            )

        else:
            reasons["accounting"].append(
                "No outstanding Accounting balance."
            )

        # 10. Explain Student Affairs status
        if student_status == "LOA":
            reasons["student_affairs"].append(
                "Active Student Affairs clearance is not applicable while the student is on LOA."
            )

        elif affairs_records:
            for obligation_type, description in affairs_records:
                reasons["student_affairs"].append(
                    f"{obligation_type}: {description}"
                )

        elif student_affairs_status == "PENDING":
            reasons["student_affairs"].append(
                "Student Affairs clearance has not yet been reviewed."
            )

        elif student_affairs_status == "HOLD":
            reasons["student_affairs"].append(
                "Student Affairs has placed a clearance hold."
            )

        elif student_affairs_status == "CLEARED":
            reasons["student_affairs"].append(
                "No outstanding Student Affairs obligations."
            )

        # 11. Explain overall clearance
        if student_status == "LOA":
            reasons["overall"].append(
                "Student is on Leave of Absence. Active clearance is not applicable."
            )

        elif overall_status == "HOLD":
            reasons["overall"].append(
                "One or more offices have outstanding obligations."
            )

        elif overall_status == "PENDING":
            reasons["overall"].append(
                "One or more office records are incomplete or unavailable."
            )

        elif overall_status == "CLEARED":
            reasons["overall"].append(
                "All required offices have cleared the student."
            )

        return {
            "student_no": student_no,
            "name": f"{first_name} {last_name}",
            "term": term,

            "library_status": library_status,
            "library_reasons": reasons["library"],

            "accounting_status": accounting_status,
            "accounting_reasons": reasons["accounting"],

            "student_affairs_status": student_affairs_status,
            "student_affairs_reasons": reasons["student_affairs"],

            "overall_status": overall_status,
            "overall_reasons": reasons["overall"]
        }

    finally:
        connection.close()
