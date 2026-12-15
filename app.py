# Import Required Modules
from flask import Flask, jsonify
from config import Config
from routes.auth import auth_bp
from routes.permits import permits_bp
from flask import request
from utils import update_expired_permits
from routes.admin import admin_bp
from routes.entrance import entrance_bp
from routes.reports import reports_bp
from routes.pages import pages_bp
from flask import redirect, url_for
from werkzeug.exceptions import HTTPException
from utils import error_response


# Create a Flask Application
app = Flask(__name__)

# Load Application Configuration
app.config.from_object(Config)

# Register Authentication Blueprint
app.register_blueprint(auth_bp)
app.register_blueprint(permits_bp)
app.register_blueprint(admin_bp)
app.register_blueprint(entrance_bp)
app.register_blueprint(reports_bp)
app.register_blueprint(pages_bp)

# Update Expired Permits Before Related API Requests
@app.before_request
def check_expired_permits():

    if request.path.startswith((
        "/api/permits",
        "/api/admin",
        "/api/entrance",
        "/api/reports"
    )):
        update_expired_permits()

# Handle HTTP Errors for API Requests
@app.errorhandler(HTTPException)
def handle_http_error(error):

    if request.path.startswith("/api/"):
        if error.code == 500:
            return error_response("Internal server error.", 500)

        return error_response(error.description, error.code)

    return error

# Home Route
@app.route("/", methods=["GET"])
def home():
    return redirect(url_for("pages.login"))


# Run the Application
if __name__ == "__main__":
    app.run(debug=False)