
from getpass import getpass

from app.services.auth_service import create_user


def main():

    print("================================")
    print(" DNSC E-CLEARANCE HUB")
    print(" Administrator Account Setup")
    print("================================")

    username = input("Enter admin username: ").strip()

    password = getpass("Enter admin password: ")
    confirm_password = getpass("Confirm admin password: ")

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
            role="ADMIN"
        )

        print("\nAdministrator account created successfully!")

    except Exception as error:
        print("\nUnable to create account:", error)


if __name__ == "__main__":
    main()
