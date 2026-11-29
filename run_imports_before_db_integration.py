
# ==========================================
# DNSC E-CLEARANCE HUB
# AUTOMATED IMPORT PROCESSOR
# Requirement: R1
# ==========================================

import os
import sys
import shutil
import subprocess

from pathlib import Path
from datetime import datetime


# ==========================================
# 1. PROJECT PATHS
# ==========================================

PROJECT_ROOT = Path(__file__).resolve().parent

DROP_FOLDER = PROJECT_ROOT / "starter_kit" / "drop_folder"
ARCHIVE_FOLDER = PROJECT_ROOT / "archive"
LOG_FOLDER = PROJECT_ROOT / "logs"

IMPORTERS = {
    "Library": PROJECT_ROOT / "importers" / "library_importer.py",
    "Accounting": PROJECT_ROOT / "importers" / "accounting_importer.py"
}

# Each data file must be archived together with its manifest.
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
# 4. RUN INDIVIDUAL IMPORTER
# ==========================================

def run_importer(office, importer_path):

    write_log(f"Starting {office} import.")

    if not importer_path.exists():
        write_log(f"FAILED: {office} importer not found.")
        return False

    result = subprocess.run(
        [sys.executable, str(importer_path)],
        cwd=PROJECT_ROOT,
        capture_output=True,
        text=True,
        env=os.environ.copy()
    )

    if result.stdout:
        for line in result.stdout.splitlines():
            write_log(line)

    if result.stderr:
        for line in result.stderr.splitlines():
            write_log(line)

    if result.returncode != 0:
        write_log(f"FAILED: {office} importer exited with code {result.returncode}.")
        return False

    write_log(f"SUCCESS: {office} import completed.")

    return True


# ==========================================
# 5. ARCHIVE PROCESSED SOURCE FILES
# ==========================================

def archive_source_files(office, filenames):

    timestamp_folder = datetime.now().strftime("%Y%m%d_%H%M%S_%f")

    destination_folder = ARCHIVE_FOLDER / office.lower() / timestamp_folder

    destination_folder.mkdir(parents=True, exist_ok=True)

    for filename in filenames:

        source = DROP_FOLDER / filename

        if not source.exists():
            write_log(f"WARNING: Source file not found: {filename}")
            return False

    for filename in filenames:

        source = DROP_FOLDER / filename
        destination = destination_folder / filename

        shutil.move(str(source), str(destination))

        write_log(f"Archived: {filename}")

    return True


# ==========================================
# 6. MAIN AUTOMATION PROCESS
# ==========================================

def main():

    write_log("========== IMPORT AUTOMATION STARTED ==========")

    overall_success = True

    for office, importer_path in IMPORTERS.items():

        filenames = SOURCE_FILES[office]

        # Confirm source files exist before importing.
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
            overall_success = False
            continue

        # Run importer.
        if not run_importer(office, importer_path):
            write_log(
                f"NOT ARCHIVED: {office} source files retained for investigation."
            )
            overall_success = False
            continue

        # Archive only after successful import.
        if not archive_source_files(office, filenames):
            write_log(f"FAILED: Could not archive all {office} source files.")
            overall_success = False

    write_log("========== IMPORT AUTOMATION FINISHED ==========")

    if overall_success:
        write_log("FINAL RESULT: ALL IMPORTS SUCCESSFUL.")
        return 0

    write_log("FINAL RESULT: ONE OR MORE IMPORTS FAILED.")
    return 1


if __name__ == "__main__":
    sys.exit(main())
