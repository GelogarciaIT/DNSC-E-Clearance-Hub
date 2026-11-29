import csv
from pathlib import Path

def migrate_library():
    source = Path("rejects/library_rejects.csv")
    target = Path("rejects/library_rejects.migrated.csv")

    expected_headers = [
        "card", "studentNo", "name", "rejection_reason"
    ]
    new_headers = [
        "import_timestamp", "card", "studentNo",
        "name", "rejection_reason"
    ]

    if target.exists():
        raise FileExistsError(f"Migration target already exists: {target}")

    with source.open("r", newline="", encoding="utf-8-sig") as file:
        reader = csv.DictReader(file)

        if reader.fieldnames != expected_headers:
            raise ValueError(
                f"Unexpected Library headers: {reader.fieldnames}"
            )

        rows = list(reader)

    with target.open("w", newline="", encoding="utf-8") as file:
        writer = csv.DictWriter(file, fieldnames=new_headers)
        writer.writeheader()

        for row in rows:
            writer.writerow({
                "import_timestamp": "LEGACY",
                "card": row["card"],
                "studentNo": row["studentNo"],
                "name": row["name"],
                "rejection_reason": row["rejection_reason"]
            })

    print(f"Library: migrated {len(rows)} historical entries.")


def migrate_accounting():
    source = Path("rejects/accounting_rejects.csv")
    target = Path("rejects/accounting_rejects.migrated.csv")

    expected_headers = [
        "StudentNo", "Name", "rejection_reason"
    ]
    new_headers = [
        "import_timestamp", "source_row", "StudentNo",
        "Name", "rejection_reason"
    ]

    if target.exists():
        raise FileExistsError(f"Migration target already exists: {target}")

    with source.open("r", newline="", encoding="utf-8-sig") as file:
        reader = csv.DictReader(file)

        if reader.fieldnames != expected_headers:
            raise ValueError(
                f"Unexpected Accounting headers: {reader.fieldnames}"
            )

        rows = list(reader)

    with target.open("w", newline="", encoding="utf-8") as file:
        writer = csv.DictWriter(file, fieldnames=new_headers)
        writer.writeheader()

        for row in rows:
            writer.writerow({
                "import_timestamp": "LEGACY",
                "source_row": "",
                "StudentNo": row["StudentNo"],
                "Name": row["Name"],
                "rejection_reason": row["rejection_reason"]
            })

    print(f"Accounting: migrated {len(rows)} historical entries.")


if __name__ == "__main__":
    migrate_library()
    migrate_accounting()
