
import os
import sqlite3
from pathlib import Path

# Project database location
PROJECT_ROOT = Path(__file__).resolve().parent.parent

DEFAULT_DATABASE_FILE = PROJECT_ROOT / "database" / "e_clearance.db"

# Allow a separate database to be selected for isolated testing.
DATABASE_FILE = Path(
    os.environ.get(
        "E_CLEARANCE_DATABASE",
        str(DEFAULT_DATABASE_FILE)
    )
)

if not DATABASE_FILE.is_absolute():
    DATABASE_FILE = PROJECT_ROOT / DATABASE_FILE


def get_connection():
    """Create and return a SQLite database connection."""

    connection = sqlite3.connect(DATABASE_FILE)

    # Enable foreign key constraints
    connection.execute("PRAGMA foreign_keys = ON")

    return connection


if __name__ == "__main__":

    connection = get_connection()

    print("SQLite database connection successful!")
    print("Database location:", DATABASE_FILE)

    connection.close()
