
from database.db import get_connection


def create_auth_table():

    connection = get_connection()

    try:
        cursor = connection.cursor()

        cursor.execute("""
            CREATE TABLE IF NOT EXISTS users (

                id INTEGER PRIMARY KEY AUTOINCREMENT,

                username TEXT NOT NULL UNIQUE,

                password_hash TEXT NOT NULL,

                role TEXT NOT NULL CHECK (
                    role IN ('STUDENT', 'STAFF', 'ADMIN')
                ),

                student_no TEXT,

                office TEXT,

                is_active INTEGER NOT NULL DEFAULT 1
                    CHECK (is_active IN (0, 1)),

                must_change_password INTEGER NOT NULL DEFAULT 0
                    CHECK (must_change_password IN (0, 1)),

                session_version INTEGER NOT NULL DEFAULT 0
                    CHECK (session_version >= 0),

                created_at TEXT DEFAULT CURRENT_TIMESTAMP,

                FOREIGN KEY (student_no)
                    REFERENCES students(student_no),

                CHECK (
                    (role = 'STUDENT'
                        AND student_no IS NOT NULL
                        AND office IS NULL)

                    OR

                    (role = 'STAFF'
                        AND student_no IS NULL
                        AND office IN (
                            'LIBRARY',
                            'ACCOUNTING',
                            'REGISTRAR',
                            'STUDENT_AFFAIRS'
                        ))

                    OR

                    (role = 'ADMIN'
                        AND student_no IS NULL
                        AND office IS NULL)
                )
            )
        """)

        connection.commit()

        print("Authentication table created successfully!")

    except Exception:
        connection.rollback()
        raise

    finally:
        connection.close()


if __name__ == "__main__":
    create_auth_table()
