
from database.db import get_connection


def add_clearance_deadline_column():
    connection = get_connection()

    try:
        cursor = connection.cursor()

        columns = cursor.execute(
            "PRAGMA table_info(clearance_records)"
        ).fetchall()

        column_names = [column[1] for column in columns]

        if "clearance_deadline" not in column_names:
            cursor.execute("""
                ALTER TABLE clearance_records
                ADD COLUMN clearance_deadline TEXT
            """)

            connection.commit()
            print("Added clearance_deadline column successfully!")

        else:
            print("clearance_deadline column already exists.")

    finally:
        connection.close()


if __name__ == "__main__":
    add_clearance_deadline_column()
