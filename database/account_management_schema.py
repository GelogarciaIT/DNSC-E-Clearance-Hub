from database.db import get_connection


def create_account_audit_table():

    connection = get_connection()

    try:
        cursor = connection.cursor()

        cursor.execute("""
            CREATE TABLE IF NOT EXISTS account_audit_logs (

                id INTEGER PRIMARY KEY AUTOINCREMENT,

                actor_user_id INTEGER,
                actor_username TEXT NOT NULL,

                target_user_id INTEGER,
                target_username TEXT NOT NULL,

                action TEXT NOT NULL CHECK (
                    action IN (
                        'CREATE',
                        'RESET_PASSWORD',
                        'ACTIVATE',
                        'DEACTIVATE'
                    )
                ),

                details TEXT,

                created_at TEXT NOT NULL
                    DEFAULT CURRENT_TIMESTAMP,

                FOREIGN KEY (actor_user_id)
                    REFERENCES users(id),

                FOREIGN KEY (target_user_id)
                    REFERENCES users(id)
                    ON DELETE SET NULL
            )
        """)

        connection.commit()

        print("Account audit table created successfully!")

    except Exception:
        connection.rollback()
        raise

    finally:
        connection.close()


if __name__ == "__main__":
    create_account_audit_table()