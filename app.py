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

# Home Route
@app.route("/", methods=["GET"])
def home():
    return jsonify({
        "success": True,
        "data": {
            "message": "Welcome to Visitor Entry Permit System"
        }
    }), 200


# Run the Application
if __name__ == "__main__":
    app.run(debug=True)