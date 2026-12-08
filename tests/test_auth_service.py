
import os
import sqlite3
import tempfile
import unittest
from unittest.mock import patch

from app.services import auth_service


class AuthServiceTestCase(unittest.TestCase):

    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()

        self.db_path = os.path.join(
            self.temp_dir.name,
            "test_auth.db"
        )

        self.connection_patch = patch(
            "app.services.auth_service.get_connection",
            side_effect=self.get_test_connection
        )
        self.connection_patch.start()

        self.create_test_database()

    def tearDown(self):
        self.connection_patch.stop()
        self.temp_dir.cleanup()

    def get_test_connection(self):
        connection = sqlite3.connect(self.db_path)
        connection.execute("PRAGMA foreign_keys = ON")
        return connection

    def create_test_database(self):
        connection = self.get_test_connection()

        try:
            connection.executescript("""
                CREATE TABLE students (
                    student_no TEXT PRIMARY KEY
                );

                CREATE TABLE users (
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
                    created_at TEXT DEFAULT CURRENT_TIMESTAMP,
                    must_change_password INTEGER NOT NULL DEFAULT 0
                        CHECK (must_change_password IN (0, 1)),
                    session_version INTEGER NOT NULL DEFAULT 0
                        CHECK (session_version >= 0),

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
                );
            """)

            connection.commit()

        finally:
            connection.close()

    def test_create_user_requires_password_change(self):
        result = auth_service.create_user(
            username="test_admin",
            password="TemporaryPassword123!",
            role="ADMIN",
            must_change_password=1
        )

        self.assertTrue(result)

        user = auth_service.authenticate_user(
            "test_admin",
            "TemporaryPassword123!"
        )

        self.assertIsNotNone(user)
        self.assertTrue(user["must_change_password"])

    def test_change_password_clears_requirement(self):
        auth_service.create_user(
            username="test_admin",
            password="TemporaryPassword123!",
            role="ADMIN",
            must_change_password=1
        )

        user = auth_service.authenticate_user(
            "test_admin",
            "TemporaryPassword123!"
        )

        result = auth_service.change_password(
            user["id"],
            "NewSecurePassword123!"
        )

        self.assertTrue(result)

        updated_user = auth_service.authenticate_user(
            "test_admin",
            "NewSecurePassword123!"
        )

        self.assertIsNotNone(updated_user)
        self.assertFalse(updated_user["must_change_password"])

    def test_old_password_no_longer_works(self):
        auth_service.create_user(
            username="test_admin",
            password="TemporaryPassword123!",
            role="ADMIN",
            must_change_password=1
        )

        user = auth_service.authenticate_user(
            "test_admin",
            "TemporaryPassword123!"
        )

        auth_service.change_password(
            user["id"],
            "NewSecurePassword123!"
        )

        old_password_login = auth_service.authenticate_user(
            "test_admin",
            "TemporaryPassword123!"
        )

        self.assertIsNone(old_password_login)

    def test_inactive_user_cannot_change_password(self):
        auth_service.create_user(
            username="test_admin",
            password="TemporaryPassword123!",
            role="ADMIN",
            must_change_password=1
        )

        user = auth_service.authenticate_user(
            "test_admin",
            "TemporaryPassword123!"
        )

        connection = self.get_test_connection()

        try:
            connection.execute("""
                UPDATE users
                SET is_active = 0
                WHERE id = ?
            """, (user["id"],))

            connection.commit()

        finally:
            connection.close()

        result = auth_service.change_password(
            user["id"],
            "NewSecurePassword123!"
        )

        self.assertFalse(result)


if __name__ == "__main__":
    unittest.main()
