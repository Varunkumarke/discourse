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
# CORS Configuration - SIMPLIFIED
# -------------------------
CORS(app, supports_credentials=True)

# -------------------------
# Database connection
# -------------------------
MONGODB_URI = os.getenv("MONGODB_URI", "mongodb://localhost:27017")
DB_NAME = os.getenv("DB_NAME", "auth_system")

try:
    mongo_client = MongoClient(MONGODB_URI)
    db = mongo_client[DB_NAME]
    app.db = db
    print(f"MongoDB connected successfully → DB: {DB_NAME}")
except Exception as e:
    print("MongoDB connection error:", e)
    raise e  # fail fast

# -------------------------
# Routes / Blueprints
# -------------------------
from routes.auth_routes import auth_routes
from routes.levels_routes import levels_routes  # NEW

app.register_blueprint(auth_routes, url_prefix="/api/auth")
app.register_blueprint(levels_routes)          # NEW (no prefix: paths already start with /api/...)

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
    PORT = int(os.getenv("PORT", 5000))
    app.run(host="0.0.0.0", port=PORT, debug=True)


