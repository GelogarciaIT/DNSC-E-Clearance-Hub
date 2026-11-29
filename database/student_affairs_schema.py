
from database.db import get_connection


def create_tables():

    connection = get_connection()

    try:
        cursor = connection.cursor()

        cursor.execute("""
            CREATE TABLE IF NOT EXISTS student_affairs_records (
                id INTEGER PRIMARY KEY AUTOINCREMENT,

                student_no TEXT NOT NULL,

                term TEXT NOT NULL,

                obligation_type TEXT NOT NULL
                    CHECK (obligation_type IN (
                        'ORGANIZATION',
                        'EQUIPMENT'
                    )),

                description TEXT NOT NULL,

                status TEXT NOT NULL DEFAULT 'OUTSTANDING'
                    CHECK (status IN (
                        'OUTSTANDING',
                        'CLEARED'
                    )),

                created_at TEXT DEFAULT CURRENT_TIMESTAMP,

                updated_at TEXT DEFAULT CURRENT_TIMESTAMP,

                FOREIGN KEY (student_no)
                    REFERENCES students(student_no)
            )
        """)


        cursor.execute("""
            CREATE TABLE IF NOT EXISTS student_affairs_clearances (
                id INTEGER PRIMARY KEY AUTOINCREMENT,

                student_no TEXT NOT NULL,

                term TEXT NOT NULL,

                clearance_status TEXT NOT NULL DEFAULT 'PENDING'
                    CHECK (clearance_status IN (
                        'PENDING',
                        'CLEARED',
                        'HOLD',
                        'NOT_APPLICABLE'
                    )),

                reviewed_at TEXT,

                updated_at TEXT DEFAULT CURRENT_TIMESTAMP,

                FOREIGN KEY (student_no)
                    REFERENCES students(student_no),

                UNIQUE (student_no, term)
            )
        """)


        connection.commit()

        print("Student Affairs table created successfully!")

    except Exception:
        connection.rollback()
        raise

    finally:
        connection.close()


if __name__ == "__main__":
    create_tables()
