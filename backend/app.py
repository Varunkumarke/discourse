import os
from flask import Flask, jsonify
from flask_cors import CORS
from pymongo import MongoClient
from dotenv import load_dotenv

# -------------------------
# Load environment variables
# -------------------------
load_dotenv()

app = Flask(__name__)

# -------------------------
# CORS Configuration
# -------------------------
CORS(app, supports_credentials=True)

# -------------------------
# Database connection (PyMongo)
# -------------------------
MONGODB_URI = os.getenv("MONGODB_URI", "mongodb://10.4.16.167:27017")
DB_NAME = os.getenv("DB_NAME", "auth_system")   # ✔ keep this if your DB is auth_system


try:
    mongo_client = MongoClient(MONGODB_URI)
    db = mongo_client[DB_NAME]
    app.db = db  # ✔ attach db to app context
    print(f"MongoDB connected successfully → DB: {DB_NAME}")
except Exception as e:
    print("MongoDB connection error:", e)
    raise e

# -------------------------
# Routes / Blueprints
# -------------------------
from routes.auth_routes import auth_routes
from routes.levels_routes import levels_routes

app.register_blueprint(auth_routes, url_prefix="/api/auth")
app.register_blueprint(levels_routes)  # paths already start with /api/...

# -------------------------
# Health check
# -------------------------
@app.route("/health", methods=["GET"])
def health_check():
    return jsonify({"status": "OK", "message": "Server is running"}), 200

# -------------------------
# 404 handler
# -------------------------
@app.errorhandler(404)
def not_found(e):
    return jsonify({"message": "Endpoint not found"}), 404

# -------------------------
# Server start
# -------------------------
if __name__ == "__main__":
    PORT = int(os.getenv("PORT", 3003))
    app.run(host="0.0.0.0", port=PORT, debug=True)
