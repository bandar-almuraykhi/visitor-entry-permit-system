# Import Required Components
from flask import Blueprint, request, session
from db import get_db_connection
from utils import success_response, error_response, role_required
import secrets
import string
from datetime import datetime
from mysql.connector import IntegrityError

# Create Admin Blueprint
admin_bp = Blueprint("admin", __name__, url_prefix="/api/admin")


# Retrieve All Permits
@admin_bp.route("/permits", methods=["GET"])
@role_required("admin")
def get_all_permits():

    # Get Search and Status Filters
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

        # Retrieve Permits with Visitor Information
        query = """
            SELECT permits.*, users.email AS visitor_email
            FROM permits
            INNER JOIN users ON permits.user_id = users.id
            WHERE 1 = 1
        """

        params = []

        # Apply Search Filter
        if search:
            query += """
                AND (
                    permits.full_name LIKE %s
                    OR permits.national_id LIKE %s
                    OR permits.company LIKE %s
                    OR permits.purpose LIKE %s
                    OR permits.permit_code LIKE %s
                    OR users.email LIKE %s
                )
            """

            search_value = f"%{search}%"
            params.extend([search_value] * 6)

        # Apply Status Filter
        if status:
            query += " AND permits.status = %s"
            params.append(status)

        # Sort Permits by Creation Date
        query += """
            ORDER BY permits.created_at DESC, permits.id DESC
        """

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

        # Return All Matching Permits
        return success_response({
            "count": len(permits),
            "permits": permits
        }, 200)

    finally:
        cursor.close()
        connection.close()

# Generate a Unique Random Permit Code
def generate_permit_code(cursor):

    characters = string.ascii_uppercase + string.digits

    while True:

        # Generate a Random 12-Character Code
        code = "".join(
            secrets.choice(characters) for _ in range(12)
        )

        # Check if the Code Already Exists
        cursor.execute(
            "SELECT id FROM permits WHERE permit_code = %s",
            (code,)
        )

        if not cursor.fetchone():
            return code      

# Approve a Pending Permit
@admin_bp.route("/permits/<int:permit_id>/approve", methods=["POST"])
@role_required("admin")
def approve_permit(permit_id):

    # Get Current Admin ID
    admin_id = session["user_id"]

    # Connect to Database
    connection = get_db_connection()
    cursor = connection.cursor(dictionary=True, buffered=True)

    try:

        # Find and Lock the Requested Permit
        cursor.execute(
            "SELECT * FROM permits WHERE id = %s FOR UPDATE",
            (permit_id,)
        )

        permit = cursor.fetchone()

        # Check if Permit Exists
        if not permit:
            return error_response("Permit not found.", 404)

        # Allow Approval Only for Pending Permits
        if permit["status"] != "PENDING":
            return error_response(
                "Only pending permits can be approved.", 409
            )

        # Prevent Approval of Expired Permits
        if permit["valid_to"] <= datetime.now():
            return error_response("Permit has expired.", 409)

        # Generate a Unique Permit Code
        permit_code = generate_permit_code(cursor)

        # Update Permit Status and Code
        cursor.execute(
            """
            UPDATE permits
            SET status = 'APPROVED',
                permit_code = %s
            WHERE id = %s
            """,
            (permit_code, permit_id)
        )

        # Record the Approval Decision
        cursor.execute(
            """
            INSERT INTO permit_reviews
                (permit_id, admin_id, decision)
            VALUES (%s, %s, 'APPROVED')
            """,
            (permit_id, admin_id)
        )

        # Save Changes
        connection.commit()

        # Return Successful Approval Response
        return success_response({
            "message": "Permit approved successfully.",
            "permit_id": permit_id,
            "status": "APPROVED",
            "permit_code": permit_code
        }, 200)

    except IntegrityError as error:
        connection.rollback()

        if error.errno == 1062:
            return error_response(
                "Duplicate record detected. Please retry.", 409
            )

        raise

    except Exception:
        connection.rollback()
        raise

    finally:
        connection.rollback()
        cursor.close()
        connection.close()  

# Reject a Pending Permit
@admin_bp.route("/permits/<int:permit_id>/reject", methods=["POST"])
@role_required("admin")
def reject_permit(permit_id):

    # Get Current Admin ID
    admin_id = session["user_id"]

    # Get JSON Data
    data = request.get_json(silent=True)

    if not isinstance(data, dict):
        return error_response("Invalid JSON data.", 400)

    # Validate Rejection Reason
    rejection_reason = data.get("rejection_reason")

    if not isinstance(rejection_reason, str) or not rejection_reason.strip():
        return error_response("Rejection reason is required.", 400)

    rejection_reason = rejection_reason.strip()

    if len(rejection_reason) > 5000:
        return error_response("Rejection reason is too long.", 400)

    # Connect to Database
    connection = get_db_connection()
    cursor = connection.cursor(dictionary=True, buffered=True)

    try:

        # Find and Lock the Requested Permit
        cursor.execute(
            "SELECT * FROM permits WHERE id = %s FOR UPDATE",
            (permit_id,)
        )

        permit = cursor.fetchone()

        # Check if Permit Exists
        if not permit:
            return error_response("Permit not found.", 404)

        # Allow Rejection Only for Pending Permits
        if permit["status"] != "PENDING":
            return error_response(
                "Only pending permits can be rejected.", 409
            )

        # Prevent Rejection of Expired Permits
        if permit["valid_to"] <= datetime.now():
            return error_response("Permit has expired.", 409)

        # Update Permit Status
        cursor.execute(
            """
            UPDATE permits
            SET status = 'REJECTED'
            WHERE id = %s
            """,
            (permit_id,)
        )

        # Record the Rejection Decision and Reason
        cursor.execute(
            """
            INSERT INTO permit_reviews
                (permit_id, admin_id, decision, rejection_reason)
            VALUES (%s, %s, 'REJECTED', %s)
            """,
            (permit_id, admin_id, rejection_reason)
        )

        # Save Changes
        connection.commit()

        # Return Successful Rejection Response
        return success_response({
            "message": "Permit rejected successfully.",
            "permit_id": permit_id,
            "status": "REJECTED",
            "rejection_reason": rejection_reason
        }, 200)

    except IntegrityError as error:
        connection.rollback()

        if error.errno == 1062:
            return error_response(
                "Duplicate record detected. Please retry.", 409
            )

        raise

    except Exception:
        connection.rollback()
        raise

    finally:
        connection.rollback()
        cursor.close()
        connection.close()                