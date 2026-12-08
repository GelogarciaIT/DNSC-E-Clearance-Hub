
import os
from pathlib import Path

from flask import (
    Flask,
    request,
    redirect,
    url_for,
    session,
    jsonify
)

from flask_wtf.csrf import CSRFProtect
from dotenv import load_dotenv


PROJECT_ROOT = Path(__file__).resolve().parent.parent
load_dotenv(PROJECT_ROOT / ".env")

csrf = CSRFProtect()


def create_app():

    app = Flask(__name__)

    # Session security configuration
    app.config["SECRET_KEY"] = os.environ.get("FLASK_SECRET_KEY")

    app.config["SESSION_COOKIE_HTTPONLY"] = True
    app.config["SESSION_COOKIE_SAMESITE"] = "Lax"
    app.config["SESSION_COOKIE_SECURE"] = False  # Local HTTP development only

    if not app.config["SECRET_KEY"]:
        raise RuntimeError(
            "FLASK_SECRET_KEY environment variable is not configured."
        )

    # Enable CSRF protection
    csrf.init_app(app)

    # Register application routes
    from app.routes import main
    from app.api_routes import api

    app.register_blueprint(main)
    app.register_blueprint(api)

    # Validate authenticated sessions and enforce password changes.
    @app.before_request
    def validate_user_session():

        # No account session means there is nothing to validate.
        if not session.get("user_id"):
            return None

        # Static files do not need account validation.
        if request.endpoint == "static":
            return None

        from database.db import get_connection

        connection = get_connection()

        try:
            cursor = connection.cursor()

            cursor.execute("""
                SELECT
                    is_active,
                    session_version,
                    must_change_password
                FROM users
                WHERE id = ?
            """, (session["user_id"],))

            user = cursor.fetchone()

        finally:
            connection.close()

        # Account was deleted or deactivated.
        if user is None or not user[0]:
            session.clear()

            if request.blueprint == "api":
                return jsonify({
                    "error": "Your account is inactive or unavailable."
                }), 401

            return redirect(url_for("main.login"))

        current_session_version = user[1]

        # Invalidate sessions created before a password reset
        # or account status change.
        if session.get("session_version") != current_session_version:
            session.clear()

            if request.blueprint == "api":
                return jsonify({
                    "error": "Your session has expired. Please log in again."
                }), 401

            return redirect(url_for("main.login"))

        # Keep the password-change requirement synchronized.
        session["must_change_password"] = bool(user[2])

        if not session["must_change_password"]:
            return None

        allowed_endpoints = {
            "main.change_password",
            "main.logout"
        }

        if request.endpoint in allowed_endpoints:
            return None

        if request.blueprint == "api":
            return jsonify({
                "error": "You must change your password before accessing the API."
            }), 403

        return redirect(url_for("main.change_password"))

    return app