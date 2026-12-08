from database.db import get_connection


def add_session_version_column():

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

        if "session_version" in columns:
            print(
                "Column already exists. No changes made."
            )
            return

        # Add the session version column.
        cursor.execute("""
            ALTER TABLE users
            ADD COLUMN session_version INTEGER
            NOT NULL DEFAULT 0
            CHECK (session_version >= 0)
        """)

        connection.commit()

        print(
            "session_version column added successfully!"
        )

    except Exception:
        connection.rollback()
        raise

    finally:
        connection.close()


if __name__ == "__main__":
    add_session_version_column()