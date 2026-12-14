# Import Required Components
from flask import Blueprint, request, session
from db import get_db_connection
from utils import success_response, error_response, role_required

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