
import csv
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from importers import library_importer, accounting_importer


class ImporterRejectLogTestCase(unittest.TestCase):

    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp_dir.cleanup)

        self.temp_path = Path(self.temp_dir.name)

    def read_csv(self, path):
        with path.open(
            "r",
            newline="",
            encoding="utf-8"
        ) as file:
            return list(csv.DictReader(file))

    
    def test_library_creates_timestamped_reject_log(self):

        reject_file = self.temp_path / "library_rejects.csv"
        

        with patch.object(
            library_importer,
            "REJECT_FILE",
            reject_file
        ):
            library_importer.write_reject_log([{
                "card": "LIB-TEST",
                "studentNo": "2025-12345",
                "name": "TEST, Student",
                "rejection_reason": "Test rejection"
            }])

        rows = self.read_csv(reject_file)

        self.assertEqual(len(rows), 1)
        self.assertTrue(rows[0]["import_timestamp"])
        self.assertEqual(rows[0]["card"], "LIB-TEST")

    def test_library_appends_without_overwriting(self):

        reject_file = self.temp_path / "library_append.csv"

        with patch.object(
            library_importer,
            "REJECT_FILE",
            reject_file
        ):
            library_importer.write_reject_log([{
                "card": "LIB-001",
                "studentNo": "2025-11111",
                "name": "FIRST, Student",
                "rejection_reason": "First rejection"
            }])

            library_importer.write_reject_log([{
                "card": "LIB-002",
                "studentNo": "2025-22222",
                "name": "SECOND, Student",
                "rejection_reason": "Second rejection"
            }])

            library_importer.write_reject_log([])

        rows = self.read_csv(reject_file)

        self.assertEqual(len(rows), 2)
        self.assertEqual(rows[0]["card"], "LIB-001")
        self.assertEqual(rows[1]["card"], "LIB-002")

    def test_accounting_records_source_row_and_timestamp(self):

        reject_file = self.temp_path / "accounting_rejects.csv"

        with patch.object(
            accounting_importer,
            "REJECT_FILE",
            reject_file
        ):
            accounting_importer.write_reject_log([{
                "source_row": 7,
                "record": {
                    "StudentNo": "2025-12345",
                    "Name": "TEST, Student"
                },
                "errors": ["Invalid test record"]
            }])

        rows = self.read_csv(reject_file)

        self.assertEqual(len(rows), 1)
        self.assertTrue(rows[0]["import_timestamp"])
        self.assertEqual(rows[0]["source_row"], "7")
        self.assertEqual(rows[0]["StudentNo"], "2025-12345")

    def test_accounting_appends_without_overwriting(self):

        reject_file = self.temp_path / "accounting_append.csv"

        with patch.object(
            accounting_importer,
            "REJECT_FILE",
            reject_file
        ):
            accounting_importer.write_reject_log([{
                "source_row": 5,
                "record": {
                    "StudentNo": "2025-11111",
                    "Name": "FIRST, Student"
                },
                "errors": ["First rejection"]
            }])

            accounting_importer.write_reject_log([{
                "source_row": 9,
                "record": {
                    "StudentNo": "2025-22222",
                    "Name": "SECOND, Student"
                },
                "errors": ["Second rejection"]
            }])

            accounting_importer.write_reject_log([])

        rows = self.read_csv(reject_file)

        self.assertEqual(len(rows), 2)
        self.assertEqual(rows[0]["source_row"], "5")
        self.assertEqual(rows[1]["source_row"], "9")


if __name__ == "__main__":
    unittest.main()
