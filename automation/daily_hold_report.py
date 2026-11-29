
import csv
from datetime import datetime
from pathlib import Path

from database.db import get_connection
from database.import_data import ACTIVE_CLEARANCE_TERM


PROJECT_ROOT = Path(__file__).resolve().parent.parent
REPORT_FOLDER = PROJECT_ROOT / "logs" / "hold_reports"

OFFICES = {
    "library": "library_status",
    "accounting": "accounting_status",
    "student_affairs": "student_affairs_status",
}


def generate_daily_hold_reports():
    REPORT_FOLDER.mkdir(parents=True, exist_ok=True)

    today = datetime.now().strftime("%Y%m%d")
    timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

    connection = get_connection()
    cursor = connection.cursor()

    try:
        cursor.execute("""
            SELECT
                s.student_no,
                s.first_name,
                s.last_name,
                s.program,
                s.year_level,
                s.status AS student_status,
                c.library_status,
                c.accounting_status,
                c.student_affairs_status,
                c.overall_status
            FROM clearance_records c
            JOIN students s
                ON s.student_no = c.student_no
            WHERE c.term = ?
            ORDER BY s.last_name, s.first_name
        """, (ACTIVE_CLEARANCE_TERM,))

        records = cursor.fetchall()

    finally:
        connection.close()

    headers = [
        "report_date",
        "academic_term",
        "student_no",
        "first_name",
        "last_name",
        "program",
        "year_level",
        "office_status",
        "overall_status",
    ]

    total_holds = 0

    for office, status_column in OFFICES.items():

        report_path = (
            REPORT_FOLDER /
            f"{office}_hold_{today}.csv"
        )

        hold_records = [
            record for record in records
            if record[5] != "LOA"
            and record[
                {
                    "library_status": 6,
                    "accounting_status": 7,
                    "student_affairs_status": 8,
                }[status_column]
            ] == "HOLD"
        ]

        with report_path.open(
            "w",
            newline="",
            encoding="utf-8-sig"
        ) as csv_file:

            writer = csv.writer(csv_file)
            writer.writerow(headers)

            for record in hold_records:
                writer.writerow([
                    timestamp,
                    ACTIVE_CLEARANCE_TERM,
                    record[0],
                    record[1],
                    record[2],
                    record[3],
                    record[4],
                    "HOLD",
                    record[9],
                ])

        total_holds += len(hold_records)

        print(
            f"{office.replace('_', ' ').title()}: "
            f"{len(hold_records)} HOLD records"
        )

        print(f"Report saved: {report_path}")

    print("------------------------------------")
    print(f"Academic term: {ACTIVE_CLEARANCE_TERM}")
    print(f"Total office HOLD entries: {total_holds}")
    print("Daily HOLD reports generated successfully.")


if __name__ == "__main__":
    generate_daily_hold_reports()
