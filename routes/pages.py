# Import Required Components
from functools import wraps
from flask import Blueprint, render_template, session, redirect, url_for, abort
from db import get_db_connection
from utils import update_expired_permits
# Create Pages Blueprint
pages_bp = Blueprint("pages", __name__)


# Define Dashboard Routes by Role
dashboard_routes = {
    "visitor": "pages.visitor",
    "admin": "pages.admin",
    "security_guard": "pages.security"
}


# Protect Pages Based on User Role
def page_role_required(*roles):

    def decorator(func):

        @wraps(func)
        def wrapper(*args, **kwargs):

            # Check Authentication
            if "user_id" not in session:
                return redirect(url_for("pages.login"))
            
            # Check User Role
            if session.get("role") not in roles:
                abort(403)

            return func(*args, **kwargs)

        return wrapper

    return decorator


# Login Page
@pages_bp.route("/login")
def login():

    if "user_id" in session:
        destination = dashboard_routes.get(session.get("role"))

        if destination:
            return redirect(url_for(destination))

    return render_template("login.html")


# Registration Page
@pages_bp.route("/register")
def register():

    if "user_id" in session:
        destination = dashboard_routes.get(session.get("role"))

        if destination:
            return redirect(url_for(destination))

    return render_template("register.html")


# Visitor Dashboard
@pages_bp.route("/visitor")
@page_role_required("visitor")
def visitor():

    return render_template("visitor.html")


# Admin Dashboard
@pages_bp.route("/admin")
@page_role_required("admin")
def admin():

    return render_template("admin.html")


# Security Guard Dashboard
@pages_bp.route("/security")
@page_role_required("security_guard")
def security():

    return render_template("security.html")


# Approved or Used Permit Page
@pages_bp.route("/permit/<int:permit_id>")
@page_role_required("visitor", "admin")
def permit(permit_id):

    # Update Expired Permits
    update_expired_permits()

    # Connect to the Database
    connection = get_db_connection()
    cursor = connection.cursor(dictionary=True)

    try:

        # Retrieve Permit Information
        cursor.execute("""
            SELECT user_id, status
            FROM permits
            WHERE id = %s
        """, (permit_id,))

        permit = cursor.fetchone()

        # Check if the Permit Exists
        if not permit:
            abort(404)

        # Validate Permit Ownership for Visitors
        if session.get("role") == "visitor" and permit["user_id"] != session["user_id"]:
            abort(403)

        # Validate Permit Status
        if permit["status"] not in ("APPROVED", "USED"):
            abort(409)

        # Display Approved or Used Permit Page
        return render_template(
            "permit.html",
            permit_id=permit_id
        )

    finally:

        cursor.close()
        connection.close()