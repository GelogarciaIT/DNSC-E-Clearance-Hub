
from getpass import getpass

from app.services.auth_service import create_user


def main():

    print("================================")
    print(" DNSC E-CLEARANCE HUB")
    print(" Staff Account Setup")
    print("================================")

    username = input("Enter staff username: ").strip()

    print("\nAvailable offices:")
    print("1. LIBRARY")
    print("2. ACCOUNTING")
    print("3. REGISTRAR")
    print("4. STUDENT_AFFAIRS")

    office_choices = {
        "1": "LIBRARY",
        "2": "ACCOUNTING",
        "3": "REGISTRAR",
        "4": "STUDENT_AFFAIRS"
    }

    choice = input("Select office (1-4): ").strip()
    office = office_choices.get(choice)

    if not username:
        print("Username cannot be empty.")
        return

    if office is None:
        print("Invalid office selection.")
        return

    password = getpass("Enter staff password: ")
    confirm_password = getpass("Confirm staff password: ")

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
            role="STAFF",
            office=office
        )

        print("\nStaff account created successfully!")
        print("Assigned office:", office)

    except Exception as error:
        print("\nUnable to create account:", error)


if __name__ == "__main__":
    main()
