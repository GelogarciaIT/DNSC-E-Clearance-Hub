
# ==========================================
# DNSC E-CLEARANCE HUB
# ACCOUNTING CSV IMPORTER
# ==========================================

import csv
import json
import os
import re
import subprocess
import sys

from pathlib import Path
from datetime import datetime, date
from decimal import Decimal, InvalidOperation
from importers.registrar_client import fetch_registrar_students


# ==========================================
# 1. PROJECT FILE PATHS
# ==========================================

PROJECT_ROOT = Path(__file__).resolve().parent.parent

STARTER_DIR = PROJECT_ROOT / "starter_kit"

CSV_FILE = (
    STARTER_DIR
    / "drop_folder"
    / "accounting_balances_2026-11-20.csv"
)

VERIFIER_FILE = STARTER_DIR / "verify_manifest.py"

REJECT_FILE = PROJECT_ROOT / "rejects" / "accounting_rejects.csv"

STAGING_FILE = PROJECT_ROOT / "staging" / "accounting_accepted.json"


# ==========================================
# 2. VERIFY ACCOUNTING MANIFEST
# ==========================================

def verify_accounting_manifest():

    hmac_key = os.environ.get("STARTER_HMAC_KEY")

    if not hmac_key:
        print("ERROR: STARTER_HMAC_KEY is not set.")
        return False

    command = [
        sys.executable,
        str(VERIFIER_FILE),
        "drop_folder/accounting_balances_2026-11-20.csv"
    ]

    result = subprocess.run(
        command,
        cwd=STARTER_DIR,
        capture_output=True,
        text=True,
        env=os.environ.copy()
    )

    print(result.stdout)

    if result.returncode != 0:
        print("ERROR: Accounting security verification failed.")
        print(result.stderr)
        return False

    if not result.stdout.startswith("OK "):
        print("ERROR: Unexpected verification result.")
        return False

    print("Accounting security verification passed!")
    return True


# ==========================================
# 3. LOAD REGISTRAR MASTERLIST
# ==========================================

def load_registrar_students():

    return fetch_registrar_students()


# ==========================================
# 4. LOAD ACCOUNTING CSV RECORDS
# ==========================================


def load_accounting_records():

    accounting_records = []

    allowed_headers = [
        "StudentNo",
        "Name",
        "Term",
        "Assessed",
        "Paid",
        "Balance",
        "LastPaymentDate"
    ]

    with open(CSV_FILE, "r", encoding="utf-8-sig", newline="") as file:

        reader = csv.DictReader(file)

        actual_headers = reader.fieldnames

        # Reject missing, additional, or duplicate columns
        if (
            actual_headers is None
            or len(actual_headers) != len(allowed_headers)
            or len(actual_headers) != len(set(actual_headers))
            or set(actual_headers) != set(allowed_headers)
        ):
            raise ValueError(
                "Invalid Accounting CSV headers. "
                f"Expected: {allowed_headers}. "
                f"Received: {actual_headers}."
            )

        for row in reader:

            # Capture the original CSV line number
            source_row = reader.line_num

            # Reject rows with missing or extra values
            if None in row or any(value is None for value in row.values()):
                raise ValueError(
                    "Accounting CSV contains an invalid row structure."
                )

            row["_source_row"] = source_row

            accounting_records.append(row)

    print("Accounting records loaded:", len(accounting_records))

    return accounting_records



# ==========================================
# 5. VALIDATE ACCOUNTING RECORDS
# ==========================================


def validate_accounting_record(record, registrar_students, seen_students):

    errors = []

    # Safely read text fields
    student_no = record.get("StudentNo")
    name = record.get("Name")
    term = record.get("Term")
    payment_date = record.get("LastPaymentDate")

    if not isinstance(student_no, str):
        student_no = ""
        errors.append("Invalid student number")

    if not isinstance(name, str):
        name = ""
        errors.append("Invalid student name")

    if not isinstance(term, str):
        term = ""
        errors.append("Invalid accounting term")

    if not isinstance(payment_date, str):
        payment_date = ""
        errors.append("Invalid payment date field")

    student_no = student_no.strip()
    name = name.strip()
    term = term.strip()
    payment_date = payment_date.strip()

    # Student number format
    if not re.fullmatch(r"\d{4}-\d{5}", student_no):
        errors.append("Invalid student number format")

    # Duplicate student detection
    if student_no:
        if student_no in seen_students:
            errors.append("Duplicate student in Accounting CSV")
        else:
            seen_students.add(student_no)

    # Registrar masterlist lookup
    student = registrar_students.get(student_no)

    if not student:
        errors.append("Student not found in Registrar masterlist")

    # Student name validation
    if student:
        expected_name = (
            student["last_name"] + ", " + student["first_name"]
        ).strip().lower()

        if name.lower() != expected_name:
            errors.append("Student name does not match Registrar")

    # Accounting term validation
    if not re.fullmatch(r"[12]S \d{4}-\d{4}", term):
        errors.append("Invalid accounting term format")

    # Validate monetary values
    amounts = {}

    for field in ["Assessed", "Paid", "Balance"]:
        raw_value = record.get(field)

        try:
            if not isinstance(raw_value, str):
                raise InvalidOperation

            value = Decimal(raw_value.replace(",", "").strip())

            if not value.is_finite() or value < 0:
                errors.append(f"Invalid {field} amount")
            else:
                amounts[field] = value

        except (InvalidOperation, ValueError, AttributeError):
            errors.append(f"Invalid {field} amount")

    # Check balance calculation
    if len(amounts) == 3:

        if amounts["Assessed"] - amounts["Paid"] != amounts["Balance"]:
            errors.append("Balance does not match Assessed minus Paid")

        if amounts["Paid"] > amounts["Assessed"]:
            errors.append("Paid amount exceeds Assessed amount")

    # Validate payment date
    if payment_date:
        try:
            parsed_date = datetime.strptime(
                payment_date, "%Y-%m-%d"
            ).date()

            if parsed_date > date.today():
                errors.append("Payment date is in the future")

        except ValueError:
            errors.append("Invalid payment date")

    return errors, student



# ==========================================
# 6. SAVE REJECTED ACCOUNTING RECORDS
# ==========================================

def write_reject_log(rejected_records):

    REJECT_FILE.parent.mkdir(parents=True, exist_ok=True)

    fieldnames = [
        "import_timestamp",
        "source_row",
        "StudentNo",
        "Name",
        "rejection_reason"
    ]

    file_exists = REJECT_FILE.exists()
    write_header = (
        not file_exists or REJECT_FILE.stat().st_size == 0
    )

    import_timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

    with open(REJECT_FILE, "a", newline="", encoding="utf-8") as file:

        writer = csv.DictWriter(
            file,
            fieldnames=fieldnames
        )

        if write_header:
            writer.writeheader()

        for item in rejected_records:
            writer.writerow({
                "import_timestamp": import_timestamp,
                "source_row": item.get("source_row", ""),
                "StudentNo": item["record"].get("StudentNo", ""),
                "Name": item["record"].get("Name", ""),
                "rejection_reason": "; ".join(item["errors"])
            })

    print("Rejection log updated:", REJECT_FILE)


# ==========================================
# 7. SAVE ACCEPTED ACCOUNTING RECORDS
# ==========================================

def save_accepted_records(accepted_records):

    STAGING_FILE.parent.mkdir(parents=True, exist_ok=True)

    with open(STAGING_FILE, "w", encoding="utf-8") as file:

        json.dump(
            accepted_records,
            file,
            indent=4,
            ensure_ascii=False
        )

    print("Accepted records saved:", STAGING_FILE)


# ==========================================
# 8. MAIN ACCOUNTING IMPORT PROCESS
# ==========================================

def main():

    try:

        # Verify file signature before importing
        if not verify_accounting_manifest():
            raise RuntimeError("Accounting security verification failed.")

        registrar_students = load_registrar_students()

        accounting_records = load_accounting_records()

        accepted_records = []
        rejected_records = []

        seen_students = set()

        # Validate every Accounting record
        for record in accounting_records:

            errors, student = validate_accounting_record(
                record,
                registrar_students,
                seen_students
            )

            if errors:

                rejected_records.append({
                    "source_row": record.get("_source_row", ""),
                    "record": record,
                    "errors": errors
                })

            else:

                accepted_record = {
                    key: value
                    for key, value in record.items()
                    if key != "_source_row"
                }

                accepted_records.append(accepted_record)

        # Save accepted and rejected records
        write_reject_log(rejected_records)

        save_accepted_records(accepted_records)

        # Display import summary
        print("\n========== ACCOUNTING IMPORT SUMMARY ==========")

        print("Total Accounting records:", len(accounting_records))

        print("Accepted records:", len(accepted_records))

        print("Rejected records:", len(rejected_records))

        print("================================================")

    except Exception as error:

        print("IMPORT FAILED:", error)

        raise


if __name__ == "__main__":
    main()
