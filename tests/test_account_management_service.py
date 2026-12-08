import os
import sqlite3
import tempfile
import unittest
from unittest.mock import patch

from app.services import account_management_service


class AccountManagementTestCase(unittest.TestCase):

    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()

        self.db_path = os.path.join(
            self.temp_dir.name,
            "test_accounts.db"
        )

        self.connection_patch = patch(
            "app.services.account_management_service.get_connection",
            side_effect=self.get_test_connection
        )
        self.connection_patch.start()

        self.create_test_database()

        self.actor = {
            "id": 1,
            "username": "test_admin"
        }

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
                    is_active INTEGER NOT NULL DEFAULT 1,
                    must_change_password INTEGER NOT NULL DEFAULT 0,
                    session_version INTEGER NOT NULL DEFAULT 0,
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
                );

                CREATE TABLE account_audit_logs (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    actor_user_id INTEGER,
                    actor_username TEXT NOT NULL,
                    target_user_id INTEGER,
                    target_username TEXT NOT NULL,
                    action TEXT NOT NULL,
                    details TEXT,
                    created_at TEXT DEFAULT CURRENT_TIMESTAMP,

                    FOREIGN KEY (actor_user_id)
                        REFERENCES users(id),

                    FOREIGN KEY (target_user_id)
                        REFERENCES users(id)
                        ON DELETE SET NULL
                );

                INSERT INTO users (
                    id,
                    username,
                    password_hash,
                    role
                )
                VALUES (
                    1,
                    'test_admin',
                    'test_hash',
                    'ADMIN'
                );

                INSERT INTO students (student_no)
                VALUES ('2024-00001');
            """)

            connection.commit()

        finally:
            connection.close()

    def test_create_student_account(self):
        result = account_management_service.create_account(
            actor=self.actor,
            username="student_one",
            role="STUDENT",
            student_no="2024-00001"
        )

        self.assertEqual(result["role"], "STUDENT")
        self.assertTrue(result["temporary_password"])

        connection = self.get_test_connection()

        try:
            user = connection.execute("""
                SELECT must_change_password
                FROM users
                WHERE username = ?
            """, ("student_one",)).fetchone()

            audit = connection.execute("""
                SELECT action
                FROM account_audit_logs
                WHERE target_username = ?
            """, ("student_one",)).fetchone()

            self.assertEqual(user[0], 1)
            self.assertEqual(audit[0], "CREATE")

        finally:
            connection.close()

    def test_create_staff_account(self):
        result = account_management_service.create_account(
            actor=self.actor,
            username="library_staff",
            role="STAFF",
            office="LIBRARY"
        )

        self.assertEqual(result["role"], "STAFF")

    def test_reject_unknown_student(self):
        with self.assertRaises(ValueError):
            account_management_service.create_account(
                actor=self.actor,
                username="unknown_student",
                role="STUDENT",
                student_no="9999-99999"
            )

    def test_reject_duplicate_student_account(self):
        account_management_service.create_account(
            actor=self.actor,
            username="student_one",
            role="STUDENT",
            student_no="2024-00001"
        )

        with self.assertRaises(ValueError):
            account_management_service.create_account(
                actor=self.actor,
                username="student_two",
                role="STUDENT",
                student_no="2024-00001"
            )

    def test_reject_invalid_staff_office(self):
        with self.assertRaises(ValueError):
            account_management_service.create_account(
                actor=self.actor,
                username="invalid_staff",
                role="STAFF",
                office="INVALID"
            )


    def test_reset_password_requires_password_change(self):
        account = account_management_service.create_account(
            actor=self.actor,
            username="library_staff",
            role="STAFF",
            office="LIBRARY"
        )

        result = account_management_service.reset_password(
            actor=self.actor,
            target_user_id=account["user_id"]
        )

        self.assertTrue(result["temporary_password"])

        connection = self.get_test_connection()

        try:
            user = connection.execute("""
                SELECT must_change_password, session_version
                FROM users
                WHERE id = ?
            """, (account["user_id"],)).fetchone()

            audit = connection.execute("""
                SELECT action
                FROM account_audit_logs
                WHERE target_user_id = ?
                  AND action = 'RESET_PASSWORD'
            """, (account["user_id"],)).fetchone()

            self.assertEqual(user[0], 1)
            self.assertEqual(user[1], 1)
            self.assertIsNotNone(audit)

        finally:
            connection.close()

    def test_reset_password_rejects_unknown_user(self):
        with self.assertRaises(ValueError):
            account_management_service.reset_password(
                actor=self.actor,
                target_user_id=999
            )

    def test_deactivate_account(self):
        account = account_management_service.create_account(
            actor=self.actor,
            username="library_staff",
            role="STAFF",
            office="LIBRARY"
        )

        account_management_service.set_account_status(
            actor=self.actor,
            target_user_id=account["user_id"],
            is_active=False
        )

        connection = self.get_test_connection()

        try:
            user = connection.execute("""
                SELECT is_active, session_version
                FROM users
                WHERE id = ?
            """, (account["user_id"],)).fetchone()

            audit = connection.execute("""
                SELECT action
                FROM account_audit_logs
                WHERE target_user_id = ?
                  AND action = 'DEACTIVATE'
            """, (account["user_id"],)).fetchone()

            self.assertEqual(user[0], 0)
            self.assertEqual(user[1], 1)
            self.assertIsNotNone(audit)

        finally:
            connection.close()

    def test_activate_account(self):
        account = account_management_service.create_account(
            actor=self.actor,
            username="library_staff",
            role="STAFF",
            office="LIBRARY"
        )

        account_management_service.set_account_status(
            actor=self.actor,
            target_user_id=account["user_id"],
            is_active=False
        )

        account_management_service.set_account_status(
            actor=self.actor,
            target_user_id=account["user_id"],
            is_active=True
        )

        connection = self.get_test_connection()

        try:
            user = connection.execute("""
                SELECT is_active
                FROM users
                WHERE id = ?
            """, (account["user_id"],)).fetchone()

            self.assertEqual(user[0], 1)

        finally:
            connection.close()

    def test_cannot_deactivate_self(self):
        with self.assertRaises(ValueError):
            account_management_service.set_account_status(
                actor=self.actor,
                target_user_id=self.actor["id"],
                is_active=False
            )

    def test_list_accounts(self):
        account_management_service.create_account(
            actor=self.actor,
            username="library_staff",
            role="STAFF",
            office="LIBRARY"
        )

        accounts = account_management_service.list_accounts()

        self.assertEqual(len(accounts), 2)

        usernames = [account["username"] for account in accounts]

        self.assertIn("test_admin", usernames)
        self.assertIn("library_staff", usernames)

        self.assertNotIn("password_hash", accounts[0])

    def test_list_accounts_includes_inactive_accounts(self):
        account = account_management_service.create_account(
            actor=self.actor,
            username="library_staff",
            role="STAFF",
            office="LIBRARY"
        )

        account_management_service.set_account_status(
            actor=self.actor,
            target_user_id=account["user_id"],
            is_active=False
        )

        accounts = account_management_service.list_accounts()

        staff_account = next(
            item for item in accounts
            if item["username"] == "library_staff"
        )

        self.assertEqual(staff_account["is_active"], 0)

    def test_cannot_deactivate_last_active_admin(self):
        with self.assertRaises(ValueError):
            account_management_service.set_account_status(
                actor={
                    "id": 2,
                    "username": "another_admin"
                },
                target_user_id=1,
                is_active=False
            )

if __name__ == "__main__":
    unittest.main()