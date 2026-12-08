
import os
import sqlite3
import tempfile
import unittest

from unittest.mock import patch

os.environ.setdefault(
    "FLASK_SECRET_KEY",
    "test-only-secret-key"
)

TEST_DATABASE = tempfile.NamedTemporaryFile(
    suffix=".db",
    delete=False
)

TEST_DATABASE_PATH = TEST_DATABASE.name
TEST_DATABASE.close()

os.environ["E_CLEARANCE_DATABASE"] = TEST_DATABASE_PATH

from app import create_app


class PasswordChangeRouteTestCase(unittest.TestCase):

    def get_test_connection(self):
        return sqlite3.connect(TEST_DATABASE_PATH)

    def setUp(self):

        # Create the isolated test database.
        connection = sqlite3.connect(TEST_DATABASE_PATH)

        try:
            connection.execute("""
                CREATE TABLE IF NOT EXISTS users (
                    id INTEGER PRIMARY KEY,
                    username TEXT NOT NULL UNIQUE,
                    role TEXT NOT NULL,
                    student_no TEXT,
                    office TEXT,
                    is_active INTEGER NOT NULL DEFAULT 1,
                    session_version INTEGER NOT NULL DEFAULT 0,
                    must_change_password INTEGER NOT NULL DEFAULT 0
                )
            """)

            connection.execute("""
                INSERT OR REPLACE INTO users (
                    id,
                    username,
                    role,
                    student_no,
                    office,
                    is_active,
                    session_version,
                    must_change_password
                )
                VALUES (
                    1,
                    'test_user',
                    'STUDENT',
                    '2026-00001',
                    NULL,
                    1,
                    0,
                    1
                )
            """)

            connection.commit()

        finally:
            connection.close()

        
        self.connection_patch = patch(
            "database.db.get_connection",
            side_effect=self.get_test_connection
        )
        self.connection_patch.start()

        self.app = create_app()
        self.app.config["TESTING"] = True
        self.app.config["WTF_CSRF_ENABLED"] = False

        self.client = self.app.test_client()


    def tearDown(self):
        self.connection_patch.stop()

    def login_as_user(self, must_change_password=True):

        with self.client.session_transaction() as session:
            session["user_id"] = 1
            session["username"] = "test_user"
            session["role"] = "STUDENT"
            session["student_no"] = "2026-00001"
            session["office"] = None
            session["session_version"] = 0
            session["must_change_password"] = must_change_password

    def test_password_page_requires_login(self):

        response = self.client.get("/change-password")

        self.assertEqual(response.status_code, 302)
        self.assertIn("/login", response.location)

    def test_user_required_to_change_password_can_open_page(self):

        self.login_as_user()

        response = self.client.get("/change-password")

        self.assertEqual(response.status_code, 200)
        self.assertIn(
            b"current_password",
            response.data
        )

    def test_user_required_to_change_password_cannot_access_api(self):

        self.login_as_user()

        response = self.client.get("/api/library/records")

        self.assertEqual(response.status_code, 403)
        self.assertIn(
            b"change your password",
            response.data
        )

    def test_old_session_is_invalidated(self):

        self.login_as_user()

        connection = sqlite3.connect(TEST_DATABASE_PATH)

        try:
            connection.execute("""
                UPDATE users
                SET session_version = 1
                WHERE id = 1
            """)
            connection.commit()

        finally:
            connection.close()

        response = self.client.get("/change-password")

        self.assertEqual(response.status_code, 302)
        self.assertIn("/login", response.location)


    def test_deactivated_account_session_is_invalidated(self):

        self.login_as_user()

        connection = sqlite3.connect(TEST_DATABASE_PATH)

        try:
            connection.execute("""
                UPDATE users
                SET is_active = 0
                WHERE id = 1
            """)
            connection.commit()

        finally:
            connection.close()

        response = self.client.get("/change-password")

        self.assertEqual(response.status_code, 302)
        self.assertIn("/login", response.location)
if __name__ == "__main__":
    unittest.main()
