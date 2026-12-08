
import os
import unittest
from unittest.mock import patch

os.environ.setdefault(
    "FLASK_SECRET_KEY",
    "test-only-secret-key"
)

from app import create_app


class OfficeAPITestCase(unittest.TestCase):

    def setUp(self):
        self.app = create_app()
        self.app.config["TESTING"] = True
        self.app.config["WTF_CSRF_ENABLED"] = False

        self.client = self.app.test_client()

    def login_as(self, role, office=None, student_no=None):
        with self.client.session_transaction() as session:
            session["user_id"] = 1
            session["username"] = "test_user"
            session["role"] = role
            session["office"] = office
            session["student_no"] = student_no
            session["session_version"] = 0

    def test_library_requires_login(self):
        response = self.client.get("/api/library/records")
        self.assertEqual(response.status_code, 401)

    def test_accounting_requires_login(self):
        response = self.client.get("/api/accounting/records")
        self.assertEqual(response.status_code, 401)

    def test_accounting_staff_cannot_access_library(self):
        self.login_as("STAFF", "ACCOUNTING")

        response = self.client.get("/api/library/records")
        self.assertEqual(response.status_code, 403)

    def test_library_staff_can_access_library(self):
        self.login_as("STAFF", "LIBRARY")

        with patch(
            "app.api_routes.get_library_records",
            return_value=[]
        ):
            response = self.client.get("/api/library/records")

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json["count"], 0)

    def test_library_staff_cannot_access_accounting(self):
        self.login_as("STAFF", "LIBRARY")

        response = self.client.get("/api/accounting/records")
        self.assertEqual(response.status_code, 403)

    def test_accounting_staff_can_access_accounting(self):
        self.login_as("STAFF", "ACCOUNTING")

        with patch(
            "app.api_routes.get_accounting_records",
            return_value=[]
        ):
            response = self.client.get("/api/accounting/records")

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json["count"], 0)

    def test_admin_can_access_both_offices(self):
        self.login_as("ADMIN")

        with patch(
            "app.api_routes.get_library_records",
            return_value=[]
        ), patch(
            "app.api_routes.get_accounting_records",
            return_value=[]
        ):
            library_response = self.client.get(
                "/api/library/records"
            )

            accounting_response = self.client.get(
                "/api/accounting/records"
            )

        self.assertEqual(library_response.status_code, 200)
        self.assertEqual(accounting_response.status_code, 200)

    def test_library_update_uses_service(self):
        self.login_as("STAFF", "LIBRARY")

        with patch(
            "app.api_routes.update_library_record",
            return_value="HOLD"
        ) as mock_update:

            response = self.client.patch(
                "/api/library/records/1",
                json={
                    "unreturned_books": 1,
                    "unpaid_fines": 0
                }
            )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(
            response.json["clearance_status"],
            "HOLD"
        )
        mock_update.assert_called_once_with(
            1,
            1,
            0,
            1,
            "test_user",
            "STAFF",
            "LIBRARY"
        )

    def test_accounting_payment_uses_service(self):
        self.login_as("STAFF", "ACCOUNTING")

        with patch(
            "app.api_routes.record_accounting_payment",
            return_value=500.00
        ) as mock_payment:

            response = self.client.post(
                "/api/accounting/payments/33",
                json={
                    "amount": 100.00,
                    "payment_date": "2026-11-27"
                }
            )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json["new_balance"], 500.00)
        mock_payment.assert_called_once_with(
            33,
            100.00,
            "2026-11-27",
            1,
            "test_user",
             "STAFF",
            "ACCOUNTING"
        )


    def test_student_affairs_add_obligation_uses_service(self):
        self.login_as("STAFF", "STUDENT_AFFAIRS")

        with patch(
            "app.api_routes.add_student_affairs_obligation",
            return_value=True
        ) as mock_add:

            response = self.client.post(
                "/api/student-affairs/obligations",
                json={
                    "student_no": "2023-59928",
                    "obligation_type": "ORGANIZATION",
                    "description": "Unpaid organization obligation"
                }
            )

        self.assertEqual(response.status_code, 201)

        mock_add.assert_called_once_with(
            "2023-59928",
            mock_add.call_args.args[1],
            "ORGANIZATION",
            "Unpaid organization obligation",
            1,
            "test_user",
            "STAFF",
            "STUDENT_AFFAIRS"
        )

    def test_student_affairs_clear_obligation_uses_service(self):
        self.login_as("STAFF", "STUDENT_AFFAIRS")

        with patch(
            "app.api_routes.clear_student_affairs_obligation",
            return_value=True
        ) as mock_clear:

            response = self.client.patch(
                "/api/student-affairs/obligations/10",
                json={"status": "CLEARED"}
            )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json["status"], "CLEARED")

        mock_clear.assert_called_once_with(
            10,
            1,
            "test_user",
            "STAFF",
            "STUDENT_AFFAIRS"
        )

    def test_student_affairs_review_uses_service(self):
        self.login_as("STAFF", "STUDENT_AFFAIRS")

        with patch(
            "app.api_routes.review_student_affairs_clearance",
            return_value=True
        ) as mock_review:

            response = self.client.post(
                "/api/student-affairs/review/2023-59928",
                json={"term": "1S 2026-2027"}
            )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json["status"], "CLEARED")

        mock_review.assert_called_once_with(
            "2023-59928",
            mock_review.call_args.args[1],
            1,
            "test_user",
            "STAFF",
            "STUDENT_AFFAIRS"
        )


    def test_masked_report_masks_student_numbers_for_admin(self):
        self.login_as("ADMIN")

        with patch("app.routes.get_connection") as mock_get_connection:
            mock_connection = mock_get_connection.return_value
            mock_cursor = mock_connection.cursor.return_value

            mock_cursor.fetchall.return_value = [
                (
                    "2023-59928",
                    "1S 2026-2027",
                    "CLEARED",
                    "CLEARED",
                    "CLEARED",
                    "CLEARED",
                    "2026-11-29"
                )
            ]

            response = self.client.get(
                "/registrar/export/masked-clearance.csv"
            )

        report = response.data.decode("utf-8")

        self.assertEqual(response.status_code, 200)
        self.assertIn("******9928", report)
        self.assertNotIn("2023-59928", report)

    def test_registrar_staff_can_access_masked_report(self):
        self.login_as("STAFF", "REGISTRAR")

        with patch("app.routes.get_connection") as mock_get_connection:
            mock_cursor = (
                mock_get_connection.return_value.cursor.return_value
            )
            mock_cursor.fetchall.return_value = []

            response = self.client.get(
                "/registrar/export/masked-clearance.csv"
            )

        self.assertEqual(response.status_code, 200)

    def test_non_registrar_staff_cannot_access_masked_report(self):
        self.login_as("STAFF", "LIBRARY")

        response = self.client.get(
            "/registrar/export/masked-clearance.csv"
        )

        self.assertEqual(response.status_code, 403)

    def test_masked_report_requires_login(self):
        response = self.client.get(
            "/registrar/export/masked-clearance.csv"
        )

        self.assertEqual(response.status_code, 302)

    def test_student_affairs_rejects_invalid_student_number(self):
        self.login_as("STAFF", "STUDENT_AFFAIRS")

        invalid_numbers = [
            "ABC-123",
            "2023-123456",
            "202-12345",
            "2023-1234"
        ]

        with patch(
            "app.api_routes.add_student_affairs_obligation"
        ) as mock_add:

            for student_no in invalid_numbers:
                response = self.client.post(
                    "/api/student-affairs/obligations",
                    json={
                        "student_no": student_no,
                        "obligation_type": "ORGANIZATION",
                        "description": "Test obligation"
                    }
                )

                self.assertEqual(
                    response.status_code,
                    400,
                    msg=f"Accepted invalid student number: {student_no}"
                )

            mock_add.assert_not_called()

    def test_student_affairs_review_rejects_invalid_student_number(self):
        self.login_as("STAFF", "STUDENT_AFFAIRS")

        invalid_numbers = [
            "ABC-123",
            "2023-123456",
            "202-12345",
            "2023-1234"
        ]

        with patch(
            "app.api_routes.review_student_affairs_clearance"
        ) as mock_review:

            for student_no in invalid_numbers:
                response = self.client.post(
                    f"/api/student-affairs/review/{student_no}",
                    json={"term": "1S 2026-2027"}
                )

                self.assertEqual(
                    response.status_code,
                    400,
                    msg=f"Accepted invalid student number: {student_no}"
                )

            response = self.client.post(
                "/api/student-affairs/review/2023/59928",
                json={"term": "1S 2026-2027"}
            )

            self.assertEqual(response.status_code, 404)

            mock_review.assert_not_called()


    def test_qr_issuance_requires_login(self):
        response = self.client.post(
            "/api/clearance/2026-12345/qr"
        )

        self.assertEqual(response.status_code, 401)

    def test_student_cannot_issue_another_students_qr(self):
        self.login_as(
            "STUDENT",
            student_no="2026-12345"
        )

        response = self.client.post(
            "/api/clearance/2026-99999/qr"
        )

        self.assertEqual(response.status_code, 403)

    def test_staff_cannot_issue_clearance_qr(self):
        self.login_as("STAFF", "LIBRARY")

        response = self.client.post(
            "/api/clearance/2026-12345/qr"
        )

        self.assertEqual(response.status_code, 403)

    def test_student_can_issue_own_clearance_qr(self):
        self.login_as(
            "STUDENT",
            student_no="2026-12345"
        )

        with patch(
            "app.api_routes.get_connection"
        ) as mock_connection, patch(
            "app.api_routes.issue_qr_token",
            return_value={
                "token": "TEST-ONLY-TOKEN",
                "issued_at": "2026-11-30T10:00:00+00:00",
                "expires_at": "2026-12-07T10:00:00+00:00"
            }
        ) as mock_issue, patch(
            "app.api_routes.generate_qr_image",
            return_value="data:image/png;base64,TEST"
        ):

            mock_connection.return_value.cursor.return_value.fetchone.return_value = (1,)

            response = self.client.post(
                "/api/clearance/2026-12345/qr"
            )

        self.assertEqual(response.status_code, 201)
        self.assertTrue(response.json["qr_image"].startswith(
            "data:image/png;base64,"
        ))

        mock_issue.assert_called_once_with(
            clearance_record_id=1,
            issued_by=1
        )


    def test_qr_verification_requires_login(self):
        response = self.client.post(
            "/api/clearance/qr/verify",
            json={"token": "TEST-TOKEN"}
        )

        self.assertEqual(response.status_code, 401)

    def test_student_cannot_verify_clearance_qr(self):
        self.login_as(
            "STUDENT",
            student_no="2026-12345"
        )

        response = self.client.post(
            "/api/clearance/qr/verify",
            json={"token": "TEST-TOKEN"}
        )

        self.assertEqual(response.status_code, 403)

    def test_library_staff_can_verify_clearance_qr(self):
        self.login_as("STAFF", "LIBRARY")

        with patch(
            "app.api_routes.verify_qr_token",
            return_value={
                "valid": True,
                "student_name": "Test Student",
                "student_no": "******2345",
                "term": "2026-2027",
                "library_status": "CLEARED",
                "accounting_status": "CLEARED",
                "student_affairs_status": "CLEARED",
                "overall_status": "CLEARED"
            }
        ) as mock_verify:

            response = self.client.post(
                "/api/clearance/qr/verify",
                json={"token": "TEST-TOKEN"}
            )

        self.assertEqual(response.status_code, 200)
        self.assertTrue(response.json["valid"])
        mock_verify.assert_called_once_with("TEST-TOKEN")

    def test_qr_verification_rejects_missing_token(self):
        self.login_as("STAFF", "REGISTRAR")

        response = self.client.post(
            "/api/clearance/qr/verify",
            json={}
        )

        self.assertEqual(response.status_code, 400)


if __name__ == "__main__":
    unittest.main(verbosity=2)
