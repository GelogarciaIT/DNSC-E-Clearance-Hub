
from werkzeug.security import (
    generate_password_hash,
    check_password_hash
)

from database.db import get_connection


PASSWORD_HASH_METHOD = "pbkdf2:sha256:600000"


def create_user(
    username,
    password,
    role,
    student_no=None,
    office=None,
    must_change_password=0
):

    password_hash = generate_password_hash(
        password,
        method=PASSWORD_HASH_METHOD
    )

    connection = get_connection()

    try:
        cursor = connection.cursor()

        cursor.execute("""
            INSERT INTO users (
                username,
                password_hash,
                role,
                student_no,
                office,
                must_change_password
            )
            VALUES (?, ?, ?, ?, ?, ?)
        """, (
            username,
            password_hash,
            role,
            student_no,
            office,
            must_change_password
        ))

        connection.commit()

        return True

    except Exception:
        connection.rollback()
        raise

    finally:
        connection.close()


def verify_password(stored_hash, password):
    return check_password_hash(stored_hash, password)


def authenticate_user(username, password):

    connection = get_connection()

    try:
        cursor = connection.cursor()

        cursor.execute("""
            SELECT
                id,
                username,
                password_hash,
                role,
                student_no,
                office,
                is_active,
                must_change_password,
                session_version
                FROM users
            WHERE username = ?
        """, (username,))

        user = cursor.fetchone()

        if user is None:
            return None

        (
            user_id,
            username,
            password_hash,
            role,
            student_no,
            office,
            is_active,
            must_change_password,
            session_version
            ) = user

        if not is_active:
            return None

        if not verify_password(password_hash, password):
            return None

        # Automatically upgrade outdated password hashes.
        if not password_hash.startswith(PASSWORD_HASH_METHOD + "$"):

            new_password_hash = generate_password_hash(
                password,
                method=PASSWORD_HASH_METHOD
            )

            cursor.execute("""
                UPDATE users
                SET password_hash = ?
                WHERE id = ?
            """, (new_password_hash, user_id))

            connection.commit()

        return {
            "id": user_id,
            "username": username,
            "role": role,
            "student_no": student_no,
            "office": office,
            "must_change_password": bool(must_change_password),
            "session_version": session_version
        }

    finally:
        connection.close()


def change_password(user_id, new_password):

    password_hash = generate_password_hash(
        new_password,
        method=PASSWORD_HASH_METHOD
    )

    connection = get_connection()

    try:
        cursor = connection.cursor()

        cursor.execute("""
            UPDATE users
            SET
                password_hash = ?,
                must_change_password = 0
            WHERE id = ?
              AND is_active = 1
        """, (
            password_hash,
            user_id
        ))

        if cursor.rowcount != 1:
            connection.rollback()
            return False

        connection.commit()

        return True

    except Exception:
        connection.rollback()
        raise

    finally:
        connection.close()
