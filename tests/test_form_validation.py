import os
import unittest
from unittest.mock import patch

os.environ.setdefault(
    "FLASK_SECRET_KEY",
    "test-only-secret-key"
)

from app import create_app
from app.routes import has_unexpected_form_fields
from app.services.student_affairs_service import (
    add_student_affairs_obligation
)

from app.services.student_affairs_service import (
    add_student_affairs_obligation
)


class FormValidationTestCase(unittest.TestCase):

    def setUp(self):
        self.app = create_app()
        self.app.config["TESTING"] = True
        self.app.config["WTF_CSRF_ENABLED"] = False
        self.client = self.app.test_client()

    def login_as_student_affairs(self):
        with self.client.session_transaction() as session:
            session["user_id"] = 1
            session["username"] = "test_staff"
            session["role"] = "STAFF"
            session["office"] = "STUDENT_AFFAIRS"
            session["session_version"] = 0

    def test_form_helper_allows_expected_fields(self):
        with self.app.test_request_context(
            "/login",
            method="POST",
            data={
                "username": "test_user",
                "password": "test_password",
                "csrf_token": "test-token"
            }
        ):
            self.assertFalse(
                has_unexpected_form_fields({"username", "password"})
            )

    def test_form_helper_rejects_unexpected_fields(self):
        with self.app.test_request_context(
            "/login",
            method="POST",
            data={
                "username": "test_user",
                "password": "test_password",
                "unexpected": "value"
            }
        ):
            self.assertTrue(
                has_unexpected_form_fields({"username", "password"})
            )

    def test_login_rejects_unexpected_fields(self):
        response = self.client.post(
            "/login",
            data={
                "username": "test_user",
                "password": "test_password",
                "unexpected": "value"
            }
        )

        self.assertEqual(response.status_code, 200)
        self.assertIn(
            b"Unexpected form fields submitted.",
            response.data
        )

    def test_student_affairs_route_rejects_unexpected_fields(self):
        self.login_as_student_affairs()

        response = self.client.post(
            "/staff/student-affairs/add",
            data={
                "student_no": "2026-12345",
                "obligation_type": "ORGANIZATION",
                "description": "Test obligation",
                "unexpected": "value"
            }
        )

        self.assertEqual(response.status_code, 302)
        self.assertEqual(
            response.headers["Location"],
            "/staff/student-affairs"
        )

    def test_service_rejects_invalid_student_number(self):
        with self.assertRaisesRegex(
            ValueError,
            "Invalid student number format"
        ):
            add_student_affairs_obligation(
                "INVALID",
                "1S 2026-2027",
                "ORGANIZATION",
                "Test obligation",
                1,
                "test_staff",
                "STAFF",
                "STUDENT_AFFAIRS"
            )

    def test_service_rejects_description_over_500_characters(self):
        with self.assertRaisesRegex(
            ValueError,
            "must not exceed 500 characters"
        ):
            add_student_affairs_obligation(
                "2026-12345",
                "1S 2026-2027",
                "ORGANIZATION",
                "A" * 501,
                1,
                "test_staff",
                "STAFF",
                "STUDENT_AFFAIRS"
            )


if __name__ == "__main__":
    unittest.main()