
from database.db import get_connection


def add_must_change_password_column():

    connection = get_connection()

    try:
        cursor = connection.cursor()

        # Confirm that the users table exists.
        cursor.execute("""
            SELECT name
            FROM sqlite_master
            WHERE type = 'table'
              AND name = 'users'
        """)

        if cursor.fetchone() is None:
            raise RuntimeError(
                "The users table does not exist."
            )

        # Check whether the column already exists.
        cursor.execute("PRAGMA table_info(users)")

        columns = {
            row[1]
            for row in cursor.fetchall()
        }

        if "must_change_password" in columns:
            print(
                "Column already exists. No changes made."
            )
            return

        # Add the column without modifying existing accounts.
        cursor.execute("""
            ALTER TABLE users
            ADD COLUMN must_change_password INTEGER
            NOT NULL DEFAULT 0
            CHECK (must_change_password IN (0, 1))
        """)

        connection.commit()

        print(
            "must_change_password column added successfully!"
        )

    except Exception:
        connection.rollback()
        raise

    finally:
        connection.close()


if __name__ == "__main__":
    add_must_change_password_column()
