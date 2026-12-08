import hashlib
import os
import secrets
from datetime import datetime, timedelta, timezone

from itsdangerous import URLSafeTimedSerializer, BadSignature

from database.db import get_connection
from database.clearance_engine import determine_overall_status
from app.services.privacy_service import mask_student_number


QR_TOKEN_SALT = "dnsc-clearance-qr-v1"
QR_TOKEN_MAX_AGE = 7 * 24 * 60 * 60


class QRTokenError(Exception):
    """Raised when a QR token cannot be issued or verified."""


def _get_serializer():
    secret = os.environ.get("QR_TOKEN_SECRET")

    if not secret:
        raise RuntimeError("QR_TOKEN_SECRET is not configured.")

    return URLSafeTimedSerializer(
        secret_key=secret,
        salt=QR_TOKEN_SALT
    )


def _utc_now():
    return datetime.now(timezone.utc)


def _parse_datetime(value):
    parsed = datetime.fromisoformat(value)

    if parsed.tzinfo is None:
        parsed = parsed.replace(tzinfo=timezone.utc)

    return parsed.astimezone(timezone.utc)


def _hash_token_id(token_id):
    return hashlib.sha256(token_id.encode("utf-8")).hexdigest()


def _get_current_clearance_status(cursor, student_no, term):
    """Read current source records without changing the database."""

    cursor.execute(
        "SELECT status FROM students WHERE student_no = ?",
        (student_no,)
    )
    student = cursor.fetchone()

    if student is None:
        return None

    student_status = student[0]

    cursor.execute("""
        SELECT clearance_status
        FROM library_records
        WHERE student_no = ? AND term = ?
    """, (student_no, term))
    library = cursor.fetchone()

    library_status = library[0] if library else "PENDING"

    cursor.execute("""
        SELECT balance
        FROM accounting_records
        WHERE student_no = ? AND term = ?
    """, (student_no, term))
    accounting = cursor.fetchone()

    if accounting is None:
        accounting_status = "PENDING"
    elif float(accounting[0]) > 0:
        accounting_status = "HOLD"
    else:
        accounting_status = "CLEARED"

    cursor.execute("""
        SELECT clearance_status
        FROM student_affairs_clearances
        WHERE student_no = ? AND term = ?
    """, (student_no, term))
    student_affairs = cursor.fetchone()

    cursor.execute("""
        SELECT COUNT(*)
        FROM student_affairs_records
        WHERE student_no = ?
          AND term = ?
          AND status = 'OUTSTANDING'
    """, (student_no, term))

    outstanding_count = cursor.fetchone()[0]

    if outstanding_count > 0:
        student_affairs_status = "HOLD"
    elif student_affairs is None:
        student_affairs_status = "PENDING"
    else:
        student_affairs_status = student_affairs[0]

    overall_status = determine_overall_status(
        student_status,
        library_status,
        accounting_status,
        student_affairs_status
    )

    return {
        "student_status": student_status,
        "library_status": library_status,
        "accounting_status": accounting_status,
        "student_affairs_status": student_affairs_status,
        "overall_status": overall_status
    }


def _is_fully_cleared(statuses):
    if statuses is None:
        return False

    return (
        statuses["student_status"] == "ENROLLED"
        and statuses["library_status"] == "CLEARED"
        and statuses["accounting_status"] == "CLEARED"
        and statuses["student_affairs_status"] == "CLEARED"
        and statuses["overall_status"] == "CLEARED"
    )


def issue_qr_token(clearance_record_id, issued_by):
    """Issue a new seven-day QR token for a currently cleared record."""

    connection = get_connection()

    try:
        cursor = connection.cursor()

        cursor.execute("""
            SELECT
                id,
                student_no,
                term,
                overall_status
            FROM clearance_records
            WHERE id = ?
        """, (clearance_record_id,))

        record = cursor.fetchone()

        if record is None:
            raise QRTokenError("Clearance record was not found.")

        record_id, student_no, term, stored_overall_status = record

        current_statuses = _get_current_clearance_status(
            cursor,
            student_no,
            term
        )

        if (
            stored_overall_status != "CLEARED"
            or not _is_fully_cleared(current_statuses)
        ):
            raise QRTokenError(
                "A QR slip can only be issued for a currently cleared student."
            )

        now = _utc_now()
        expires_at = now + timedelta(seconds=QR_TOKEN_MAX_AGE)

        issued_at_text = now.isoformat(timespec="seconds")
        expires_at_text = expires_at.isoformat(timespec="seconds")

        token_id = secrets.token_urlsafe(32)

        token = _get_serializer().dumps({
            "jti": token_id,
            "record_id": record_id
        })

        token_hash = _hash_token_id(token_id)

        cursor.execute("""
            UPDATE clearance_qr_tokens
            SET revoked_at = ?
            WHERE clearance_record_id = ?
              AND revoked_at IS NULL
        """, (issued_at_text, record_id))

        cursor.execute("""
            INSERT INTO clearance_qr_tokens (
                token_hash,
                clearance_record_id,
                issued_by,
                issued_at,
                expires_at
            )
            VALUES (?, ?, ?, ?, ?)
        """, (
            token_hash,
            record_id,
            issued_by,
            issued_at_text,
            expires_at_text
        ))

        connection.commit()

        return {
            "token": token,
            "issued_at": issued_at_text,
            "expires_at": expires_at_text
        }

    except Exception:
        connection.rollback()
        raise

    finally:
        connection.close()


def verify_qr_token(token):
    """Verify a token and return minimal student clearance information."""

    try:
        payload = _get_serializer().loads(
            token,
            max_age=QR_TOKEN_MAX_AGE
        )
    except BadSignature:
        raise QRTokenError("The QR token is invalid or expired.")

    if not isinstance(payload, dict):
        raise QRTokenError("The QR token is invalid.")

    token_id = payload.get("jti")
    record_id = payload.get("record_id")

    if (
        not isinstance(token_id, str)
        or not token_id
        or not isinstance(record_id, int)
        or isinstance(record_id, bool)
    ):
        raise QRTokenError("The QR token is invalid.")

    connection = get_connection()

    try:
        cursor = connection.cursor()

        token_hash = _hash_token_id(token_id)

        cursor.execute("""
            SELECT
                q.revoked_at,
                q.expires_at,
                c.id,
                c.student_no,
                c.term,
                c.library_status,
                c.accounting_status,
                c.student_affairs_status,
                c.overall_status,
                s.first_name,
                s.last_name
            FROM clearance_qr_tokens q
            JOIN clearance_records c
                ON c.id = q.clearance_record_id
            JOIN students s
                ON s.student_no = c.student_no
            WHERE q.token_hash = ?
              AND q.clearance_record_id = ?
        """, (token_hash, record_id))

        record = cursor.fetchone()

        if record is None:
            raise QRTokenError("The QR token is not recognized.")

        (
            revoked_at,
            expires_at_text,
            stored_record_id,
            student_no,
            term,
            stored_library_status,
            stored_accounting_status,
            stored_student_affairs_status,
            stored_overall_status,
            first_name,
            last_name
        ) = record

        if revoked_at is not None:
            raise QRTokenError("This QR token has been revoked.")

        try:
            expires_at = _parse_datetime(expires_at_text)
        except (TypeError, ValueError):
            raise QRTokenError("The QR token has an invalid expiration.")

        if _utc_now() >= expires_at:
            raise QRTokenError("This QR token has expired.")

        current_statuses = _get_current_clearance_status(
            cursor,
            student_no,
            term
        )

        if (
            stored_record_id != record_id
            or stored_overall_status != "CLEARED"
            or stored_library_status != "CLEARED"
            or stored_accounting_status != "CLEARED"
            or stored_student_affairs_status != "CLEARED"
            or not _is_fully_cleared(current_statuses)
        ):
            raise QRTokenError(
                "The student's current clearance is not fully cleared."
            )

        return {
            "valid": True,
            "student_name": f"{first_name} {last_name}",
            "student_no": mask_student_number(student_no),
            "term": term,
            "library_status": current_statuses["library_status"],
            "accounting_status": current_statuses["accounting_status"],
            "student_affairs_status": current_statuses["student_affairs_status"],
            "overall_status": current_statuses["overall_status"],
            "expires_at": expires_at_text
        }

    finally:
        connection.close()


def build_verification_url(token):
    """Build a phone-accessible verification URL without query parameters."""

    from urllib.parse import urlsplit

    base_url = os.environ.get("PUBLIC_BASE_URL", "").strip()

    if not base_url:
        raise RuntimeError("PUBLIC_BASE_URL is not configured.")

    parsed = urlsplit(base_url)

    if (
        parsed.scheme not in ("http", "https")
        or not parsed.netloc
        or parsed.username
        or parsed.password
        or parsed.query
        or parsed.fragment
    ):
        raise RuntimeError("PUBLIC_BASE_URL is invalid.")

    if not isinstance(token, str) or not token:
        raise ValueError("A valid QR token is required.")

    return f"{base_url.rstrip('/')}/clearance/verify#{token}"


def generate_qr_image(token):
    """Generate an in-memory PNG QR code as a Base64 data URL."""

    import base64
    import io
    import qrcode

    verification_url = build_verification_url(token)

    qr = qrcode.QRCode(
        version=None,
        error_correction=qrcode.constants.ERROR_CORRECT_M,
        box_size=8,
        border=4
    )

    qr.add_data(verification_url)
    qr.make(fit=True)

    image = qr.make_image(
        fill_color="black",
        back_color="white"
    )

    image_buffer = io.BytesIO()
    image.save(image_buffer, format="PNG")

    encoded_image = base64.b64encode(
        image_buffer.getvalue()
    ).decode("ascii")

    return f"data:image/png;base64,{encoded_image}"
