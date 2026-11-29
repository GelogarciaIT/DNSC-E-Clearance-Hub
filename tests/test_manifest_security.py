import hashlib
import hmac
import json
import tempfile
import unittest

from pathlib import Path
from unittest.mock import patch

from starter_kit import verify_manifest


class ManifestSecurityTests(unittest.TestCase):

    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.test_folder = Path(self.temp_dir.name)

        self.source_file = (
            self.test_folder / "accounting_balances_2026-11-20.csv"
        )

        self.manifest_path = Path(
            str(self.source_file) + ".manifest.json"
        )

        self.key = "test-only-secret-key"
        self.nonce = "a" * 32

        self.source_file.write_text(
            "StudentNo,Name,Term\n2023-59928,Test Student,1S 2026-2027\n",
            encoding="utf-8"
        )

        self.manifest = {
            "file": self.source_file.name,
            "source": "accounting",
            "sha256": hashlib.sha256(
                self.source_file.read_bytes()
            ).hexdigest(),
            "record_count": 1,
            "created_at": "2026-11-20T22:00:00+08:00",
            "nonce": self.nonce
        }

        self.write_signed_manifest()

        self.archive_folder = self.test_folder / "archive"
        self.archive_folder.mkdir()

        self.archive_patch = patch.object(
            verify_manifest,
            "ARCHIVE_FOLDER",
            self.archive_folder
        )
        self.archive_patch.start()

        self.environment_patch = patch.dict(
            "os.environ",
            {"STARTER_HMAC_KEY": self.key}
        )
        self.environment_patch.start()

    def tearDown(self):
        self.archive_patch.stop()
        self.environment_patch.stop()
        self.temp_dir.cleanup()

    def write_signed_manifest(self):

        body = json.dumps(
            self.manifest,
            sort_keys=True,
            separators=(",", ":")
        ).encode()

        self.manifest["signature"] = hmac.new(
            self.key.encode(),
            body,
            hashlib.sha256
        ).hexdigest()

        self.manifest_path.write_text(
            json.dumps(self.manifest),
            encoding="utf-8"
        )

    def test_accepts_valid_new_manifest(self):
        verify_manifest.verify_manifest(self.source_file)

    def test_rejects_tampered_source_file(self):

        self.source_file.write_text(
            "Modified accounting data",
            encoding="utf-8"
        )

        with self.assertRaisesRegex(
            ValueError,
            "Source file hash does not match manifest"
        ):
            verify_manifest.verify_manifest(self.source_file)

    def test_rejects_previously_used_nonce(self):

        archived_manifest = (
            self.archive_folder / "previous.manifest.json"
        )

        archived_manifest.write_text(
            json.dumps(self.manifest),
            encoding="utf-8"
        )

        with self.assertRaisesRegex(
            ValueError,
            "Manifest replay detected"
        ):
            verify_manifest.verify_manifest(self.source_file)


    def test_rejects_invalid_signature(self):

        self.manifest["record_count"] = 999

        self.manifest_path.write_text(
            json.dumps(self.manifest),
            encoding="utf-8"
        )

        with self.assertRaisesRegex(
            ValueError,
            "Manifest signature is invalid"
        ):
            verify_manifest.verify_manifest(self.source_file)


if __name__ == "__main__":
    unittest.main()