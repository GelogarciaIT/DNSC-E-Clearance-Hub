from db import get_connection


def create_tables():

    connection = get_connection()
    cursor = connection.cursor()

    # ==========================================
    # 1. STUDENTS TABLE
    # ==========================================

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS students (
            student_no TEXT PRIMARY KEY,
            first_name TEXT NOT NULL,
            last_name TEXT NOT NULL,
            program TEXT,
            year_level INTEGER,
            email TEXT,
            status TEXT NOT NULL DEFAULT 'ENROLLED'
                 CHECK (status IN ('ENROLLED', 'LOA'))
        )
    """)

    # ==========================================
    # 2. LIBRARY RECORDS TABLE
    # ==========================================

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS library_records (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            student_no TEXT NOT NULL,
            term TEXT NOT NULL,
            unreturned_books INTEGER NOT NULL DEFAULT 0,
            unpaid_fines NUMERIC NOT NULL DEFAULT 0,
            clearance_status TEXT NOT NULL DEFAULT 'PENDING',

            FOREIGN KEY (student_no)
                REFERENCES students(student_no),

            UNIQUE (student_no, term),

            CHECK (unreturned_books >= 0),
            CHECK (unpaid_fines >= 0),

            CHECK (clearance_status IN (
                'PENDING',
                'CLEARED',
                'HOLD',
                'NOT_APPLICABLE'
            ))
        )
    """)

    # ==========================================
    # 3. ACCOUNTING RECORDS TABLE
    # ==========================================

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS accounting_records (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            student_no TEXT NOT NULL,
            term TEXT NOT NULL,
            assessed NUMERIC NOT NULL DEFAULT 0,
            paid NUMERIC NOT NULL DEFAULT 0,
            balance NUMERIC NOT NULL DEFAULT 0,
            last_payment_date TEXT,

            FOREIGN KEY (student_no)
                REFERENCES students(student_no),

            UNIQUE (student_no, term),

            CHECK (assessed >= 0),
            CHECK (paid >= 0),
            CHECK (balance >= 0),
            CHECK (paid <= assessed)
        )
    """)

    # ==========================================
    # 4. CLEARANCE RECORDS TABLE
    # ==========================================

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS clearance_records (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            student_no TEXT NOT NULL,
            term TEXT NOT NULL,
            library_status TEXT NOT NULL DEFAULT 'PENDING',
            accounting_status TEXT NOT NULL DEFAULT 'PENDING',
            student_affairs_status TEXT NOT NULL DEFAULT 'PENDING',
            overall_status TEXT NOT NULL DEFAULT 'PENDING',
            updated_at TEXT DEFAULT CURRENT_TIMESTAMP,

            FOREIGN KEY (student_no)
                REFERENCES students(student_no),

            UNIQUE (student_no, term),

            CHECK (library_status IN (
                'PENDING',
                'CLEARED',
                'HOLD',
                'NOT_APPLICABLE'
            )),

            CHECK (accounting_status IN (
                'PENDING',
                'CLEARED',
                'HOLD',
                'NOT_APPLICABLE'
            )),

            CHECK (overall_status IN (
                'PENDING',
                'CLEARED',
                'HOLD',
                'NOT_APPLICABLE'
            ))
        )
    """)

    connection.commit()
    connection.close()

    print("Database tables created successfully!")


if __name__ == "__main__":
    create_tables()
