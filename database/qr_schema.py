from database.db import get_connection


def create_qr_tables():
    """Create the QR token table without modifying existing records."""

    connection = get_connection()

    try:
        cursor = connection.cursor()

        cursor.execute("""
            CREATE TABLE IF NOT EXISTS clearance_qr_tokens (
                id INTEGER PRIMARY KEY AUTOINCREMENT,

                token_hash TEXT NOT NULL UNIQUE,

                clearance_record_id INTEGER NOT NULL,

                issued_by INTEGER NOT NULL,

                issued_at TEXT NOT NULL,

                expires_at TEXT NOT NULL,

                revoked_at TEXT,

                FOREIGN KEY (clearance_record_id)
                    REFERENCES clearance_records(id)
                    ON DELETE RESTRICT,

                FOREIGN KEY (issued_by)
                    REFERENCES users(id)
                    ON DELETE RESTRICT
            )
        """)

        cursor.execute("""
            CREATE INDEX IF NOT EXISTS
            idx_clearance_qr_tokens_record
            ON clearance_qr_tokens(clearance_record_id)
        """)

        connection.commit()

        print("QR token table created successfully.")

    except Exception:
        connection.rollback()
        raise

    finally:
        connection.close()


if __name__ == "__main__":
    create_qr_tables()
