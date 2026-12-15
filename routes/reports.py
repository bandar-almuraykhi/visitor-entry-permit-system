# Import Required Components
from flask import Blueprint, request, send_from_directory
from db import get_db_connection
from utils import success_response, error_response, role_required
# CSV Export Libraries
import csv
import re
from pathlib import Path
from datetime import datetime

# Create Reports Blueprint
reports_bp = Blueprint("reports", __name__, url_prefix="/api/reports")

# Configure CSV Export Directory
EXPORT_DIR = Path(__file__).resolve().parent.parent / "exports"

# Supported Report Types
REPORT_TYPES = (
    "permits_by_status",
    "visitors_per_day",
    "visitors_per_company"
)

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

# Protect CSV Values from Formula Injection
def sanitize_csv_value(value):

    if isinstance(value, str):
        if value.startswith(("\t", "\r", "\n")) or value.lstrip().startswith(
            ("=", "+", "-", "@")
        ):
            return "'" + value

    return value

# Export Report as CSV
@reports_bp.route("/export", methods=["POST"])
@role_required("admin")
def export_report():

    # Get the Requested Report Type
    data = request.get_json(silent=True)

    if not isinstance(data, dict):
        return error_response("Invalid JSON data.", 400)

    report_type = data.get("report_type")

    # Validate Report Type
    if report_type not in REPORT_TYPES:
        return error_response("Invalid report type.", 400)

    # Reuse Existing Report Functions
    if report_type == "permits_by_status":
        report = get_status_report()
        fieldnames = ["status", "total"]

    elif report_type == "visitors_per_day":
        report = get_daily_report()
        fieldnames = ["visit_date", "total_visitors"]

    else:
        report = get_company_report()
        fieldnames = ["company", "total_visitors"]

    # Create the Export Directory
    EXPORT_DIR.mkdir(parents=True, exist_ok=True)

    # Generate a Unique Timestamped Filename
    timestamp = datetime.now().strftime("%Y-%m-%d_%H-%M-%S-%f")
    filename = f"{report_type}_{timestamp}.csv"
    file_path = EXPORT_DIR / filename

    # Write Report Data to CSV
    with file_path.open("w", newline="", encoding="utf-8-sig") as csv_file:
        writer = csv.DictWriter(csv_file, fieldnames=fieldnames)
        writer.writeheader()

        # Write Sanitized Report Rows
        for row in report:
            safe_row = {
                key: sanitize_csv_value(value)
                for key, value in row.items()
            }

            writer.writerow(safe_row)

    # Return Export Information
    return success_response({
        "message": "Report exported successfully.",
        "filename": filename,
        "report_type": report_type,
        "download_url": f"/api/reports/exports/{filename}"
    }, 201)

# List Previously Exported CSV Files
@reports_bp.route("/exports", methods=["GET"])
@role_required("admin")
def list_exports():

    # Store Exported File Information
    files = []

    # Check if the Export Directory Exists
    if EXPORT_DIR.exists():

        # Retrieve CSV Files
        for file_path in EXPORT_DIR.glob("*.csv"):

            # Skip Invalid Files and Symbolic Links
            if not file_path.is_file() or file_path.is_symlink():
                continue

            # Validate Exported Filename
            pattern = (
                r"(permits_by_status|visitors_per_day|visitors_per_company)"
                r"_\d{4}-\d{2}-\d{2}_\d{2}-\d{2}-\d{2}-\d{6}\.csv"
            )

            if not re.fullmatch(pattern, file_path.name):
                continue

            # Get File Creation Date
            created_at = datetime.fromtimestamp(
                file_path.stat().st_mtime
            ).strftime("%Y-%m-%d %H:%M:%S")

            # Add File Information
            files.append({
                "filename": file_path.name,
                "created_at": created_at,
                "download_url": f"/api/reports/exports/{file_path.name}"
            })

    # Sort Files from Newest to Oldest
    files.sort(key=lambda file: file["created_at"], reverse=True)

    # Return Exported Files
    return success_response({
        "count": len(files),
        "files": files
    }, 200)

# Download an Exported CSV File
@reports_bp.route("/exports/<path:filename>", methods=["GET"])
@role_required("admin")
def download_export(filename):

    # Validate the Filename
    pattern = (
        r"(permits_by_status|visitors_per_day|visitors_per_company)"
        r"_\d{4}-\d{2}-\d{2}_\d{2}-\d{2}-\d{2}-\d{6}\.csv"
    )

    if not re.fullmatch(pattern, filename):
        return error_response("Invalid filename.", 400)

    # Check if the File Exists
    file_path = EXPORT_DIR / filename

    if not file_path.is_file() or file_path.is_symlink():
        return error_response("Exported file not found.", 404)

    # Download the CSV File Securely
    return send_from_directory(
        EXPORT_DIR,
        filename,
        as_attachment=True,
        mimetype="text/csv"
    )