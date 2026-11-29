
import sqlite3
from pathlib import Path

# Project database location
PROJECT_ROOT = Path(__file__).resolve().parent.parent

DATABASE_FILE = PROJECT_ROOT / "database" / "e_clearance.db"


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
