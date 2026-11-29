
import csv
import io
import unittest
from unittest.mock import patch

from app.services.registrar_export_service import (
    protect_csv_value,
    export_students_csv,
)


class TestRegistrarExportService(unittest.TestCase):

    def test_protects_formula_prefixes(self):
        dangerous_values = [
            "=1+1",
            "=1+1",
            "+SUM(A1:A2)",
            "-1+2",
            "@SUM(A1)",
            "\t=1+1",
            "\r=1+1"
        ]

        for value in dangerous_values:
            with self.subTest(value=value):
                self.assertEqual(
                    protect_csv_value(value),
                    "'" + value
                )

    def test_preserves_normal_text(self):
        self.assertEqual(
            protect_csv_value("Juan Dela Cruz"),
            "Juan Dela Cruz"
        )

    def test_handles_none(self):
        self.assertEqual(protect_csv_value(None), "")

    @patch(
        "app.services.registrar_export_service.get_registrar_students"
    )
    def test_csv_export_protects_text_and_preserves_year_level(
        self,
        mock_get_students
    ):
        mock_get_students.return_value = [
            {
                "student_no": "2026-12345",
                "first_name": "=Formula",
                "last_name": "Dela Cruz",
                "program": "BSIT",
                "year_level": 2,
                "email": "student@example.com",
                "status": "ENROLLED"
            }
        ]

        output = export_students_csv()
        rows = list(csv.DictReader(io.StringIO(output)))

        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["first_name"], "'=Formula")
        self.assertEqual(rows[0]["last_name"], "Dela Cruz")
        self.assertEqual(rows[0]["year_level"], "2")


if __name__ == "__main__":
    unittest.main()
