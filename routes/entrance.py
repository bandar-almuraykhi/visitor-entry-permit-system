# Import Required Components
from datetime import datetime
from flask import Blueprint, request
from db import get_db_connection
from utils import success_response, error_response, role_required

# Create Entrance Blueprint
entrance_bp = Blueprint("entrance", __name__, url_prefix="/api/entrance")


# Verify Permit by Code
@entrance_bp.route("/verify", methods=["POST"])
@role_required("security_guard")
def verify_permit():

    # Get JSON Data
    data = request.get_json(silent=True)

    if not isinstance(data, dict):
        return error_response("Invalid JSON data.", 400)

    # Validate Permit Code
    permit_code = data.get("permit_code")

    if not isinstance(permit_code, str) or not permit_code.strip():
        return error_response("Permit code is required.", 400)

    permit_code = permit_code.strip()

    # Connect to Database
    connection = get_db_connection()
    cursor = connection.cursor(dictionary=True)

    try:

        # Find Permit by Code
        cursor.execute(
            "SELECT * FROM permits WHERE permit_code = %s",
            (permit_code,)
        )

        permit = cursor.fetchone()

        # Check if Permit Exists
        if not permit:
            return error_response("Permit not found.", 404)

        # Check Permit Status
        if permit["status"] != "APPROVED":
            return error_response(
                "Permit is not approved or is no longer valid.", 409
            )

        # Check Permit Validity Period
        current_time = datetime.now()

        if current_time < permit["valid_from"]:
            return error_response(
                "Permit is not valid yet.", 409
            )

        if current_time >= permit["valid_to"]:
            return error_response(
                "Permit has expired.", 409
            )

        # Format Date Fields
        for field in ("valid_from", "valid_to", "created_at", "updated_at"):
            if permit[field] is not None:
                permit[field] = permit[field].strftime(
                    "%Y-%m-%d %H:%M:%S"
                )

        # Return Successful Verification
        return success_response({
            "message": "Permit is valid.",
            "permit": permit
        }, 200)

    finally:
        cursor.close()
        connection.close()