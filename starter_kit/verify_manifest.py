
"""Strict manifest validation and HMAC-SHA256 verification."""

import hashlib
import hmac
import json
import os
import re
import sys

from datetime import datetime
from pathlib import Path


ALLOWED_FILES = {
    "accounting_balances_2026-11-20.csv": "accounting",
    "library_export_2026-11-20.xml": "library"
}

ALLOWED_FIELDS = {
    "file",
    "source",
    "sha256",
    "record_count",
    "created_at",
    "nonce",
    "signature"
}

ARCHIVE_FOLDER = (
    Path(__file__).resolve().parent.parent / "archive"
)


def nonce_has_been_used(nonce):

    if not ARCHIVE_FOLDER.exists():
        return False

    for manifest_path in ARCHIVE_FOLDER.rglob("*.manifest.json"):

        try:
            with open(manifest_path, "r", encoding="utf-8") as file:
                archived_manifest = json.load(
                    file,
                    object_pairs_hook=reject_duplicate_keys
                )

        except (OSError, ValueError, json.JSONDecodeError):
            raise ValueError(
                "Unable to validate archived manifest history."
            )

        if (
            isinstance(archived_manifest, dict)
            and archived_manifest.get("nonce") == nonce
        ):
            return True

    return False


def reject_duplicate_keys(pairs):
    result = {}

    for key, value in pairs:
        if key in result:
            raise ValueError("Duplicate manifest field.")

        result[key] = value

    return result


def verify_manifest(path):

    key = os.environ.get("STARTER_HMAC_KEY", "").encode()

    if not key:
        raise ValueError("STARTER_HMAC_KEY is not configured.")

    filename = Path(path).name

    if filename not in ALLOWED_FILES:
        raise ValueError("Unsupported source file.")

    expected_source = ALLOWED_FILES[filename]
    manifest_path = Path(str(path) + ".manifest.json")

    # Load manifest safely
    with open(manifest_path, "r", encoding="utf-8") as file:
        manifest = json.load(
            file,
            object_pairs_hook=reject_duplicate_keys
        )

    if not isinstance(manifest, dict):
        raise ValueError("Manifest must be a JSON object.")

    # Exact field allow-list
    if set(manifest.keys()) != ALLOWED_FIELDS:
        raise ValueError("Unsupported or missing manifest fields.")

    # Validate filename and source
    if manifest["file"] != filename:
        raise ValueError("Manifest filename does not match source file.")

    if manifest["source"] != expected_source:
        raise ValueError("Manifest source does not match expected office.")

    # Validate SHA-256 hash
    if (
        not isinstance(manifest["sha256"], str)
        or re.fullmatch(r"[a-fA-F0-9]{64}", manifest["sha256"]) is None
    ):
        raise ValueError("Invalid manifest SHA-256 value.")

    # Validate record count (bool is not accepted as integer)
    if (
        not isinstance(manifest["record_count"], int)
        or isinstance(manifest["record_count"], bool)
        or manifest["record_count"] < 0
    ):
        raise ValueError("Invalid manifest record count.")

    # Validate timestamp and require timezone
    if not isinstance(manifest["created_at"], str):
        raise ValueError("Invalid manifest timestamp.")

    try:
        timestamp = datetime.fromisoformat(manifest["created_at"])
    except ValueError:
        raise ValueError("Invalid manifest timestamp.")

    if timestamp.tzinfo is None:
        raise ValueError("Manifest timestamp must include a timezone.")

    # Validate nonce
    if (
        not isinstance(manifest["nonce"], str)
        or re.fullmatch(r"[a-fA-F0-9]{32}", manifest["nonce"]) is None
    ):
        raise ValueError("Invalid manifest nonce.")

    # Validate signature format
    if (
        not isinstance(manifest["signature"], str)
        or re.fullmatch(r"[a-fA-F0-9]{64}", manifest["signature"]) is None
    ):
        raise ValueError("Invalid manifest signature format.")

    # Recreate the original signed message.
    body = json.dumps(
        {
            field: value
            for field, value in manifest.items()
            if field != "signature"
        },
        sort_keys=True,
        separators=(",", ":")
    ).encode()

    expected_signature = hmac.new(
        key,
        body,
        hashlib.sha256
    ).hexdigest()

    if not hmac.compare_digest(
        expected_signature,
        manifest["signature"]
    ):
        raise ValueError("Manifest signature is invalid.")

    # Verify actual source file hash
    with open(path, "rb") as file:
        actual_hash = hashlib.sha256(file.read()).hexdigest()

    if not hmac.compare_digest(actual_hash, manifest["sha256"]):
        raise ValueError("Source file hash does not match manifest.")

    # Reject previously processed manifests.
    if nonce_has_been_used(manifest["nonce"]):
        raise ValueError("Manifest replay detected: nonce already used.")

    print(
        f"OK {path}: signature and hash valid, "
        f"{manifest['record_count']} records, "
        f"source={manifest['source']}"
    )

    return manifest


if __name__ == "__main__":

    try:
        if len(sys.argv) != 2:
            raise ValueError("Expected exactly one source file argument.")

        verify_manifest(sys.argv[1])

    except (ValueError, OSError, json.JSONDecodeError) as error:
        sys.exit(f"REJECTED: {error}")
