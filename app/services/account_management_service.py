import secrets

from werkzeug.security import generate_password_hash

from database.db import get_connection
from app.services.auth_service import PASSWORD_HASH_METHOD


ALLOWED_ROLES = ("STUDENT", "STAFF")

ALLOWED_OFFICES = (
    "LIBRARY",
    "ACCOUNTING",
    "REGISTRAR",
    "STUDENT_AFFAIRS"
)


def generate_temporary_password():
    return secrets.token_urlsafe(18)


def create_account(
    actor,
    username,
    role,
    student_no=None,
    office=None
):
    username = username.strip()

    if not username:
        raise ValueError("Username cannot be empty.")

    if role not in ALLOWED_ROLES:
        raise ValueError("Invalid account role.")

    if role == "STUDENT":
        if not student_no:
            raise ValueError("Student number is required.")

        office = None

    elif role == "STAFF":
        if office not in ALLOWED_OFFICES:
            raise ValueError("Invalid staff office.")

        student_no = None

    temporary_password = generate_temporary_password()

    password_hash = generate_password_hash(
        temporary_password,
        method=PASSWORD_HASH_METHOD
    )

    connection = get_connection()

    try:
        cursor = connection.cursor()

        if role == "STUDENT":
            cursor.execute("""
                SELECT student_no
                FROM students
                WHERE student_no = ?
            """, (student_no,))

            if cursor.fetchone() is None:
                raise ValueError(
                    "Student number does not exist in Registrar records."
                )

            cursor.execute("""
                SELECT id
                FROM users
                WHERE student_no = ?
                  AND role = 'STUDENT'
            """, (student_no,))

            if cursor.fetchone() is not None:
                raise ValueError(
                    "A student account already exists."
                )

        cursor.execute("""
            INSERT INTO users (
                username,
                password_hash,
                role,
                student_no,
                office,
                must_change_password
            )
            VALUES (?, ?, ?, ?, ?, 1)
        """, (
            username,
            password_hash,
            role,
            student_no,
            office
        ))

        target_user_id = cursor.lastrowid

        cursor.execute("""
            INSERT INTO account_audit_logs (
                actor_user_id,
                actor_username,
                target_user_id,
                target_username,
                action,
                details
            )
            VALUES (?, ?, ?, ?, 'CREATE', ?)
        """, (
            actor["id"],
            actor["username"],
            target_user_id,
            username,
            f"Created {role} account."
        ))

        connection.commit()

        return {
            "user_id": target_user_id,
            "username": username,
            "role": role,
            "temporary_password": temporary_password
        }

    except Exception:
        connection.rollback()
        raise

    finally:
        connection.close()



def reset_password(actor, target_user_id):

    temporary_password = generate_temporary_password()

    password_hash = generate_password_hash(
        temporary_password,
        method=PASSWORD_HASH_METHOD
    )

    connection = get_connection()

    try:
        cursor = connection.cursor()

        cursor.execute("""
            SELECT username, role, is_active
            FROM users
            WHERE id = ?
        """, (target_user_id,))

        target = cursor.fetchone()

        if target is None:
            raise ValueError("Account does not exist.")

        target_username, target_role, is_active = target

        if not is_active:
            raise ValueError("Cannot reset an inactive account.")

        cursor.execute("""
            UPDATE users
            SET
                password_hash = ?,
                must_change_password = 1,
                session_version = session_version + 1
            WHERE id = ?
        """, (
            password_hash,
            target_user_id
        ))

        cursor.execute("""
            INSERT INTO account_audit_logs (
                actor_user_id,
                actor_username,
                target_user_id,
                target_username,
                action,
                details
            )
            VALUES (?, ?, ?, ?, 'RESET_PASSWORD', ?)
        """, (
            actor["id"],
            actor["username"],
            target_user_id,
            target_username,
            f"Reset password for {target_role} account."
        ))

        connection.commit()

        return {
            "user_id": target_user_id,
            "username": target_username,
            "role": target_role,
            "temporary_password": temporary_password
        }

    except Exception:
        connection.rollback()
        raise

    finally:
        connection.close()




def set_account_status(actor, target_user_id, is_active):

    if not isinstance(is_active, bool):
        raise ValueError("Invalid account status.")

    connection = get_connection()

    try:
        cursor = connection.cursor()

        cursor.execute("""
            SELECT username, role, is_active
            FROM users
            WHERE id = ?
        """, (target_user_id,))

        target = cursor.fetchone()

        if target is None:
            raise ValueError("Account does not exist.")

        target_username, target_role, current_status = target

        if actor["id"] == target_user_id and not is_active:
            raise ValueError("You cannot deactivate your own account.")

        if target_role == "ADMIN" and not is_active:

            cursor.execute("""
                SELECT COUNT(*)
                FROM users
                WHERE role = 'ADMIN'
                  AND is_active = 1
            """)

            active_admin_count = cursor.fetchone()[0]

            if active_admin_count <= 1:
                raise ValueError(
                    "Cannot deactivate the last active administrator."
                )
        if current_status == int(is_active):
            raise ValueError("Account already has this status.")

        cursor.execute("""
            UPDATE users
            SET
                is_active = ?,
                session_version = session_version + 1
            WHERE id = ?
        """, (
            int(is_active),
            target_user_id
        ))

        action = "ACTIVATE" if is_active else "DEACTIVATE"

        cursor.execute("""
            INSERT INTO account_audit_logs (
                actor_user_id,
                actor_username,
                target_user_id,
                target_username,
                action,
                details
            )
            VALUES (?, ?, ?, ?, ?, ?)
        """, (
            actor["id"],
            actor["username"],
            target_user_id,
            target_username,
            action,
            f"{action.title()}D {target_role} account."
        ))

        connection.commit()

        return True

    except Exception:
        connection.rollback()
        raise

    finally:
        connection.close()


def list_accounts():

    connection = get_connection()

    try:
        cursor = connection.cursor()

        cursor.execute("""
            SELECT
                id,
                username,
                role,
                student_no,
                office,
                is_active,
                must_change_password,
                created_at
            FROM users
            ORDER BY created_at DESC, id DESC
        """)

        columns = [
            description[0]
            for description in cursor.description
        ]

        return [
            dict(zip(columns, row))
            for row in cursor.fetchall()
        ]

    finally:
        connection.close()