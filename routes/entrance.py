# Import Required Components
from datetime import datetime
from flask import Blueprint, request, session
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

    # Validate Permit Code Length
    if len(permit_code) > 50:
        return error_response("Permit code is too long.", 400)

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

        # Check Approved Permits for Entry
        if permit["status"] == "APPROVED":

            current_time = datetime.now()

            if current_time < permit["valid_from"]:
                return error_response(
                    "Permit is not valid yet.", 409
                )

            if current_time >= permit["valid_to"]:
                return error_response(
                    "Permit has expired.", 409
                )

            message = "Permit is valid. Entry is allowed."
            allowed_action = "entry"

        # Check Used Permits for Exit
        elif permit["status"] == "USED":

            cursor.execute(
                """
                SELECT id, exit_time
                FROM entry_logs
                WHERE permit_id = %s
                """,
                (permit["id"],)
            )

            entry_log = cursor.fetchone()

            if not entry_log:
                return error_response(
                    "Visitor entry has not been registered.", 409
                )

            if entry_log["exit_time"] is not None:
                return error_response(
                    "Visitor has already completed the visit.", 409
                )

            message = "Visitor is inside. Exit is allowed."
            allowed_action = "exit"

        # Reject Other Permit Statuses
        else:
            return error_response(
                "Permit is not approved or is no longer valid.", 409
            )

        # Format Date Fields
        for field in ("valid_from", "valid_to", "created_at", "updated_at"):
            if permit[field] is not None:
                permit[field] = permit[field].strftime(
                    "%Y-%m-%d %H:%M:%S"
                )

        # Return Successful Verification
        return success_response({
            "message": message,
            "allowed_action": allowed_action,
            "permit": permit
        }, 200)

    finally:
        cursor.close()
        connection.close()

# Register Visitor Entry
@entrance_bp.route("/entry", methods=["POST"])
@role_required("security_guard")
def register_entry():

    # Get Current Security Guard ID
    guard_id = session["user_id"]

    # Get JSON Data
    data = request.get_json(silent=True)

    if not isinstance(data, dict):
        return error_response("Invalid JSON data.", 400)

    # Validate Permit Code
    permit_code = data.get("permit_code")

    if not isinstance(permit_code, str) or not permit_code.strip():
        return error_response("Permit code is required.", 400)

    permit_code = permit_code.strip()
    # Validate Permit Code Length
    if len(permit_code) > 50:
        return error_response("Permit code is too long.", 400)

    # Connect to Database
    connection = get_db_connection()
    cursor = connection.cursor(dictionary=True, buffered=True)

    try:

        # Find and Lock the Permit
        cursor.execute(
            "SELECT * FROM permits WHERE permit_code = %s FOR UPDATE",
            (permit_code,)
        )

        permit = cursor.fetchone()

        # Check if Permit Exists
        if not permit:
            return error_response("Permit not found.", 404)

        # Check for Previous Entry
        cursor.execute(
            "SELECT id FROM entry_logs WHERE permit_id = %s",
            (permit["id"],)
        )

        if cursor.fetchone():
            return error_response(
                "Visitor entry has already been registered.", 409
            )

        # Check Permit Status
        if permit["status"] != "APPROVED":
            return error_response(
                "Permit is not approved or is no longer valid.", 409
            )

        # Check Permit Validity Period
        current_time = datetime.now()

        if current_time < permit["valid_from"]:
            return error_response("Permit is not valid yet.", 409)

        if current_time >= permit["valid_to"]:
            return error_response("Permit has expired.", 409)

        # Register Visitor Entry
        cursor.execute(
            """
            INSERT INTO entry_logs
                (permit_id, entry_guard_id, entry_time)
            VALUES (%s, %s, %s)
            """,
            (permit["id"], guard_id, current_time)
        )

        entry_log_id = cursor.lastrowid

        # Change Permit Status to USED
        cursor.execute(
            """
            UPDATE permits
            SET status = 'USED'
            WHERE id = %s
            """,
            (permit["id"],)
        )

        # Save Changes
        connection.commit()

        # Return Successful Entry Response
        return success_response({
            "message": "Visitor entry registered successfully.",
            "permit_id": permit["id"],
            "entry_log_id": entry_log_id,
            "status": "USED",
            "entry_time": current_time.strftime("%Y-%m-%d %H:%M:%S")
        }, 201)

    except Exception:
        connection.rollback()
        raise

    finally:
        connection.rollback()
        cursor.close()
        connection.close()   


# Register Visitor Exit
@entrance_bp.route("/exit", methods=["POST"])
@role_required("security_guard")
def register_exit():

    # Get Current Security Guard ID
    guard_id = session["user_id"]

    # Get JSON Data
    data = request.get_json(silent=True)

    if not isinstance(data, dict):
        return error_response("Invalid JSON data.", 400)

    # Validate Permit Code
    permit_code = data.get("permit_code")

    if not isinstance(permit_code, str) or not permit_code.strip():
        return error_response("Permit code is required.", 400)

    permit_code = permit_code.strip()
    # Validate Permit Code Length
    if len(permit_code) > 50:
        return error_response("Permit code is too long.", 400)

    # Connect to Database
    connection = get_db_connection()
    cursor = connection.cursor(dictionary=True, buffered=True)

    try:

        # Find and Lock the Permit
        cursor.execute(
            "SELECT * FROM permits WHERE permit_code = %s FOR UPDATE",
            (permit_code,)
        )

        permit = cursor.fetchone()

        # Check if Permit Exists
        if not permit:
            return error_response("Permit not found.", 404)

        # Find and Lock the Entry Record
        cursor.execute(
            """
            SELECT * FROM entry_logs
            WHERE permit_id = %s
            FOR UPDATE
            """,
            (permit["id"],)
        )

        entry_log = cursor.fetchone()

        # Prevent Exit Without Registered Entry
        if not entry_log:
            return error_response(
                "Visitor entry has not been registered.", 409
            )

        # Prevent Duplicate Exit
        if entry_log["exit_time"] is not None:
            return error_response(
                "Visitor exit has already been registered.", 409
            )

        # Get Current Exit Time
        current_time = datetime.now()

        # Register Visitor Exit
        cursor.execute(
            """
            UPDATE entry_logs
            SET exit_guard_id = %s, exit_time = %s
            WHERE id = %s
            """,
            (guard_id, current_time, entry_log["id"])
        )

        # Save Changes
        connection.commit()

        # Return Successful Exit Response
        return success_response({
            "message": "Visitor exit registered successfully.",
            "permit_id": permit["id"],
            "entry_log_id": entry_log["id"],
            "status": permit["status"],
            "exit_time": current_time.strftime("%Y-%m-%d %H:%M:%S")
        }, 200)

    except Exception:
        connection.rollback()
        raise

    finally:
        connection.rollback()
        cursor.close()
        connection.close()             