
from getpass import getpass

from app.agents.user_service import create_user


def main():
    print("\n=== Resolvia AI | Admin Setup ===")

    email = input("Enter admin email: ").strip().lower()

    password = getpass("Create admin password: ")
    confirm_password = getpass("Confirm admin password: ")

    if password != confirm_password:
        print("Error: Passwords do not match.")
        return

    if len(password) < 12:
        print("Error: Password must contain at least 12 characters.")
        return

    result = create_user(
        email=email,
        password=password,
        role="admin"
    )

    if result["success"]:
        print("\nAdmin account created successfully!")
        print("Admin ID:", result["user_id"])
        print("Admin email:", result["email"])
    else:
        print("\nAdmin creation failed:", result["message"])


if __name__ == "__main__":
    main()
