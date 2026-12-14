# Import Required Components
from flask import Blueprint
from db import get_db_connection
from utils import success_response, role_required

# Create Reports Blueprint
reports_bp = Blueprint("reports", __name__, url_prefix="/api/reports")


# Retrieve Permits by Status Report
def get_status_report():

    # Connect to Database
    connection = get_db_connection()
    cursor = connection.cursor(dictionary=True)

    try:

        # Count Permits by Status
        cursor.execute(
            """
            SELECT status, COUNT(*) AS total
            FROM permits
            GROUP BY status
            """
        )

        results = cursor.fetchall()

        # Initialize All Permit Statuses
        statuses = {
            "PENDING": 0,
            "APPROVED": 0,
            "REJECTED": 0,
            "USED": 0,
            "EXPIRED": 0
        }

        # Update Status Counts
        for row in results:
            statuses[row["status"]] = row["total"]

        # Format Report Results
        return [
            {"status": status, "total": total}
            for status, total in statuses.items()
        ]

    finally:
        cursor.close()
        connection.close()


# Permits by Status Endpoint
@reports_bp.route("/status", methods=["GET"])
@role_required("admin")
def permits_by_status():

    report = get_status_report()

    return success_response({
        "report": report
    }, 200)

# Retrieve Visitors per Day Report
def get_daily_report():

    # Connect to Database
    connection = get_db_connection()
    cursor = connection.cursor(dictionary=True)

    try:

        # Count Visitor Entries by Day
        cursor.execute(
            """
            SELECT DATE(entry_logs.entry_time) AS visit_date,
                   COUNT(*) AS total_visitors
            FROM entry_logs
            INNER JOIN permits
                ON entry_logs.permit_id = permits.id
            GROUP BY DATE(entry_logs.entry_time)
            ORDER BY visit_date DESC
            """
        )

        results = cursor.fetchall()

        # Format Visit Dates
        for row in results:
            row["visit_date"] = row["visit_date"].strftime(
                "%Y-%m-%d"
            )

        return results

    finally:
        cursor.close()
        connection.close()


# Visitors per Day Endpoint
@reports_bp.route("/daily", methods=["GET"])
@role_required("admin")
def visitors_per_day():

    report = get_daily_report()

    return success_response({
        "report": report
    }, 200)

# Retrieve Visitors per Company Report
def get_company_report():

    # Connect to Database
    connection = get_db_connection()
    cursor = connection.cursor(dictionary=True)

    try:

        # Count Visitor Entries by Company
        cursor.execute(
            """
            SELECT permits.company,
                   COUNT(*) AS total_visitors
            FROM entry_logs
            INNER JOIN permits
                ON entry_logs.permit_id = permits.id
            GROUP BY permits.company
            ORDER BY total_visitors DESC, permits.company ASC
            """
        )

        return cursor.fetchall()

    finally:
        cursor.close()
        connection.close()


# Visitors per Company Endpoint
@reports_bp.route("/company", methods=["GET"])
@role_required("admin")
def visitors_per_company():

    report = get_company_report()

    return success_response({
        "report": report
    }, 200)