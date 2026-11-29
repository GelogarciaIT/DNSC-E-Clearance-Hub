import csv
import io

from app.services.privacy_service import mask_student_number

from flask import Response
from app.services.registrar_export_service import (
    export_students_csv,
    export_students_json,
    export_students_xml,
)

from functools import wraps

from flask import (
    Blueprint,
    jsonify,
    render_template,
    request,
    redirect,
    url_for,
    session,
    flash
)

from database.db import get_connection
from database.clearance_reasons import get_clearance_details
from database.import_data import ACTIVE_CLEARANCE_TERM
from app.services.auth_service import authenticate_user






main = Blueprint("main", __name__)

def has_unexpected_form_fields(allowed_fields):
    allowed_fields = set(allowed_fields) | {"csrf_token"}
    unexpected_fields = set(request.form.keys()) - allowed_fields
    return bool(unexpected_fields)

def login_required(view_function):

    @wraps(view_function)
    def wrapped_view(*args, **kwargs):

        if "user_id" not in session:
            return redirect(url_for("main.login"))

        return view_function(*args, **kwargs)

    return wrapped_view


def role_required(*allowed_roles):

    def decorator(view_function):

        @wraps(view_function)
        def wrapped_view(*args, **kwargs):

            if "user_id" not in session:
                return redirect(url_for("main.login"))

            if session.get("role") not in allowed_roles:
                return "Access denied: You do not have permission.", 403

            return view_function(*args, **kwargs)

        return wrapped_view

    return decorator


def office_required(required_office):

    def decorator(view_function):

        @wraps(view_function)
        def wrapped_view(*args, **kwargs):

            if "user_id" not in session:
                return redirect(url_for("main.login"))

            if session.get("role") != "STAFF":
                return "Access denied: Staff access required.", 403

            if session.get("office") != required_office:
                return "Access denied: Unauthorized office.", 403

            return view_function(*args, **kwargs)

        return wrapped_view

    return decorator




@main.route("/login", methods=["GET", "POST"])
def login():

    if "user_id" in session:
        if session.get("role") == "ADMIN":
            return redirect(url_for("main.dashboard"))

        elif session.get("role") == "STAFF":
            return redirect(url_for("main.staff_dashboard"))

        elif session.get("role") == "STUDENT":
            return redirect(
                url_for(
                    "main.student_details",
                    student_no=session.get("student_no")
                )
            )

    if request.method == "POST":

        if has_unexpected_form_fields({"username", "password"}):
            flash("Unexpected form fields submitted.", "error")
            return render_template("login.html")

        username = request.form.get("username", "").strip()
        password = request.form.get("password", "")

        user = authenticate_user(username, password)

        if user is None:
            flash(
                "Invalid username or password, or account is inactive.",
                "error"
            )
            return render_template("login.html")

        session.clear()

        session["user_id"] = user["id"]
        session["username"] = user["username"]
        session["role"] = user["role"]
        session["student_no"] = user["student_no"]
        session["office"] = user["office"]

        flash("Login successful!", "success")

        if user["role"] == "ADMIN":
            return redirect(url_for("main.dashboard"))

        elif user["role"] == "STAFF":
            return redirect(url_for("main.staff_dashboard"))

        elif user["role"] == "STUDENT":
            return redirect(
                url_for(
                    "main.student_details",
                    student_no=user["student_no"]
                )
            )

    return render_template("login.html")



@main.route("/logout", methods=["POST"])
@login_required
def logout():


    session.clear()

    flash("You have successfully logged out.", "success")

    return redirect(url_for("main.login"))

@main.route("/staff/dashboard")
@role_required("STAFF")
def staff_dashboard():

    office = session.get("office")

    if office == "STUDENT_AFFAIRS":
        return redirect(url_for("main.student_affairs_dashboard"))

    if office == "LIBRARY":
        return redirect(url_for("main.library_dashboard"))

    if office == "ACCOUNTING":
        return redirect(url_for("main.accounting_dashboard"))

    if office == "REGISTRAR":
        return redirect(url_for("main.registrar_dashboard"))

    return render_template("staff_dashboard.html")


@main.route("/staff/library")
@office_required("LIBRARY")
def library_dashboard():
    return render_template("library_dashboard.html")

@main.route("/staff/accounting")
@office_required("ACCOUNTING")
def accounting_dashboard():
    return render_template("accounting_dashboard.html")


@main.route("/staff/registrar")
@office_required("REGISTRAR")
def registrar_dashboard():

    connection = get_connection()

    try:
        cursor = connection.cursor()
        cursor.execute("SELECT COUNT(*) FROM students")
        total_students = cursor.fetchone()[0]

    finally:
        connection.close()

    return render_template(
        "registrar_dashboard.html",
        total_students=total_students
    )


# ==========================================
# STUDENT AFFAIRS STAFF ROUTES
# ==========================================

@main.route("/staff/student-affairs")
@office_required("STUDENT_AFFAIRS")
def student_affairs_dashboard():

    return render_template(
        "student_affairs_dashboard.html",
        term=ACTIVE_CLEARANCE_TERM
    )


@main.route("/staff/student-affairs/add", methods=["POST"])
@office_required("STUDENT_AFFAIRS")
def student_affairs_add():

    if has_unexpected_form_fields({
        "student_no",
        "obligation_type",
        "description"
    }):
        flash("Unexpected form fields submitted.", "error")
        return redirect(url_for("main.student_affairs_dashboard"))

    try:
        add_student_affairs_obligation(
            request.form.get("student_no", "").strip(),
            ACTIVE_CLEARANCE_TERM,
            request.form.get("obligation_type", ""),
            request.form.get("description", ""),
            session.get("user_id"),
            session.get("username"),
            session.get("role"),
            session.get("office")
        )

        flash("Student obligation added successfully!", "success")

    except ValueError as error:
        flash(str(error), "error")

    return redirect(url_for("main.student_affairs_dashboard"))


@main.route(
    "/staff/student-affairs/clear/<int:record_id>",
    methods=["POST"]
)
@office_required("STUDENT_AFFAIRS")
def student_affairs_clear(record_id):

    try:
        clear_student_affairs_obligation(
            record_id,
            session.get("user_id"),
            session.get("username"),
            session.get("role"),
            session.get("office")
        )

    except ValueError as error:
        flash(str(error), "error")

    return redirect(url_for("main.student_affairs_dashboard"))


@main.route(
    "/staff/student-affairs/review/<student_no>",
    methods=["POST"]
)
@office_required("STUDENT_AFFAIRS")
def student_affairs_review(student_no):

    try:
        review_student_affairs_clearance(
            student_no,
            ACTIVE_CLEARANCE_TERM,
            session.get("user_id"),
            session.get("username"),
            session.get("role"),
            session.get("office")
        )

        flash("Student Affairs clearance approved!", "success")

    except ValueError as error:
        flash(str(error), "error")

    return redirect(url_for("main.student_affairs_dashboard"))



@main.route("/")
def home():
    return redirect(url_for("main.login"))


@main.route("/db-test")
@role_required("ADMIN")
def database_test():

    connection = get_connection()

    try:
        cursor = connection.cursor()
        cursor.execute("SELECT COUNT(*) FROM students")
        total_students = cursor.fetchone()[0]

        return jsonify({
            "message": "Database connection successful!",
            "total_students": total_students
        })

    finally:
        connection.close()



@main.route("/api/clearance/<student_no>", methods=["GET"])
def student_clearance(student_no):

    # Require authentication
    if "user_id" not in session:
        return jsonify({
            "error": "Authentication required."
        }), 401

    # Only ADMIN and STUDENT roles are allowed
    if session.get("role") not in ("ADMIN", "STUDENT"):
        return jsonify({
            "error": "You do not have permission."
        }), 403

    # Students can only view their own clearance
    if session.get("role") == "STUDENT":
        if session.get("student_no") != student_no:
            return jsonify({
                "error": "Access denied: You can only view your own clearance."
            }), 403

    result = get_clearance_details(
        student_no,
        ACTIVE_CLEARANCE_TERM
    )

    if result is None:
        return jsonify({
            "error": "Student clearance record not found."
        }), 404

    return jsonify(result), 200



@main.route("/dashboard")
@role_required("ADMIN")
def dashboard():
    return render_template(
        "dashboard.html",
        term=ACTIVE_CLEARANCE_TERM
    )



@main.route("/student/<student_no>")
@role_required("ADMIN", "STUDENT")
def student_details(student_no):

    if session.get("role") == "STUDENT":
        if session.get("student_no") != student_no:
            return "Access denied: You can only view your own clearance.", 403

    return render_template(
        "student_details.html",
        student_no=student_no
    )

@main.route("/registrar/export/masked-clearance.csv")
@role_required("ADMIN", "STAFF")
def export_masked_clearance_report():

    if (
        session.get("role") == "STAFF"
        and session.get("office") != "REGISTRAR"
    ):
        return "Access denied: Unauthorized office.", 403

    connection = get_connection()

    try:
        cursor = connection.cursor()

        cursor.execute("""
            SELECT
                student_no,
                term,
                library_status,
                accounting_status,
                student_affairs_status,
                overall_status,
                updated_at
            FROM clearance_records
            WHERE term = ?
            ORDER BY student_no
        """, (ACTIVE_CLEARANCE_TERM,))

        records = cursor.fetchall()

    finally:
        connection.close()

    output = io.StringIO()
    writer = csv.writer(output)

    writer.writerow([
        "masked_student_no",
        "academic_term",
        "library_status",
        "accounting_status",
        "student_affairs_status",
        "overall_status",
        "last_updated"
    ])

    for record in records:
        writer.writerow([
            mask_student_number(record[0]),
            record[1],
            record[2],
            record[3],
            record[4],
            record[5],
            record[6]
        ])

    return Response(
        output.getvalue(),
        mimetype="text/csv",
        headers={
            "Content-Disposition":
                "attachment; filename=masked_clearance_report.csv"
        }
    )


# ==========================================
# REGISTRAR REPORT EXPORT ROUTES
# ==========================================

@main.route("/registrar/export/csv")
@role_required("ADMIN", "STAFF")
def export_registrar_csv():

    if session.get("role") == "STAFF" and session.get("office") != "REGISTRAR":
        return "Access denied: Unauthorized office.", 403

    return Response(
        export_students_csv(),
        mimetype="text/csv",
        headers={
            "Content-Disposition":
                "attachment; filename=registrar_students.csv"
        }
    )


@main.route("/registrar/export/json")
@role_required("ADMIN", "STAFF")
def export_registrar_json():

    if session.get("role") == "STAFF" and session.get("office") != "REGISTRAR":
        return "Access denied: Unauthorized office.", 403

    return Response(
        export_students_json(),
        mimetype="application/json",
        headers={
            "Content-Disposition":
                "attachment; filename=registrar_students.json"
        }
    )


@main.route("/registrar/export/xml")
@role_required("ADMIN", "STAFF")
def export_registrar_xml():

    if session.get("role") == "STAFF" and session.get("office") != "REGISTRAR":
        return "Access denied: Unauthorized office.", 403

    return Response(
        export_students_xml(),
        mimetype="application/xml",
        headers={
            "Content-Disposition":
                "attachment; filename=registrar_students.xml"
        }
    )
