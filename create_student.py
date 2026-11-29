
from getpass import getpass

from database.db import get_connection
from app.services.auth_service import create_user


def main():

    print("================================")
    print(" DNSC E-CLEARANCE HUB")
    print(" Student Account Setup")
    print("================================")

    student_no = input("Enter student number: ").strip()
    username = input("Enter student username: ").strip()

    connection = get_connection()

    try:
        student = connection.execute("""
            SELECT student_no, first_name, last_name
            FROM students
            WHERE student_no = ?
        """, (student_no,)).fetchone()

    finally:
        connection.close()

    if student is None:
        print("Student number not found in Registrar records.")
        return

    print(f"\nStudent: {student[1]} {student[2]}")

    password = getpass("Enter student password: ")
    confirm_password = getpass("Confirm student password: ")

    if not username:
        print("Username cannot be empty.")
        return

    if len(password) < 12:
        print("Password must contain at least 12 characters.")
        return

    if password != confirm_password:
        print("Passwords do not match.")
        return

    try:
        create_user(
            username=username,
            password=password,
            role="STUDENT",
            student_no=student_no
        )

        print("\nStudent account created successfully!")

    except Exception as error:
        print("\nUnable to create account:", error)


if __name__ == "__main__":
    main()
