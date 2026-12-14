# Import Required Modules
from functools import wraps
from flask import jsonify, session


# Standard Success Response
def success_response(data=None, status_code=200):
    return jsonify({
        "success": True,
        "data": data if data is not None else {}
    }), status_code


# Standard Error Response
def error_response(message, status_code=400):
    return jsonify({
        "success": False,
        "error": {
            "message": message
        }
    }), status_code


# Require User Authentication
def login_required(func):
    @wraps(func)
    def wrapper(*args, **kwargs):

        if "user_id" not in session:
            return error_response("Authentication required.", 401)

        return func(*args, **kwargs)

    return wrapper


# Require Specific User Roles
def role_required(*roles):
    def decorator(func):
        @wraps(func)
        def wrapper(*args, **kwargs):

            if "user_id" not in session:
                return error_response("Authentication required.", 401)

            if session.get("role") not in roles:
                return error_response("Access denied.", 403)

            return func(*args, **kwargs)

        return wrapper

    return decorator