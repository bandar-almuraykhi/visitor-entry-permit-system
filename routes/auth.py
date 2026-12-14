# Import Required Modules
import re
from flask import Blueprint, request, session
from werkzeug.security import generate_password_hash, check_password_hash
from mysql.connector import IntegrityError

from db import get_db_connection
from utils import success_response, error_response, login_required


# Create Authentication Blueprint
auth_bp = Blueprint("auth", __name__, url_prefix="/api/auth")


# Register a New Visitor
@auth_bp.route("/register", methods=["POST"])
def register():

    # Get JSON Data
    data = request.get_json(silent=True)

    if not isinstance(data, dict):
        return error_response("Invalid JSON data.", 400)

    # Get Registration Fields
    full_name = data.get("full_name")
    email = data.get("email")
    password = data.get("password")

    # Validate Full Name
    if not isinstance(full_name, str) or not full_name.strip():
        return error_response("Full name is required.", 400)

    full_name = full_name.strip()

    if len(full_name) > 100:
        return error_response("Full name is too long.", 400)

    # Validate Email
    if not isinstance(email, str):
        return error_response("Valid email is required.", 400)

    email = email.strip().lower()

    if len(email) > 150 or not re.fullmatch(
        r"[^@\s]+@[^@\s]+\.[^@\s]+", email
    ):
        return error_response("Invalid email address.", 400)

    # Validate Password
    if not isinstance(password, str) or len(password) < 8:
        return error_response(
            "Password must contain at least 8 characters.", 400
        )

    if len(password) > 128:
        return error_response("Password is too long.", 400)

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
            return error_response("Email already registered.", 409)

        # Get Visitor Role
        cursor.execute(
            "SELECT id FROM roles WHERE name = %s",
            ("visitor",)
        )

        role = cursor.fetchone()

        # Insert New Visitor
        cursor.execute(
            """
            INSERT INTO users
                (full_name, email, password_hash, role_id)
            VALUES (%s, %s, %s, %s)
            """,
            (full_name, email, password_hash, role["id"])
        )

        user_id = cursor.lastrowid
        connection.commit()

        # Return Success Response
        return success_response({
            "message": "Registration successful.",
            "user_id": user_id,
            "full_name": full_name,
            "email": email,
            "role": "visitor"
        }, 201)

    except IntegrityError as error:
        connection.rollback()

        if error.errno == 1062:
            return error_response("Email already registered.", 409)

        raise

    finally:
        cursor.close()
        connection.close()