import os
import jwt
import hashlib
import secrets
from datetime import datetime, timedelta
from flask import request, jsonify, current_app
from dotenv import load_dotenv

from models.user import User
from utils.email_service import send_email

load_dotenv()

JWT_SECRET = os.getenv("JWT_SECRET", "your-secret-key")
JWT_EXP_DAYS = 7


# -------------------------
# Generate JWT Token
# -------------------------
def generate_token(user_id):
    payload = {
        "userId": str(user_id),
        "exp": datetime.utcnow() + timedelta(days=JWT_EXP_DAYS)
    }
    return jwt.encode(payload, JWT_SECRET, algorithm="HS256")


# -------------------------
# Register
# -------------------------
def register():
    try:
        data = request.get_json()
        name = data.get("name")
        email = data.get("email")
        password = data.get("password")
        role = data.get("role", "user")  # Default to user if not provided

        users = current_app.db.users

        if users.find_one({"email": email}):
            return jsonify({"message": "User already exists"}), 400

        user = User(name=name, email=email, role=role)
        user.set_password(password)

        users.insert_one(user.to_mongo())

        token = generate_token(user._id)

        send_email(
            email,
            "Welcome to RecipeMaster",
            f"Hello {user.name}, welcome to RecipeMaster!"
        )

        return jsonify({
            "message": "User registered successfully",
            "token": token,
            "user": user.to_json()
        }), 201

    except Exception as e:
        print("Registration error:", e)
        return jsonify({"message": "Server error during registration"}), 500


# -------------------------
# Login
# -------------------------
def login():
    try:
        data = request.get_json()
        email = data.get("email")
        password = data.get("password")

        users = current_app.db.users
        user_data = users.find_one({"email": email})

        if not user_data:
            return jsonify({"message": "Invalid credentials"}), 401

        user = User.from_mongo(user_data)

        if not user or not user.check_password(password):
            return jsonify({"message": "Invalid credentials"}), 401

        token = generate_token(user._id)

        return jsonify({
            "message": "Login successful",
            "token": token,
            "user": user.to_json()
        }), 200

    except Exception as e:
        print("Login error:", e)
        return jsonify({"message": "Server error during login"}), 500


# -------------------------
# Forgot password
# -------------------------
def forgot_password():
    try:
        data = request.get_json()
        email = data.get("email")

        users = current_app.db.users
        user_data = users.find_one({"email": email})

        if not user_data:
            return jsonify({
                "message": "If an account exists, a reset link will be sent"
            }), 200

        reset_token = secrets.token_hex(32)
        reset_token_hash = hashlib.sha256(reset_token.encode()).hexdigest()

        users.update_one(
            {"_id": user_data["_id"]},
            {"$set": {
                "resetPasswordToken": reset_token_hash,
                "resetPasswordExpires": datetime.utcnow() + timedelta(hours=1)
            }}
        )

        reset_url = f"http://localhost:5173/reset-password?token={reset_token}"

        send_email(
            email,
            "Password Reset Request",
            f"""Hello {user_data['name']},

Click the link below to reset your password:

{reset_url}

This link will expire in 1 hour.
"""
        )

        return jsonify({"message": "Password reset link sent"}), 200

    except Exception as e:
        print("Forgot password error:", e)
        return jsonify({"message": "Server error"}), 500


# -------------------------
# Reset password
# -------------------------
def reset_password():
    try:
        data = request.get_json()
        token = data.get("token")
        new_password = data.get("newPassword")

        reset_token_hash = hashlib.sha256(token.encode()).hexdigest()
        users = current_app.db.users

        user_data = users.find_one({
            "resetPasswordToken": reset_token_hash,
            "resetPasswordExpires": {"$gt": datetime.utcnow()}
        })

        if not user_data:
            return jsonify({"message": "Invalid or expired token"}), 400

        user = User.from_mongo(user_data)
        user.set_password(new_password)

        users.update_one(
            {"_id": user._id},
            {"$set": {
                "password": user.password,
                "resetPasswordToken": None,
                "resetPasswordExpires": None
            }}
        )

        send_email(
            user.email,
            "Password Reset Successful",
            f"Hello {user.name}, your password has been reset successfully."
        )

        return jsonify({"message": "Password reset successful"}), 200

    except Exception as e:
        print("Reset password error:", e)
        return jsonify({"message": "Server error"}), 500


# -------------------------
# Logout
# -------------------------
def logout():
    return jsonify({"message": "Logout successful"}), 200
