# Import Required Modules
from flask import Flask, jsonify
from config import Config


# Create a Flask Application
app = Flask(__name__)

# Load Application Configuration
app.config.from_object(Config)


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