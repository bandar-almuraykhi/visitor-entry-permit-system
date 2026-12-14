# Import Required Modules
from flask import Flask, jsonify
from config import Config
from routes.auth import auth_bp
from routes.permits import permits_bp


# Create a Flask Application
app = Flask(__name__)

# Load Application Configuration
app.config.from_object(Config)

# Register Authentication Blueprint
app.register_blueprint(auth_bp)
app.register_blueprint(permits_bp)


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