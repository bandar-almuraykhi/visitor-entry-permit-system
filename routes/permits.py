# Import Required Components
from datetime import datetime
from flask import Blueprint, request, session
from db import get_db_connection
from utils import success_response, error_response, role_required


# Create Permits Blueprint
permits_bp = Blueprint(
    "permits",
    __name__,
    url_prefix="/api/permits"
)

# Validate Permit Data
def validate_permit_data(data):

    # Validate JSON Data
    if not isinstance(data, dict):
        return None, "Invalid JSON data."

    # Define Required Fields and Maximum Lengths
    required_fields = {
        "full_name": 100,
        "national_id": 30,
        "phone": 20,
        "company": 100,
        "purpose": 5000
    }

    validated_data = {}

    # Validate Required Text Fields
    for field, max_length in required_fields.items():

        value = data.get(field)

        if not isinstance(value, str) or not value.strip():
            return None, f"{field} is required."

        value = value.strip()

        if len(value) > max_length:
            return None, f"{field} exceeds maximum length."

        validated_data[field] = value

    # Validate Date Fields
    try:
        valid_from = datetime.strptime(
            data.get("valid_from", ""),
            "%Y-%m-%d %H:%M:%S"
        )

        valid_to = datetime.strptime(
            data.get("valid_to", ""),
            "%Y-%m-%d %H:%M:%S"
        )

    except (ValueError, TypeError):
        return None, "Invalid date format. Use YYYY-MM-DD HH:MM:SS."

    # Validate Start Date
    if valid_from < datetime.now():
        return None, "Start date cannot be in the past."

    # Validate Date Range
    if valid_to <= valid_from:
        return None, "End date must be after start date."

    # Store Validated Dates
    validated_data["valid_from"] = valid_from
    validated_data["valid_to"] = valid_to

    return validated_data, None

# Check for Overlapping Permits
def has_overlapping_permit(
    cursor, user_id, valid_from, valid_to, exclude_id=None
):

    # Find Overlapping Pending or Approved Permits
    query = """
        SELECT id
        FROM permits
        WHERE user_id = %s
        AND status IN ('PENDING', 'APPROVED')
        AND valid_from < %s
        AND valid_to > %s
    """

    params = [user_id, valid_to, valid_from]

    # Exclude Current Permit When Updating
    if exclude_id is not None:
        query += " AND id != %s"
        params.append(exclude_id)

    # Execute Query
    cursor.execute(query, tuple(params))

    # Return Whether an Overlapping Permit Exists
    return cursor.fetchone() is not None

# Create a New Permit
@permits_bp.route("", methods=["POST"])
@role_required("visitor")
def create_permit():

    # Get and Validate JSON Data
    data = request.get_json(silent=True)
    validated_data, error = validate_permit_data(data)

    if error:
        return error_response(error, 400)

    # Get Current Visitor ID
    user_id = session["user_id"]

    # Connect to Database
    connection = get_db_connection()
    cursor = connection.cursor(dictionary=True, buffered=True)

    try:

        # Lock Visitor Row to Prevent Concurrent Permit Creation
        cursor.execute(
            "SELECT id FROM users WHERE id = %s FOR UPDATE",
            (user_id,)
        )

        if not cursor.fetchone():
            return error_response("User not found.", 404)

        # Check for Overlapping Permits
        if has_overlapping_permit(
            cursor,
            user_id,
            validated_data["valid_from"],
            validated_data["valid_to"]
        ):
            connection.rollback()

            return error_response(
                "An overlapping permit already exists.", 409
            )

        # Insert New Permit
        cursor.execute(
            """
            INSERT INTO permits (
                user_id,
                full_name,
                national_id,
                phone,
                company,
                purpose,
                valid_from,
                valid_to,
                status
            )
            VALUES (%s, %s, %s, %s, %s, %s, %s, %s, 'PENDING')
            """,
            (
                user_id,
                validated_data["full_name"],
                validated_data["national_id"],
                validated_data["phone"],
                validated_data["company"],
                validated_data["purpose"],
                validated_data["valid_from"],
                validated_data["valid_to"]
            )
        )

        # Get Created Permit ID
        permit_id = cursor.lastrowid

        # Save Changes
        connection.commit()

        # Return Successful Creation Response
        return success_response({
            "message": "Permit created successfully.",
            "permit_id": permit_id,
            "status": "PENDING"
        }, 201)

    except Exception:
        connection.rollback()
        raise

    finally:
        cursor.close()
        connection.close()