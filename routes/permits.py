# Import Required Components
from datetime import datetime
from flask import Blueprint, request, session, send_file
from db import get_db_connection
from utils import success_response, error_response, role_required
# QR Code Libraries
import qrcode
from io import BytesIO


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

    # Get Current Time Rounded Down to the Minute
    current_time = datetime.now()
    current_minute = current_time.replace(second=0, microsecond=0)

    # Validate Start Date
    if valid_from < current_minute:
        return None, "Start date cannot be in the past."

    # Validate Date Range
    if valid_to <= valid_from:
        return None, "End date must be after start date."

    # Ensure the End Date Is in the Future
    if valid_to <= current_time:
        return None, "End date must be in the future."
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

# Get Visitor Permits with Search and Status Filtering
@permits_bp.route("", methods=["GET"])
@role_required("visitor")
def get_permits():

    # Get Current Visitor ID
    user_id = session["user_id"]

    # Get Query Parameters
    search = request.args.get("search", "").strip()
    status = request.args.get("status", "").strip().upper()

    # Define Valid Permit Statuses
    valid_statuses = (
        "PENDING",
        "APPROVED",
        "REJECTED",
        "USED",
        "EXPIRED"
    )

    # Validate Status Filter
    if status and status not in valid_statuses:
        return error_response("Invalid permit status.", 400)

    # Connect to Database
    connection = get_db_connection()
    cursor = connection.cursor(dictionary=True)

    try:

           # Select Visitor Permits with Rejection Reasons
        query = """
            SELECT permits.*, permit_reviews.rejection_reason
            FROM permits
            LEFT JOIN permit_reviews
                ON permits.id = permit_reviews.permit_id
                AND permit_reviews.decision = 'REJECTED'
            WHERE permits.user_id = %s
        """

        params = [user_id]

        # Apply Search Filter
        if search:
            query += """
                AND (
                    full_name LIKE %s
                    OR national_id LIKE %s
                    OR company LIKE %s
                    OR purpose LIKE %s
                    OR permit_code LIKE %s
                )
            """

            search_value = f"%{search}%"
            params.extend([search_value] * 5)

        # Apply Status Filter
        if status:
            query += " AND status = %s"
            params.append(status)

        # Order Permits from Newest to Oldest
        query += " ORDER BY permits.created_at DESC, permits.id DESC"

        # Execute Query
        cursor.execute(query, tuple(params))
        permits = cursor.fetchall()

        # Format Date Fields
        for permit in permits:
            for field in (
                "valid_from",
                "valid_to",
                "created_at",
                "updated_at"
            ):
                if permit[field] is not None:
                    permit[field] = permit[field].strftime(
                        "%Y-%m-%d %H:%M:%S"
                    )

        # Return Visitor Permits
        return success_response({
            "count": len(permits),
            "permits": permits
        }, 200)

    finally:
        cursor.close()
        connection.close()  

# Get a Specific Permit by ID
@permits_bp.route("/<int:permit_id>", methods=["GET"])
@role_required("visitor", "admin")
def get_permit(permit_id):

     # Get Current User ID
    user_id = session["user_id"]

    # Connect to Database
    connection = get_db_connection()
    cursor = connection.cursor(dictionary=True)

    try:

         # Find the Requested Permit with Rejection Reason
        cursor.execute(
            """
            SELECT permits.*, permit_reviews.rejection_reason
            FROM permits
            LEFT JOIN permit_reviews
                ON permits.id = permit_reviews.permit_id
                AND permit_reviews.decision = 'REJECTED'
            WHERE permits.id = %s
            """,
            (permit_id,)
        )

        permit = cursor.fetchone()

        # Check if Permit Exists
        if not permit:
            return error_response("Permit not found.", 404)

        # Check Permit Ownership for Visitors
        if session.get("role") == "visitor" and permit["user_id"] != user_id:
            return error_response("Access denied.", 403)

        # Format Date Fields
        for field in (
            "valid_from",
            "valid_to",
            "created_at",
            "updated_at"
        ):
            if permit[field] is not None:
                permit[field] = permit[field].strftime(
                    "%Y-%m-%d %H:%M:%S"
                )

        # Return Permit Details
        return success_response({
            "permit": permit
        }, 200)

    finally:
        cursor.close()
        connection.close()  

# Update an Existing Pending Permit
@permits_bp.route("/<int:permit_id>", methods=["PUT"])
@role_required("visitor")
def update_permit(permit_id):

    # Get Current Visitor ID
    user_id = session["user_id"]

    # Connect to Database
    connection = get_db_connection()
    cursor = connection.cursor(dictionary=True, buffered=True)

    try:

        # Lock Visitor Row to Prevent Concurrent Changes
        cursor.execute(
            "SELECT id FROM users WHERE id = %s FOR UPDATE",
            (user_id,)
        )

        if not cursor.fetchone():
            return error_response("User not found.", 404)

        # Find and Lock the Requested Permit
        cursor.execute(
            "SELECT * FROM permits WHERE id = %s FOR UPDATE",
            (permit_id,)
        )

        permit = cursor.fetchone()

        # Check if Permit Exists
        if not permit:
            return error_response("Permit not found.", 404)

        # Check Permit Ownership
        if permit["user_id"] != user_id:
            return error_response("Access denied.", 403)

        # Allow Updates Only for Pending Permits
        if permit["status"] != "PENDING":
            return error_response(
                "Only pending permits can be updated.", 409
            )

        # Prevent Updating Expired Permits
        if permit["valid_to"] <= datetime.now():
            return error_response("Permit has expired.", 409)

        # Get and Validate JSON Data
        data = request.get_json(silent=True)
        validated_data, error = validate_permit_data(data)

        if error:
            return error_response(error, 400)

        # Check for Overlapping Permits
        if has_overlapping_permit(
            cursor,
            user_id,
            validated_data["valid_from"],
            validated_data["valid_to"],
            exclude_id=permit_id
        ):
            return error_response(
                "An overlapping permit already exists.", 409
            )

        # Update Permit Information
        cursor.execute(
            """
            UPDATE permits
            SET full_name = %s,
                national_id = %s,
                phone = %s,
                company = %s,
                purpose = %s,
                valid_from = %s,
                valid_to = %s
            WHERE id = %s
            """,
            (
                validated_data["full_name"],
                validated_data["national_id"],
                validated_data["phone"],
                validated_data["company"],
                validated_data["purpose"],
                validated_data["valid_from"],
                validated_data["valid_to"],
                permit_id
            )
        )

        # Save Changes
        connection.commit()

        # Return Successful Update Response
        return success_response({
            "message": "Permit updated successfully.",
            "permit_id": permit_id,
            "status": "PENDING"
        }, 200)

    except Exception:
        connection.rollback()
        raise

    finally:
        connection.rollback()
        cursor.close()
        connection.close()

# Cancel an Existing Pending Permit
@permits_bp.route("/<int:permit_id>", methods=["DELETE"])
@role_required("visitor")
def cancel_permit(permit_id):

    # Get Current Visitor ID
    user_id = session["user_id"]

    # Connect to Database
    connection = get_db_connection()
    cursor = connection.cursor(dictionary=True, buffered=True)

    try:

        # Lock Visitor Row to Prevent Concurrent Changes
        cursor.execute(
            "SELECT id FROM users WHERE id = %s FOR UPDATE",
            (user_id,)
        )

        if not cursor.fetchone():
            return error_response("User not found.", 404)

        # Find and Lock the Requested Permit
        cursor.execute(
            "SELECT * FROM permits WHERE id = %s FOR UPDATE",
            (permit_id,)
        )

        permit = cursor.fetchone()

        # Check if Permit Exists
        if not permit:
            return error_response("Permit not found.", 404)

        # Check Permit Ownership
        if permit["user_id"] != user_id:
            return error_response("Access denied.", 403)

        # Allow Cancellation Only for Pending Permits
        if permit["status"] != "PENDING":
            return error_response(
                "Only pending permits can be cancelled.", 409
            )

        # Prevent Cancellation of Expired Permits
        if permit["valid_to"] <= datetime.now():
            return error_response("Permit has expired.", 409)

        # Delete the Permit
        cursor.execute(
            "DELETE FROM permits WHERE id = %s",
            (permit_id,)
        )

        # Save Changes
        connection.commit()

        # Return Successful Cancellation Response
        return success_response({
            "message": "Permit cancelled successfully.",
            "permit_id": permit_id
        }, 200)

    except Exception:
        connection.rollback()
        raise

    finally:
        connection.rollback()
        cursor.close()
        connection.close()

# GET - Generate QR Code for an Approved Permit
@permits_bp.route("/<int:permit_id>/qr", methods=["GET"])
@role_required("visitor", "admin")
def generate_permit_qr(permit_id):

    connection = get_db_connection()
    cursor = connection.cursor(dictionary=True)

    try:
        # Retrieve the Requested Permit
        cursor.execute("""
            SELECT id, user_id, status, permit_code
            FROM permits
            WHERE id = %s
        """, (permit_id,))

        permit = cursor.fetchone()

        # Check if the Permit Exists
        if not permit:
            return error_response("Permit not found.", 404)

        # Validate Permit Ownership for Visitors
        if session.get("role") == "visitor":
            if permit["user_id"] != session["user_id"]:
                return error_response("Access denied.", 403)

           # Allow QR Codes for Approved and Used Permits
        if permit["status"] not in ("APPROVED", "USED") or not permit["permit_code"]:
            return error_response(
                "QR codes are only available for approved or used permits.", 409
            )

        # Generate QR Code Using the Permit Code
        qr_image = qrcode.make(permit["permit_code"])

        # Save the QR Code Image in Memory
        image_buffer = BytesIO()
        qr_image.save(image_buffer, format="PNG")
        image_buffer.seek(0)

        # Check if the User Requested a Download
        download = request.args.get("download") == "1"

        # Return the QR Code Image
        response = send_file(
            image_buffer,
            mimetype="image/png",
            as_attachment=download,
            download_name=f"permit-{permit_id}-qr.png"
        )

        # Prevent Caching of Permit QR Codes
        response.headers["Cache-Control"] = "no-store"

        return response

    finally:
        cursor.close()
        connection.close()        
