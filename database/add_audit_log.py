
from database.db import get_connection


def create_audit_log_table():

    connection = get_connection()

    try:
        cursor = connection.cursor()

        cursor.execute("""
            CREATE TABLE IF NOT EXISTS audit_logs (
                id INTEGER PRIMARY KEY AUTOINCREMENT,

                actor_user_id INTEGER,
                actor_username TEXT NOT NULL,
                actor_role TEXT NOT NULL,
                actor_office TEXT,

                student_no TEXT NOT NULL,
                term TEXT NOT NULL,

                action TEXT NOT NULL CHECK (
                    action IN (
                        'HOLD',
                        'CLEARED',
                        'UPDATED'
                    )
                ),

                details TEXT,

                created_at TEXT NOT NULL
                    DEFAULT CURRENT_TIMESTAMP,

                FOREIGN KEY (actor_user_id)
                    REFERENCES users(id)
            )
        """)

        connection.commit()

        print("Audit log table created successfully!")

    except Exception:
        connection.rollback()
        raise

    finally:
        connection.close()


if __name__ == "__main__":
    create_audit_log_table()
