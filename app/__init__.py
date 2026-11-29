
import os
from flask import Flask
from flask_wtf.csrf import CSRFProtect
from pathlib import Path
from dotenv import load_dotenv
from flask import Flask
from flask_wtf.csrf import CSRFProtect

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

    # Enable CSRF protection for forms and API write requests
    csrf.init_app(app)

    # Register application routes
    from app.routes import main
    from app.api_routes import api

    app.register_blueprint(main)
    app.register_blueprint(api)

    return app
