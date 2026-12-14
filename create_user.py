# Import Required Components
import re
from getpass import getpass
from werkzeug.security import generate_password_hash
from mysql.connector import IntegrityError
from db import get_db_connection


# Create an Admin or Security Guard Account
def create_user():

    # Get User Information
    full_name = input("Full name: ").strip()
    email = input("Email: ").strip().lower()
    password = getpass("Password: ")
    role = input("Role (admin/security_guard): ").strip().lower()

    # Validate Full Name
    if not full_name or len(full_name) > 100:
        print("Invalid full name.")
        return

    # Validate Email
    if len(email) > 150 or not re.fullmatch(
        r"[^@\s]+@[^@\s]+\.[^@\s]+", email
    ):
        print("Invalid email address.")
        return

    # Validate Password
    if not 8 <= len(password) <= 128:
        print("Password must contain 8 to 128 characters.")
        return

    # Validate Role
    if role not in ("admin", "security_guard"):
        print("Invalid role.")
        return

    # Hash Password
    password_hash = generate_password_hash(password)

    # Connect to Database
    connection = get_db_connection()
    cursor = connection.cursor(dictionary=True)

    try:

        # Check if Email Already Exists
        cursor.execute(
            "SELECT id FROM users WHERE email = %s",
            (email,)
        )

        if cursor.fetchone():
            print("Email already registered.")
            return

        # Find Role ID
        cursor.execute(
            "SELECT id FROM roles WHERE name = %s",
            (role,)
        )

        role_data = cursor.fetchone()

        if not role_data:
            print("Role not found.")
            return

        # Insert New User
        cursor.execute(
            """
            INSERT INTO users
                (full_name, email, password_hash, role_id)
            VALUES (%s, %s, %s, %s)
            """,
            (full_name, email, password_hash, role_data["id"])
        )

        connection.commit()

        print(f"{role} account created successfully.")

    except IntegrityError:
        connection.rollback()
        print("Unable to create account due to a database constraint.")

    finally:
        cursor.close()
        connection.close()


# Run the Script
if __name__ == "__main__":
    create_user()