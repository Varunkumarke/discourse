from flask import Blueprint
from controllers.auth_controller import (
    register,
    login,
    forgot_password,
    reset_password,
    logout
)
from utils.validators import (
    validate_register,
    validate_login,
    validate_forgot_password,
    validate_reset_password
)

auth_routes = Blueprint("auth", __name__)

# -------------------------
# Auth Routes
# -------------------------

@auth_routes.route("/register", methods=["POST"])
@validate_register
def register_route():
    return register()


@auth_routes.route("/login", methods=["POST"])
@validate_login
def login_route():
    return login()


@auth_routes.route("/forgot-password", methods=["POST"])
@validate_forgot_password
def forgot_password_route():
    return forgot_password()


@auth_routes.route("/reset-password", methods=["POST"])
@validate_reset_password
def reset_password_route():
    return reset_password()


@auth_routes.route("/logout", methods=["POST"])
def logout_route():
    return logout()
