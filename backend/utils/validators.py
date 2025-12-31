from flask import request, jsonify
from functools import wraps

def error_response(message):
    return jsonify({"message": message}), 400


def validate_register(func):
    @wraps(func)
    def wrapper(*args, **kwargs):
        data = request.json or {}
        if not data.get("name"):
            return error_response("Name is required")
        if not data.get("email"):
            return error_response("Please enter a valid email")
        if not data.get("password") or len(data.get("password")) < 8:
            return error_response("Password must be at least 8 characters")
        return func(*args, **kwargs)
    return wrapper


def validate_login(func):
    @wraps(func)
    def wrapper(*args, **kwargs):
        data = request.json or {}
        if not data.get("email"):
            return error_response("Please enter a valid email")
        if not data.get("password"):
            return error_response("Password is required")
        return func(*args, **kwargs)
    return wrapper


def validate_forgot_password(func):
    @wraps(func)
    def wrapper(*args, **kwargs):
        data = request.json or {}
        if not data.get("email"):
            return error_response("Please enter a valid email")
        return func(*args, **kwargs)
    return wrapper


def validate_reset_password(func):
    @wraps(func)
    def wrapper(*args, **kwargs):
        data = request.json or {}
        if not data.get("newPassword") or len(data.get("newPassword")) < 8:
            return error_response("Password must be at least 8 characters")
        if not data.get("token"):
            return error_response("Reset token is required")
        return func(*args, **kwargs)
    return wrapper
