
import csv
import json
import os
import re
import subprocess
import sys
import xml.etree.ElementTree as ET

from pathlib import Path
from datetime import datetime
from decimal import Decimal, InvalidOperation
from importers.registrar_client import fetch_registrar_students


# ==========================================
# 1. PROJECT PATHS
# ==========================================

PROJECT_ROOT = Path(__file__).resolve().parent.parent
STARTER_DIR = PROJECT_ROOT / "starter_kit"

XML_FILE = STARTER_DIR / "drop_folder" / "library_export_2026-11-20.xml"
VERIFIER_FILE = STARTER_DIR / "verify_manifest.py"

REJECT_FILE = PROJECT_ROOT / "rejects" / "library_rejects.csv"


# ==========================================
# 2. PROGRAM TRANSLATION
# ==========================================

PROGRAM_MAPPING = {
    "BSA": "AGRI",
    "BSED-MATH": "EDMATH",
    "BSCRIM": "CRIM",
    "BSIT": "IT",
    "BSIS": "IS"
}


# ==========================================
# 3. VERIFY MANIFEST
# ==========================================

def verify_library_manifest():

    if not os.environ.get("STARTER_HMAC_KEY"):
        raise RuntimeError("STARTER_HMAC_KEY is not configured.")

    result = subprocess.run(
        [
            sys.executable,
            str(VERIFIER_FILE),
            "drop_folder/library_export_2026-11-20.xml"
        ],
        cwd=STARTER_DIR,
        capture_output=True,
        text=True
    )

    print(result.stdout)

    if result.returncode != 0 or not result.stdout.startswith("OK "):
        raise RuntimeError("Manifest verification failed.")

    print("Security verification passed!")


# ==========================================
# 4. LOAD REGISTRAR STUDENTS
# ==========================================

def load_registrar_students():

    return fetch_registrar_students()


# ==========================================
# 5. LOAD LIBRARY XML
# ==========================================


def load_library_records():

    tree = ET.parse(XML_FILE)
    root = tree.getroot()

    # Approved XML structure
    allowed_root_attributes = {"exported", "branch"}
    allowed_borrower_attributes = {"card"}

    allowed_fields = {
        "name",
        "studentNo",
        "program",
        "yearLevel",
        "email",
        "lastBorrowed",
        "unreturnedBooks",
        "unpaidFines"
    }

    required_root = "borrowers"

    # Validate root element
    if root.tag != required_root:
        raise ValueError("Invalid Library XML root element.")

    # Validate root attributes
    if set(root.attrib.keys()) != allowed_root_attributes:
        raise ValueError("Invalid Library XML root attributes.")

    records = []

    for borrower in root:

        # Only borrower elements are allowed
        if borrower.tag != "borrower":
            raise ValueError(
                f"Unsupported Library XML element: {borrower.tag}"
            )

        # Validate borrower attributes
        if set(borrower.attrib.keys()) != allowed_borrower_attributes:
            raise ValueError("Invalid borrower XML attributes.")

        # Validate child elements
        child_tags = [child.tag for child in borrower]

        if (
            len(child_tags) != len(allowed_fields)
            or len(child_tags) != len(set(child_tags))
            or set(child_tags) != allowed_fields
        ):
            raise ValueError(
                "Invalid borrower XML fields."
            )

                # Reject nested elements and attributes inside approved fields
        for child in borrower:

            if child.attrib or len(child) > 0:
                raise ValueError(
                    "Nested elements or attributes are not allowed "
                    "inside borrower fields."
                )

        record = {
            "card": borrower.get("card"),
            "name": borrower.findtext("name"),
            "studentNo": borrower.findtext("studentNo"),
            "program": borrower.findtext("program"),
            "yearLevel": borrower.findtext("yearLevel"),
            "email": borrower.findtext("email"),
            "lastBorrowed": borrower.findtext("lastBorrowed"),
            "unreturnedBooks": borrower.findtext("unreturnedBooks"),
            "unpaidFines": borrower.findtext("unpaidFines")
        }

        records.append(record)

    print("Library records loaded:", len(records))

    return records



# ==========================================
# 6. VALIDATE LIBRARY RECORDS
# ==========================================


def validate_borrower(record, registrar_students, seen_students):

    errors = []

    card = (record.get("card") or "").strip()
    student_no = (record.get("studentNo") or "").strip()
    name = (record.get("name") or "").strip()
    program = (record.get("program") or "").strip()
    email = (record.get("email") or "").strip()
    last_borrowed = (record.get("lastBorrowed") or "").strip()

    # Library card validation
    if not re.fullmatch(r"LIB-\d{4}", card):
        errors.append("Invalid Library card format")

    # Student number format
    if not re.fullmatch(r"\d{4}-\d{5}", student_no):
        errors.append("Invalid student number format")

    # Duplicate student detection
    if student_no:
        if student_no in seen_students:
            errors.append("Duplicate student in Library XML")
        else:
            seen_students.add(student_no)

    # Name validation
    if "," not in name:
        errors.append("Invalid name format: comma is missing")

    # Registrar lookup
    registrar_student = registrar_students.get(student_no)

    if not registrar_student and re.fullmatch(r"\d{4}-\d{5}", student_no):
        errors.append("Student not found in Registrar masterlist")

    # Program translation
    registrar_program = PROGRAM_MAPPING.get(program)

    if not registrar_program:
        errors.append("Unknown Library program code")
    elif registrar_student:
        if registrar_program != registrar_student["program_code"]:
            errors.append("Program does not match Registrar record")

    # Year level: valid college levels are 1 to 4
    try:
        year_level = int(record.get("yearLevel"))

        if year_level < 1 or year_level > 4:
            errors.append("Invalid year level: expected 1 to 4")

    except (ValueError, TypeError):
        errors.append("Year level must be an integer")

    # Email
    if not re.fullmatch(r"[^@\s]+@[^@\s]+\.[^@\s]+", email):
        errors.append("Invalid email address")

    # Date validation
    try:
        datetime.strptime(last_borrowed, "%m/%d/%Y")
    except (ValueError, TypeError):
        errors.append("Invalid date: expected MM/DD/YYYY")

    # Unreturned books
    try:
        books = int(record.get("unreturnedBooks"))

        if books < 0:
            errors.append("Unreturned books cannot be negative")

    except (ValueError, TypeError):
        errors.append("Invalid unreturned book count")

    # Fine validation
    try:
        fine = Decimal(str(record.get("unpaidFines")))

        if not fine.is_finite() or fine < 0:
            errors.append("Fine cannot be negative or non-finite")

    except (InvalidOperation, TypeError):
        errors.append("Invalid fine amount")

    return errors, registrar_student



# ==========================================
# 7. SAVE REJECTED RECORDS
# ==========================================

def write_reject_log(rejected_records):

    REJECT_FILE.parent.mkdir(parents=True, exist_ok=True)

    fieldnames = [
        "import_timestamp",
        "card",
        "studentNo",
        "name",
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

        for record in rejected_records:
            writer.writerow({
                "import_timestamp": import_timestamp,
                "card": record.get("card", ""),
                "studentNo": record.get("studentNo", ""),
                "name": record.get("name", ""),
                "rejection_reason": record.get("rejection_reason", "")
            })

    print("Rejection log updated:", REJECT_FILE)

    
# ==========================================
# 8. SAVE ACCEPTED RECORDS
# ==========================================

def save_accepted_records(accepted_records):

    staging_folder = PROJECT_ROOT / "staging"
    staging_folder.mkdir(parents=True, exist_ok=True)

    output_file = staging_folder / "library_accepted.json"

    with open(output_file, "w", encoding="utf-8") as file:
        json.dump(
            accepted_records,
            file,
            indent=4,
            ensure_ascii=False
        )

    print("Accepted records saved:", output_file)


# ==========================================
# 9. MAIN IMPORT PROCESS
# ==========================================

def main():

    try:
        # Always verify before processing records.
        verify_library_manifest()

        registrar_students = load_registrar_students()
        library_records = load_library_records()

        accepted_records = []
        rejected_records = []
        seen_students = set()

        for record in library_records:

            errors, registrar_student = validate_borrower(
                record,
                registrar_students,
                seen_students
            )

            if errors:

                rejected_records.append({
                    "card": record["card"],
                    "studentNo": record["studentNo"],
                    "name": record["name"],
                    "rejection_reason": "; ".join(errors)
                })

            else:

                accepted_records.append(record)

                if registrar_student["status"] == "LOA":
                    print(
                        "LOA student:",
                        record["studentNo"],
                        "- holds remain visible; clearance is NOT APPLICABLE."
                    )

        write_reject_log(rejected_records)
        save_accepted_records(accepted_records)

        print("\n========== IMPORT SUMMARY ==========")
        print("Total Library records:", len(library_records))
        print("Accepted records:", len(accepted_records))
        print("Rejected records:", len(rejected_records))
        print("====================================")

    except Exception as error:
        print("IMPORT FAILED:", error)
        raise


if __name__ == "__main__":
    main()
