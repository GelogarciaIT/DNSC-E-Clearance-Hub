
# ==========================================
# DNSC E-CLEARANCE HUB
# AUTOMATED IMPORT PROCESSOR
# Requirement: R1
# ==========================================

import os
import sys
import json
import shutil
import subprocess
from pathlib import Path
from datetime import datetime
from dotenv import load_dotenv

PROJECT_ROOT = Path(__file__).resolve().parent
load_dotenv(PROJECT_ROOT / ".env")

from database.db import get_connection
from database.import_data import (
    ACTIVE_CLEARANCE_TERM,
    insert_registrar_records_with_cursor,
    insert_library_records_with_cursor,
    insert_accounting_records_with_cursor
)
from database.clearance_engine import (
    generate_clearance_records_with_cursor
)
from importers.registrar_client import fetch_registrar_students

from starter_kit.verify_manifest import verify_manifest


# ==========================================
# 1. PROJECT PATHS
# ==========================================

DROP_FOLDER = PROJECT_ROOT / "starter_kit" / "drop_folder"
STAGING_FOLDER = PROJECT_ROOT / "staging"
ARCHIVE_FOLDER = PROJECT_ROOT / "archive"
LOG_FOLDER = PROJECT_ROOT / "logs"

IMPORTERS = {
    "Library": PROJECT_ROOT / "importers" / "library_importer.py",
    "Accounting": PROJECT_ROOT / "importers" / "accounting_importer.py"
}

STAGING_FILES = {
    "Library": STAGING_FOLDER / "library_accepted.json",
    "Accounting": STAGING_FOLDER / "accounting_accepted.json"
}

STAGING_ALLOWED_FIELDS = {
    "Library": {
        "card",
        "email",
        "lastBorrowed",
        "name",
        "program",
        "studentNo",
        "unpaidFines",
        "unreturnedBooks",
        "yearLevel"
    },

    "Accounting": {
        "Assessed",
        "Balance",
        "LastPaymentDate",
        "Name",
        "Paid",
        "StudentNo",
        "Term"
    }
}

SOURCE_FILES = {
    "Library": [
        "library_export_2026-11-20.xml",
        "library_export_2026-11-20.xml.manifest.json"
    ],
    "Accounting": [
        "accounting_balances_2026-11-20.csv",
        "accounting_balances_2026-11-20.csv.manifest.json"
    ]
}


# ==========================================
# 2. CREATE REQUIRED FOLDERS
# ==========================================

ARCHIVE_FOLDER.mkdir(parents=True, exist_ok=True)
LOG_FOLDER.mkdir(parents=True, exist_ok=True)


# ==========================================
# 3. LOGGING
# ==========================================

timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")

LOG_FILE = LOG_FOLDER / f"import_log_{timestamp}.txt"


def write_log(message):
    timestamp_text = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

    log_message = f"[{timestamp_text}] {message}"

    print(log_message)

    with open(LOG_FILE, "a", encoding="utf-8") as file:
        file.write(log_message + "\n")

# ==========================================
# 3.5. READ VERIFIED MANIFEST NONCES
# ==========================================

def get_manifest_nonces():

    manifest_nonces = []

    for office, filenames in SOURCE_FILES.items():

        source_filename = filenames[0]
        source_path = DROP_FOLDER / source_filename

        # Reverify the manifest and retrieve validated data.
        manifest = verify_manifest(source_path)

        manifest_nonces.append({
            "nonce": manifest["nonce"],
            "office": office,
            "manifest_file": filenames[1]
        })

    return manifest_nonces


# ==========================================
# 4. RUN INDIVIDUAL IMPORTER
# ==========================================


def run_importer(office, importer_path):

    write_log(f"Starting {office} import.")

    if not importer_path.exists():
        write_log(f"FAILED: {office} importer not found.")
        return False

    env = os.environ.copy()

    existing_pythonpath = env.get("PYTHONPATH", "")

    env["PYTHONPATH"] = (
        str(PROJECT_ROOT)
        if not existing_pythonpath
        else str(PROJECT_ROOT) + os.pathsep + existing_pythonpath
    )

    result = subprocess.run(
        [sys.executable, str(importer_path)],
        cwd=PROJECT_ROOT,
        capture_output=True,
        text=True,
        env=env
    )

    if result.stdout:
        for line in result.stdout.splitlines():
            write_log(line)

    if result.stderr:
        for line in result.stderr.splitlines():
            write_log(line)

    if result.returncode != 0:
        write_log(
            f"FAILED: {office} importer exited "
            f"with code {result.returncode}."
        )
        return False

    write_log(f"SUCCESS: {office} staging completed.")

    return True



# ==========================================
# 5. LOAD ACCEPTED STAGING RECORDS
# ==========================================


def load_staging_records(office, staging_path):

    if office not in STAGING_ALLOWED_FIELDS:
        raise ValueError(f"Unsupported staging office: {office}")

    if not staging_path.is_file():
        raise FileNotFoundError(
            f"{office} staging file not found: {staging_path}"
        )

    with open(staging_path, "r", encoding="utf-8") as file:
        records = json.load(file)

    if not isinstance(records, list):
        raise ValueError(
            f"{office} staging data must contain a JSON list."
        )

    allowed_fields = STAGING_ALLOWED_FIELDS[office]

    for index, record in enumerate(records, start=1):

        if not isinstance(record, dict):
            raise ValueError(
                f"{office} staging record {index} is invalid."
            )

        actual_fields = set(record.keys())

        if actual_fields != allowed_fields:
            raise ValueError(
                f"{office} staging record {index} contains "
                "unsupported or missing fields."
            )

    write_log(
        f"{office} accepted staging records loaded: {len(records)}"
    )

    return records



# ==========================================
# 6. IMPORT ALL RECORDS IN ONE TRANSACTION
# ==========================================

def import_all_records():

    write_log("Fetching Registrar students through the API.")

    registrar_data = fetch_registrar_students()

    if not isinstance(registrar_data, dict):
        raise ValueError(
            "Registrar API did not return the expected student dictionary."
        )

    registrar_students = list(registrar_data.values())

    library_records = load_staging_records(
        "Library",
        STAGING_FILES["Library"]
    )

    accounting_records = load_staging_records(
        "Accounting",
        STAGING_FILES["Accounting"]
    )

    # Verify Accounting records use the active clearance term.
    accounting_terms = {
        record.get("Term")
        for record in accounting_records
    }

    if accounting_terms and accounting_terms != {ACTIVE_CLEARANCE_TERM}:
        raise ValueError(
            "Accounting staging term does not match the active "
            f"clearance term: {accounting_terms}"
        )

    connection = get_connection()

    try:
        cursor = connection.cursor()

        write_log("Starting database transaction.")

        # 1. Create the processed manifest registry.
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS processed_manifests (
                nonce TEXT PRIMARY KEY,
                office TEXT NOT NULL,
                manifest_file TEXT NOT NULL,
                processed_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
            )
        """)

        # 2. Register verified manifest nonces.
        manifest_nonces = get_manifest_nonces()

        for item in manifest_nonces:
            cursor.execute("""
                INSERT INTO processed_manifests (
                    nonce,
                    office,
                    manifest_file
                )
                VALUES (?, ?, ?)
            """, (
                item["nonce"],
                item["office"],
                item["manifest_file"]
            ))

        write_log(
            f"Registered {len(manifest_nonces)} verified manifest nonces."
        )

        # 3. Import Registrar masterlist.
        registrar_count = insert_registrar_records_with_cursor(
            cursor,
            registrar_students
        )

        # 2. Import Library records.
        library_count = insert_library_records_with_cursor(
            cursor,
            library_records
        )

        # 3. Import Accounting records.
        accounting_count = insert_accounting_records_with_cursor(
            cursor,
            accounting_records
        )

        # 4. Regenerate clearance records.
        clearance_count = generate_clearance_records_with_cursor(
            cursor,
            ACTIVE_CLEARANCE_TERM
        )

        # Commit only after every database operation succeeds.
        connection.commit()

        write_log("DATABASE TRANSACTION COMMITTED SUCCESSFULLY.")

        write_log(
            f"Registrar records processed: {registrar_count}"
        )

        write_log(
            f"Library records processed: {library_count}"
        )

        write_log(
            f"Accounting records processed: {accounting_count}"
        )

        write_log(
            f"Clearance records generated: {clearance_count}"
        )

        return True

    except Exception:
        connection.rollback()

        write_log(
            "DATABASE TRANSACTION FAILED. ALL DATABASE CHANGES ROLLED BACK."
        )

        raise

    finally:
        connection.close()


# ==========================================
# 7. ARCHIVE PROCESSED SOURCE FILES
# ==========================================

def archive_source_files(office, filenames):

    timestamp_folder = datetime.now().strftime("%Y%m%d_%H%M%S_%f")

    destination_folder = (
        ARCHIVE_FOLDER / office.lower() / timestamp_folder
    )

    # Verify all files before moving any of them.
    for filename in filenames:

        source = DROP_FOLDER / filename

        if not source.is_file():
            write_log(
                f"WARNING: Source file not found: {filename}"
            )
            return False

    destination_folder.mkdir(parents=True, exist_ok=True)

    try:
        for filename in filenames:

            source = DROP_FOLDER / filename
            destination = destination_folder / filename

            shutil.move(str(source), str(destination))

            write_log(f"Archived: {filename}")

        return True

    except Exception as error:
        write_log(
            f"ARCHIVE ERROR for {office}: {error}"
        )
        return False


# ==========================================
# 8. MAIN AUTOMATION PROCESS
# ==========================================

def main():

    write_log("========== IMPORT AUTOMATION STARTED ==========")

    # Check all source files before running either importer.
    for office, filenames in SOURCE_FILES.items():

        missing_files = [
            filename
            for filename in filenames
            if not (DROP_FOLDER / filename).is_file()
        ]

        if missing_files:
            write_log(
                f"FAILED: {office} source files missing: "
                + ", ".join(missing_files)
            )

            write_log(
                "DATABASE NOT MODIFIED. SOURCE FILES RETAINED."
            )

            write_log(
                "========== IMPORT AUTOMATION FINISHED =========="
            )

            return 1

    # Run both importers before changing the database.
    for office, importer_path in IMPORTERS.items():

        if not run_importer(office, importer_path):

            write_log(
                "IMPORT FAILED. DATABASE NOT MODIFIED."
            )

            write_log(
                "SOURCE FILES RETAINED FOR INVESTIGATION."
            )

            write_log(
                "========== IMPORT AUTOMATION FINISHED =========="
            )

            return 1

    # Process all accepted records in one transaction.
    try:
        import_all_records()

    except Exception as error:

        write_log(f"FINAL DATABASE IMPORT ERROR: {error}")

        write_log(
            "SOURCE FILES RETAINED FOR INVESTIGATION."
        )

        write_log(
            "========== IMPORT AUTOMATION FINISHED =========="
        )

        return 1

    # Archive sources only after the database commit succeeds.
    archive_success = True

    for office, filenames in SOURCE_FILES.items():

        if not archive_source_files(office, filenames):
            archive_success = False

    write_log("========== IMPORT AUTOMATION FINISHED ==========")

    if archive_success:
        write_log("FINAL RESULT: ALL IMPORTS SUCCESSFUL.")
        return 0

    write_log(
        "FINAL RESULT: DATABASE IMPORT SUCCEEDED, "
        "BUT ARCHIVING WAS INCOMPLETE."
    )

    return 1


if __name__ == "__main__":
    sys.exit(main())
