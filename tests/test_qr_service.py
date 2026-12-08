import hashlib
import os
import sqlite3
import tempfile
import unittest
from datetime import datetime, timedelta, timezone
from unittest.mock import patch

from app.services import qr_service


class QRServiceTestCase(unittest.TestCase):

    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.db_path = os.path.join(
            self.temp_dir.name,
            "test_clearance.db"
        )

        self.secret_patch = patch.dict(
            os.environ,
            {"QR_TOKEN_SECRET": "isolated-test-qr-secret"}
        )
        self.secret_patch.start()

        self.connection_patch = patch(
            "app.services.qr_service.get_connection",
            side_effect=self.get_test_connection
        )
        self.connection_patch.start()

        self.create_test_database()

    def tearDown(self):
        self.connection_patch.stop()
        self.secret_patch.stop()
        self.temp_dir.cleanup()

    def get_test_connection(self):
        connection = sqlite3.connect(self.db_path)
        connection.execute("PRAGMA foreign_keys = ON")
        return connection

    def create_test_database(self):
        connection = self.get_test_connection()

        try:
            cursor = connection.cursor()

            cursor.executescript("""
                CREATE TABLE users (
                    id INTEGER PRIMARY KEY
                );

                CREATE TABLE students (
                    student_no TEXT PRIMARY KEY,
                    first_name TEXT NOT NULL,
                    last_name TEXT NOT NULL,
                    status TEXT NOT NULL
                );

                CREATE TABLE library_records (
                    id INTEGER PRIMARY KEY,
                    student_no TEXT NOT NULL,
                    term TEXT NOT NULL,
                    clearance_status TEXT NOT NULL
                );

                CREATE TABLE accounting_records (
                    id INTEGER PRIMARY KEY,
                    student_no TEXT NOT NULL,
                    term TEXT NOT NULL,
                    balance NUMERIC NOT NULL
                );

                CREATE TABLE student_affairs_clearances (
                    id INTEGER PRIMARY KEY,
                    student_no TEXT NOT NULL,
                    term TEXT NOT NULL,
                    clearance_status TEXT NOT NULL
                );

                CREATE TABLE student_affairs_records (
                    id INTEGER PRIMARY KEY,
                    student_no TEXT NOT NULL,
                    term TEXT NOT NULL,
                    status TEXT NOT NULL
                );

                CREATE TABLE clearance_records (
                    id INTEGER PRIMARY KEY,
                    student_no TEXT NOT NULL,
                    term TEXT NOT NULL,
                    library_status TEXT NOT NULL,
                    accounting_status TEXT NOT NULL,
                    student_affairs_status TEXT NOT NULL,
                    overall_status TEXT NOT NULL
                );

                CREATE TABLE clearance_qr_tokens (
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
                );

                CREATE INDEX idx_clearance_qr_tokens_record
                ON clearance_qr_tokens(clearance_record_id);
            """)

            cursor.execute("INSERT INTO users (id) VALUES (1)")

            cursor.execute("""
                INSERT INTO students (
                    student_no, first_name, last_name, status
                )
                VALUES (?, ?, ?, ?)
            """, ("2026-12345", "Test", "Student", "ENROLLED"))

            cursor.execute("""
                INSERT INTO library_records (
                    student_no, term, clearance_status
                )
                VALUES (?, ?, ?)
            """, ("2026-12345", "2026-2027", "CLEARED"))

            cursor.execute("""
                INSERT INTO accounting_records (
                    student_no, term, balance
                )
                VALUES (?, ?, ?)
            """, ("2026-12345", "2026-2027", 0))

            cursor.execute("""
                INSERT INTO student_affairs_clearances (
                    student_no, term, clearance_status
                )
                VALUES (?, ?, ?)
            """, ("2026-12345", "2026-2027", "CLEARED"))

            cursor.execute("""
                INSERT INTO clearance_records (
                    id,
                    student_no,
                    term,
                    library_status,
                    accounting_status,
                    student_affairs_status,
                    overall_status
                )
                VALUES (?, ?, ?, ?, ?, ?, ?)
            """, (
                1,
                "2026-12345",
                "2026-2027",
                "CLEARED",
                "CLEARED",
                "CLEARED",
                "CLEARED"
            ))

            connection.commit()

        finally:
            connection.close()

    def issue_token(self):
        return qr_service.issue_qr_token(1, 1)["token"]

    def test_successful_token_issuance_and_verification(self):
        result = qr_service.issue_qr_token(1, 1)

        self.assertIn("token", result)
        self.assertIn("expires_at", result)

        verification = qr_service.verify_qr_token(
            result["token"]
        )

        self.assertTrue(verification["valid"])
        self.assertEqual(
            verification["student_name"],
            "Test Student"
        )
        self.assertEqual(
            verification["student_no"],
            "******2345"
        )
        self.assertEqual(
            verification["overall_status"],
            "CLEARED"
        )

    def test_tampered_token_is_rejected(self):
        token = self.issue_token()

        with self.assertRaises(qr_service.QRTokenError):
            qr_service.verify_qr_token(token + "tampered")

    def test_reissuing_token_revokes_previous_token(self):
        first_token = self.issue_token()
        second_token = self.issue_token()

        with self.assertRaises(qr_service.QRTokenError):
            qr_service.verify_qr_token(first_token)

        result = qr_service.verify_qr_token(second_token)
        self.assertTrue(result["valid"])

    def test_expired_database_token_is_rejected(self):
        token = self.issue_token()

        expired_at = (
            datetime.now(timezone.utc) - timedelta(days=1)
        ).isoformat(timespec="seconds")

        connection = self.get_test_connection()

        try:
            connection.execute("""
                UPDATE clearance_qr_tokens
                SET expires_at = ?
            """, (expired_at,))
            connection.commit()
        finally:
            connection.close()

        with self.assertRaises(qr_service.QRTokenError):
            qr_service.verify_qr_token(token)

    def test_current_hold_status_invalidates_token(self):
        token = self.issue_token()

        connection = self.get_test_connection()

        try:
            connection.execute("""
                UPDATE library_records
                SET clearance_status = 'HOLD'
                WHERE student_no = ?
            """, ("2026-12345",))
            connection.commit()
        finally:
            connection.close()

        with self.assertRaises(qr_service.QRTokenError):
            qr_service.verify_qr_token(token)

    def test_loa_student_cannot_receive_token(self):
        connection = self.get_test_connection()

        try:
            connection.execute("""
                UPDATE students
                SET status = 'LOA'
                WHERE student_no = ?
            """, ("2026-12345",))
            connection.commit()
        finally:
            connection.close()

        with self.assertRaises(qr_service.QRTokenError):
            qr_service.issue_qr_token(1, 1)

    def test_database_stores_hash_not_original_token(self):
        token = self.issue_token()

        connection = self.get_test_connection()

        try:
            row = connection.execute("""
                SELECT token_hash
                FROM clearance_qr_tokens
            """).fetchone()
        finally:
            connection.close()

        self.assertIsNotNone(row)
        self.assertNotEqual(row[0], token)
        self.assertEqual(len(row[0]), 64)

        self.assertEqual(
            row[0],
            hashlib.sha256(
                qr_service._get_serializer().loads(token)["jti"].encode()
            ).hexdigest()
        )



    def test_build_verification_url(self):
        with patch.dict(
            "os.environ",
            {"PUBLIC_BASE_URL": "http://192.168.1.9:5000"}
        ):
            url = qr_service.build_verification_url("TEST-TOKEN")

        self.assertEqual(
            url,
            "http://192.168.1.9:5000/clearance/verify#TEST-TOKEN"
        )

    def test_generate_qr_image(self):
        with patch.dict(
            "os.environ",
            {"PUBLIC_BASE_URL": "http://192.168.1.9:5000"}
        ):
            image = qr_service.generate_qr_image("TEST-TOKEN")

        self.assertTrue(
            image.startswith("data:image/png;base64,")
        )

        self.assertGreater(len(image), 100)


if __name__ == "__main__":
    unittest.main()

