

from functools import wraps
import re

from flask import Blueprint, jsonify, request, session, current_app
from flask_wtf.csrf import generate_csrf

from database.db import get_connection
from database.import_data import ACTIVE_CLEARANCE_TERM

from app.services.qr_service import (
    QRTokenError,
    issue_qr_token,
    verify_qr_token,
    generate_qr_image,
)

from app.services.student_affairs_service import (
    get_student_affairs_records,
    get_student_affairs_obligations,
    add_student_affairs_obligation,
    clear_student_affairs_obligation,
    review_student_affairs_clearance,
)

from app.services.library_service import (
    get_library_records,
    update_library_record,
)

from app.services.accounting_service import (
    get_accounting_records,
    record_accounting_payment,
)


api = Blueprint("api", __name__, url_prefix="/api")


# ==========================================
# CSRF TOKEN
# ==========================================

@api.route("/csrf-token", methods=["GET"])
def get_csrf_token():

    query_error = reject_query_parameters()

    if query_error:
        return query_error

    return jsonify({
        "csrf_token": generate_csrf()
    }), 200



# ==========================================
# API AUTHENTICATION AND ACCESS CONTROL
# ==========================================

def api_login_required(view_function):
    @wraps(view_function)
    def wrapped_view(*args, **kwargs):
        if "user_id" not in session:
            return jsonify({
                "error": "Authentication required."
            }), 401

        return view_function(*args, **kwargs)

    return wrapped_view


def api_role_required(*allowed_roles):
    def decorator(view_function):
        @wraps(view_function)
        def wrapped_view(*args, **kwargs):
            if "user_id" not in session:
                return jsonify({
                    "error": "Authentication required."
                }), 401

            if session.get("role") not in allowed_roles:
                return jsonify({
                    "error": "You do not have permission."
                }), 403

            return view_function(*args, **kwargs)

        return wrapped_view

    return decorator


def student_affairs_required(view_function):
    @wraps(view_function)
    def wrapped_view(*args, **kwargs):
        if "user_id" not in session:
            return jsonify({
                "error": "Authentication required."
            }), 401

        role = session.get("role")
        office = session.get("office")

        if role == "ADMIN":
            return view_function(*args, **kwargs)

        if role == "STAFF" and office == "STUDENT_AFFAIRS":
            return view_function(*args, **kwargs)

        return jsonify({
            "error": "Student Affairs access required."
        }), 403

    return wrapped_view


def library_required(view_function):
    @wraps(view_function)
    def wrapped_view(*args, **kwargs):
        if "user_id" not in session:
            return jsonify({
                "error": "Authentication required."
            }), 401

        if session.get("role") == "ADMIN":
            return view_function(*args, **kwargs)

        if (
            session.get("role") == "STAFF"
            and session.get("office") == "LIBRARY"
        ):
            return view_function(*args, **kwargs)

        return jsonify({
            "error": "Library access required."
        }), 403

    return wrapped_view


def accounting_required(view_function):
    @wraps(view_function)
    def wrapped_view(*args, **kwargs):
        if "user_id" not in session:
            return jsonify({
                "error": "Authentication required."
            }), 401

        if session.get("role") == "ADMIN":
            return view_function(*args, **kwargs)

        if (
            session.get("role") == "STAFF"
            and session.get("office") == "ACCOUNTING"
        ):
            return view_function(*args, **kwargs)

        return jsonify({
            "error": "Accounting access required."
        }), 403

    return wrapped_view


# ==========================================
# INPUT VALIDATION
# ==========================================

def validate_student_no(student_no):
    return (
        isinstance(student_no, str)
        and re.fullmatch(r"\d{4}-\d{5}", student_no) is not None
    )


def reject_query_parameters():
    if request.args:
        return jsonify({
            "error": "Unsupported query parameters."
        }), 400

    return None


def read_json_object(allowed_fields, required_fields):
    if not request.is_json:
        return None, (jsonify({
            "error": "Content-Type must be application/json."
        }), 415)

    payload = request.get_json(silent=True)

    if not isinstance(payload, dict):
        return None, (jsonify({
            "error": "Request body must be a valid JSON object."
        }), 400)

    unknown_fields = set(payload.keys()) - set(allowed_fields)

    if unknown_fields:
        return None, (jsonify({
            "error": "Request contains unsupported fields.",
            "fields": sorted(unknown_fields)
        }), 400)

    missing_fields = set(required_fields) - set(payload.keys())

    if missing_fields:
        return None, (jsonify({
            "error": "Required fields are missing.",
            "fields": sorted(missing_fields)
        }), 400)

    return payload, None


# ==========================================
# 1. GET ALL CLEARANCE RECORDS
# ADMIN ONLY
# ==========================================

@api.route("/clearance", methods=["GET"])
@api_role_required("ADMIN")
def get_all_clearance():

    query_error = reject_query_parameters()

    if query_error:
        return query_error

    connection = get_connection()

    try:
        cursor = connection.cursor()

        cursor.execute("""
            SELECT
                id,
                student_no,
                term,
                library_status,
                accounting_status,
                student_affairs_status,
                overall_status,
                clearance_deadline,
                updated_at
            FROM clearance_records
            WHERE term = ?
            ORDER BY student_no
        """, (ACTIVE_CLEARANCE_TERM,))

        rows = cursor.fetchall()

        records = []

        for row in rows:
            records.append({
                "id": row[0],
                "student_no": row[1],
                "term": row[2],
                "library_status": row[3],
                "accounting_status": row[4],
                "student_affairs_status": row[5],
                "overall_status": row[6],
                "clearance_deadline": row[7],
                "updated_at": row[8],
            })

        return jsonify({
            "term": ACTIVE_CLEARANCE_TERM,
            "count": len(records),
            "data": records
        }), 200

    finally:
        connection.close()



# ==========================================
# ISSUE STUDENT CLEARANCE QR
# ADMIN OR THE STUDENT THEMSELVES
# ==========================================

@api.route("/clearance/<student_no>/qr", methods=["POST"])
@api_login_required
def issue_clearance_qr(student_no):

    query_error = reject_query_parameters()

    if query_error:
        return query_error

    if not validate_student_no(student_no):
        return jsonify({
            "error": "Invalid student number."
        }), 400

    role = session.get("role")

    if role == "STUDENT":
        if session.get("student_no") != student_no:
            return jsonify({
                "error": "You can only generate your own clearance QR."
            }), 403

    elif role != "ADMIN":
        return jsonify({
            "error": "You do not have permission."
        }), 403

    connection = get_connection()

    try:
        cursor = connection.cursor()

        cursor.execute("""
            SELECT id
            FROM clearance_records
            WHERE student_no = ?
              AND term = ?
        """, (student_no, ACTIVE_CLEARANCE_TERM))

        record = cursor.fetchone()

    finally:
        connection.close()

    if record is None:
        return jsonify({
            "error": "No clearance record was found for the active term."
        }), 404

    try:
        issued = issue_qr_token(
            clearance_record_id=record[0],
            issued_by=session["user_id"]
        )

        qr_image = generate_qr_image(issued["token"])

        return jsonify({
            "message": "Clearance QR generated successfully.",
            "qr_image": qr_image,
            "issued_at": issued["issued_at"],
            "expires_at": issued["expires_at"]
        }), 201

    except QRTokenError as error:
        return jsonify({
            "error": str(error)
        }), 409

    except Exception:
        current_app.logger.exception(
            "Unexpected error while issuing a clearance QR."
        )

        return jsonify({
            "error": "Unable to generate the clearance QR at this time."
        }), 500


# ==========================================
# 2. GET ALL STUDENTS
# ADMIN ONLY
# ==========================================

@api.route("/students", methods=["GET"])
@api_role_required("ADMIN")
def get_all_students():

    query_error = reject_query_parameters()

    if query_error:
        return query_error

    connection = get_connection()

    try:
        cursor = connection.cursor()

        cursor.execute("""
            SELECT
                student_no,
                first_name,
                last_name,
                program,
                year_level,
                status
            FROM students
            ORDER BY last_name, first_name
        """)

        rows = cursor.fetchall()

        students = []

        for row in rows:
            students.append({
                "student_no": row[0],
                "first_name": row[1],
                "last_name": row[2],
                "program": row[3],
                "year_level": row[4],
                "status": row[5],
            })

        return jsonify({
            "count": len(students),
            "data": students
        }), 200

    finally:
        connection.close()


# ==========================================
# 3. GET STUDENT AFFAIRS RECORDS
# ADMIN / STUDENT AFFAIRS STAFF
# ==========================================

@api.route("/student-affairs/records", methods=["GET"])
@student_affairs_required
def get_affairs_records():

    query_error = reject_query_parameters()

    if query_error:
        return query_error

    rows = get_student_affairs_records(ACTIVE_CLEARANCE_TERM)

    records = []

    for row in rows:
        records.append({
            "student_no": row[0],
            "first_name": row[1],
            "last_name": row[2],
            "program": row[3],
            "year_level": row[4],
            "status": row[5],
            "outstanding_count": row[6],
        })

    return jsonify({
        "term": ACTIVE_CLEARANCE_TERM,
        "count": len(records),
        "data": records
    }), 200


# ==========================================
# 4. GET STUDENT AFFAIRS OBLIGATIONS
# ADMIN / STUDENT AFFAIRS STAFF
# ==========================================

@api.route("/student-affairs/obligations", methods=["GET"])
@student_affairs_required
def get_affairs_obligations():

    query_error = reject_query_parameters()

    if query_error:
        return query_error

    rows = get_student_affairs_obligations(ACTIVE_CLEARANCE_TERM)

    obligations = []

    for row in rows:
        obligations.append({
            "id": row[0],
            "student_no": row[1],
            "first_name": row[2],
            "last_name": row[3],
            "obligation_type": row[4],
            "description": row[5],
            "status": row[6],
        })

    return jsonify({
        "term": ACTIVE_CLEARANCE_TERM,
        "count": len(obligations),
        "data": obligations
    }), 200


# ==========================================
# 5. ADD STUDENT AFFAIRS OBLIGATION
# ADMIN / STUDENT AFFAIRS STAFF
# ==========================================

@api.route("/student-affairs/obligations", methods=["POST"])
@student_affairs_required
def create_affairs_obligation():

    query_error = reject_query_parameters()

    if query_error:
        return query_error

    payload, error = read_json_object(
        allowed_fields={
            "student_no",
            "obligation_type",
            "description"
        },
        required_fields={
            "student_no",
            "obligation_type",
            "description"
        }
    )

    if error:
        return error

    student_no = payload["student_no"]
    obligation_type = payload["obligation_type"]
    description = payload["description"]

    if not validate_student_no(student_no):
        return jsonify({
            "error": "Invalid student number."
        }), 400

    if not isinstance(obligation_type, str):
        return jsonify({
            "error": "Obligation type must be text."
        }), 400

    if obligation_type.upper() not in ("ORGANIZATION", "EQUIPMENT"):
        return jsonify({
            "error": "Invalid obligation type."
        }), 400

    if not isinstance(description, str):
        return jsonify({
            "error": "Description must be text."
        }), 400

    description = description.strip()

    if not description or len(description) > 500:
        return jsonify({
            "error": "Description must contain 1 to 500 characters."
        }), 400

    try:
        add_student_affairs_obligation(
            student_no,
            ACTIVE_CLEARANCE_TERM,
            obligation_type,
            description,
            session.get("user_id"),
            session.get("username"),
            session.get("role"),
            session.get("office")
        )

        return jsonify({
            "message": "Student Affairs obligation created successfully."
        }), 201

    except ValueError as error:
        message = str(error)

        if message == "Student not found.":
            return jsonify({"error": message}), 404

        return jsonify({"error": message}), 400

    except Exception:
        current_app.logger.exception(
            "Failed to create Student Affairs obligation."
        )

        return jsonify({
            "error": "Unable to create obligation due to a server error."
        }), 500


# ==========================================
# 6. CLEAR STUDENT AFFAIRS OBLIGATION
# ADMIN / STUDENT AFFAIRS STAFF
# ==========================================

@api.route(
    "/student-affairs/obligations/<int:record_id>",
    methods=["PATCH"]
)
@student_affairs_required
def update_affairs_obligation(record_id):

    query_error = reject_query_parameters()

    if query_error:
        return query_error

    payload, error = read_json_object(
        allowed_fields={"status"},
        required_fields={"status"}
    )

    if error:
        return error

    if payload["status"] != "CLEARED":
        return jsonify({
            "error": "Only the CLEARED status is supported."
        }), 400

    try:
        clear_student_affairs_obligation(
            record_id,
            session.get("user_id"),
            session.get("username"),
            session.get("role"),
            session.get("office")
        )

        return jsonify({
            "message": "Student Affairs obligation cleared successfully.",
            "record_id": record_id,
            "status": "CLEARED"
        }), 200

    except ValueError as error:
        return jsonify({
            "error": str(error)
        }), 409

    except Exception:
        current_app.logger.exception(
            "Failed to clear Student Affairs obligation."
        )

        return jsonify({
            "error": "Unable to clear obligation due to a server error."
        }), 500


# ==========================================
# 7. REVIEW STUDENT AFFAIRS CLEARANCE
# ADMIN / STUDENT AFFAIRS STAFF
# ==========================================

@api.route(
    "/student-affairs/review/<student_no>",
    methods=["POST"]
)
@student_affairs_required
def approve_affairs_clearance(student_no):

    query_error = reject_query_parameters()

    if query_error:
        return query_error

    if not validate_student_no(student_no):
        return jsonify({
            "error": "Invalid student number."
        }), 400

    payload, error = read_json_object(
        allowed_fields={"term"},
        required_fields={"term"}
    )

    if error:
        return error

    if payload["term"] != ACTIVE_CLEARANCE_TERM:
        return jsonify({
            "error": "Invalid academic term."
        }), 400

    try:
        review_student_affairs_clearance(
            student_no,
            ACTIVE_CLEARANCE_TERM,
            session.get("user_id"),
            session.get("username"),
            session.get("role"),
            session.get("office")
        )

        return jsonify({
            "message": "Student Affairs clearance approved successfully.",
            "student_no": student_no,
            "term": ACTIVE_CLEARANCE_TERM,
            "status": "CLEARED"
        }), 200

    except ValueError as error:
        message = str(error)

        if message == "Student not found.":
            return jsonify({"error": message}), 404

        return jsonify({"error": message}), 409

    except Exception:
        current_app.logger.exception(
            "Failed to approve Student Affairs clearance."
        )

        return jsonify({
            "error": "Unable to approve clearance due to a server error."
        }), 500



# ==========================================
# 8. GET LIBRARY RECORDS
# ADMIN / LIBRARY STAFF
# ==========================================

@api.route("/library/records", methods=["GET"])
@library_required
def get_library_records_api():

    query_error = reject_query_parameters()

    if query_error:
        return query_error

    rows = get_library_records(ACTIVE_CLEARANCE_TERM)

    records = []

    for row in rows:
        records.append({
            "id": row[0],
            "student_no": row[1],
            "first_name": row[2],
            "last_name": row[3],
            "program": row[4],
            "year_level": row[5],
            "student_status": row[6],
            "unreturned_books": row[7],
            "unpaid_fines": row[8],
            "clearance_status": row[9],
        })

    return jsonify({
        "term": ACTIVE_CLEARANCE_TERM,
        "count": len(records),
        "data": records
    }), 200


# ==========================================
# 9. UPDATE LIBRARY RECORD
# ADMIN / LIBRARY STAFF
# ==========================================

@api.route("/library/records/<int:record_id>", methods=["PATCH"])
@library_required
def update_library_record_api(record_id):

    query_error = reject_query_parameters()

    if query_error:
        return query_error

    payload, error = read_json_object(
        allowed_fields={
            "unreturned_books",
            "unpaid_fines"
        },
        required_fields={
            "unreturned_books",
            "unpaid_fines"
        }
    )

    if error:
        return error

    unreturned_books = payload["unreturned_books"]
    unpaid_fines = payload["unpaid_fines"]

    if (
        isinstance(unreturned_books, bool)
        or not isinstance(unreturned_books, int)
        or unreturned_books < 0
    ):
        return jsonify({
            "error": "Unreturned books must be a non-negative integer."
        }), 400

    if isinstance(unpaid_fines, bool) or not isinstance(
        unpaid_fines, (int, float)
    ):
        return jsonify({
            "error": "Unpaid fines must be a valid number."
        }), 400

    try:
        status = update_library_record(
             record_id,
             unreturned_books,
            unpaid_fines,
            session.get("user_id"),
            session.get("username"),
            session.get("role"),
            session.get("office")
        )

        return jsonify({
            "message": "Library record updated successfully.",
            "record_id": record_id,
            "clearance_status": status
        }), 200

    except ValueError as error:
        message = str(error)

        if message == "Library record not found.":
            return jsonify({"error": message}), 404

        return jsonify({"error": message}), 400

    except Exception:
        current_app.logger.exception(
            "Failed to update Library record."
        )

        return jsonify({
            "error": "Unable to update Library record."
        }), 500


# ==========================================
# 10. GET ACCOUNTING RECORDS
# ADMIN / ACCOUNTING STAFF
# ==========================================

@api.route("/accounting/records", methods=["GET"])
@accounting_required
def get_accounting_records_api():

    query_error = reject_query_parameters()

    if query_error:
        return query_error

    rows = get_accounting_records(ACTIVE_CLEARANCE_TERM)

    records = []

    for row in rows:
        records.append({
            "id": row[0],
            "student_no": row[1],
            "first_name": row[2],
            "last_name": row[3],
            "program": row[4],
            "year_level": row[5],
            "student_status": row[6],
            "assessed": row[7],
            "paid": row[8],
            "balance": row[9],
            "last_payment_date": row[10],
            "clearance_status": row[11],
        })

    return jsonify({
        "term": ACTIVE_CLEARANCE_TERM,
        "count": len(records),
        "data": records
    }), 200


# ==========================================
# 11. RECORD ACCOUNTING PAYMENT
# ADMIN / ACCOUNTING STAFF
# ==========================================

@api.route(
    "/accounting/payments/<int:record_id>",
    methods=["POST"]
)
@accounting_required
def create_accounting_payment(record_id):

    query_error = reject_query_parameters()

    if query_error:
        return query_error

    payload, error = read_json_object(
        allowed_fields={
            "amount",
            "payment_date"
        },
        required_fields={
            "amount",
            "payment_date"
        }
    )

    if error:
        return error

    amount = payload["amount"]
    payment_date = payload["payment_date"]

    if (
        isinstance(amount, bool)
        or not isinstance(amount, (int, float))
    ):
        return jsonify({
            "error": "Payment amount must be a valid number."
        }), 400

    if not isinstance(payment_date, str):
        return jsonify({
            "error": "Payment date must be text."
        }), 400

    try:
        new_balance = record_accounting_payment(
            record_id,
            amount,
            payment_date,
            session.get("user_id"),
            session.get("username"),
            session.get("role"),
            session.get("office")
        )

        return jsonify({
            "message": "Payment recorded successfully.",
            "record_id": record_id,
            "new_balance": new_balance
        }), 200

    except ValueError as error:
        message = str(error)

        if message == "Accounting record not found.":
            return jsonify({"error": message}), 404

        if (
            message == "Payment exceeds the remaining balance."
            or message == "Only enrolled students can record payments."
        ):
            return jsonify({"error": message}), 409

        return jsonify({"error": message}), 400

    except Exception:
        current_app.logger.exception(
            "Failed to record Accounting payment."
        )

        return jsonify({
            "error": "Unable to record payment."
        }), 500


# ==========================================
# VERIFY STUDENT CLEARANCE QR
# ADMIN AND AUTHORIZED OFFICE STAFF
# ==========================================

@api.route("/clearance/qr/verify", methods=["POST"])
@api_login_required
def verify_clearance_qr():

    query_error = reject_query_parameters()

    if query_error:
        return query_error

    allowed_roles = {
        "LIBRARY",
        "ACCOUNTING",
        "REGISTRAR",
        "STUDENT_AFFAIRS"
    }

    if (
        session.get("role") != "ADMIN"
        and not (
            session.get("role") == "STAFF"
            and session.get("office") in allowed_roles
        )
    ):
        return jsonify({
            "error": "You do not have permission to verify clearance QR codes."
        }), 403

    payload, error = read_json_object(
        allowed_fields={"token"},
        required_fields={"token"}
    )

    if error:
        return error

    token = payload["token"]

    if (
        not isinstance(token, str)
        or not token.strip()
        or len(token) > 4096
    ):
        return jsonify({
            "error": "A valid QR token is required."
        }), 400

    try:
        result = verify_qr_token(token.strip())

        return jsonify(result), 200

    except QRTokenError as error:
        return jsonify({
            "valid": False,
            "error": str(error)
        }), 409

    except Exception:
        current_app.logger.exception(
            "Unexpected error while verifying a clearance QR."
        )

        return jsonify({
            "error": "Unable to verify the clearance QR at this time."
        }), 500
