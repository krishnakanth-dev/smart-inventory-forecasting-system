from flask import Blueprint, request, jsonify, current_app
from flask_jwt_extended import (
    create_access_token,
    create_refresh_token,
    jwt_required,
    get_jwt_identity,
    get_jwt,
    decode_token
)
from werkzeug.security import generate_password_hash, check_password_hash

from app import db, limiter
from app.models import Business, User, RevokedToken

import json
from urllib.request import Request, urlopen

import hashlib
import hmac

from flask import current_app
from itsdangerous import URLSafeTimedSerializer
from itsdangerous import SignatureExpired, BadSignature
from sqlalchemy.exc import IntegrityError
from email_validator import validate_email, EmailNotValidError

auth_bp = Blueprint("auth", __name__)

def validate_password_strength(password):

    if len(password) < 12:
        return "Password must contain at least 12 characters."

    if not any(char.isupper() for char in password):
        return "Password must contain at least one uppercase letter."

    if not any(char.islower() for char in password):
        return "Password must contain at least one lowercase letter."

    if not any(char.isdigit() for char in password):
        return "Password must contain at least one number."

    if not any(not char.isalnum() for char in password):
        return "Password must contain at least one special character."

    return None

# =====================================
# USER REGISTRATION API
# =====================================

@auth_bp.route("/register", methods=["POST"])
def register():

    data = request.get_json(silent=True)

    if not isinstance(data, dict):
        return jsonify({
            "status": "error",
            "message": "Request body must contain valid JSON."
        }), 400

    # Extract user information
    business_name = data.get("business_name")
    full_name = data.get("full_name")
    email = data.get("email")
    password = data.get("password")

    # Extract optional business information
    business_type = data.get("business_type")
    address = data.get("address")
    phone = data.get("phone")
    business_email = data.get("business_email")

    # Validate optional field data types
    optional_fields = {
        "business_type": business_type,
        "address": address,
        "phone": phone,
        "business_email": business_email
    }

    for field_name, value in optional_fields.items():

        if value is not None and not isinstance(value, str):
            return jsonify({
                "status": "error",
                "message": f"{field_name} must be a string."
            }), 400


    # Clean optional fields
    business_type = business_type.strip() or None if business_type is not None else None
    address = address.strip() or None if address is not None else None
    phone = phone.strip() or None if phone is not None else None
    business_email = business_email.strip().lower() or None if business_email is not None else None


    # Validate optional field lengths
    if business_type and len(business_type) > 100:
        return jsonify({
            "status": "error",
            "message": "Business type cannot exceed 100 characters."
        }), 400

    if address and len(address) > 255:
        return jsonify({
            "status": "error",
            "message": "Address cannot exceed 255 characters."
        }), 400

    if phone and len(phone) > 20:
        return jsonify({
            "status": "error",
            "message": "Phone number cannot exceed 20 characters."
        }), 400

    if business_email and len(business_email) > 150:
        return jsonify({
            "status": "error",
            "message": "Business email cannot exceed 150 characters."
        }), 400

    # Validate optional business email format
    if business_email:
        try:
            business_email_info = validate_email(
                business_email,
                check_deliverability=False
            )
            business_email = business_email_info.normalized

        except EmailNotValidError:
            return jsonify({
                "status": "error",
                "message": "Please enter a valid business email address."
            }), 400

    # Validate required fields
    if not all([
        business_name,
        full_name,
        email,
        password
    ]):
        return jsonify({
            "status": "error",
            "message": "Business name, full name, email and password are required."
        }), 400

    # Validate data types
    if not all(
        isinstance(value, str)
        for value in [business_name, full_name, email, password]
    ):
        return jsonify({
            "status": "error",
            "message": "Required fields must be strings."
        }), 400

    # Clean input
    business_name = business_name.strip()
    full_name = full_name.strip()
    email = email.strip().lower()

    if not business_name or not full_name or not email:
        return jsonify({
            "status": "error",
            "message": "Required fields cannot be empty."
        }), 400

    password_error = validate_password_strength(password)

    if password_error:
        return jsonify({
            "status": "error",
            "message": password_error
        }), 400

    if len(business_name) > 150 or len(full_name) > 150:
        return jsonify({
            "status": "error",
            "message": "Business name or full name is too long."
        }), 400

    if len(email) > 255:
        return jsonify({
            "status": "error",
            "message": "Email address is too long."
        }), 400

    # Validate email format
    try:
        email_info = validate_email(
            email,
            check_deliverability=False
        )
        email = email_info.normalized


    except EmailNotValidError:
        return jsonify({
        "status": "error",
        "message": "Please enter a valid email address."
        }), 400

    # Check whether email already exists
    existing_user = User.query.filter_by(email=email).first()

    if existing_user:
        return jsonify({
            "status": "error",
            "message": "An account with this email already exists."
        }), 409

    try:

        # Create business
        new_business = Business(
            business_name=business_name,
            business_type=business_type,
            address=address,
            phone=phone,
            email=business_email or email
        )

        db.session.add(new_business)

        # Generate business_id
        db.session.flush()

        # Hash password
        hashed_password = generate_password_hash(password)

        # Create business owner
        new_user = User(
            business_id=new_business.business_id,
            full_name=full_name,
            email=email,
            password_hash=hashed_password,
            role="owner"
        )

        db.session.add(new_user)

        # Save both records
        db.session.commit()

        # Generate JWT token
        access_token = create_access_token(
            identity=str(new_user.user_id),
            additional_claims={
                "business_id": new_business.business_id,
                "role": new_user.role
            }
        )
        refresh_token = create_refresh_token(
            identity=str(new_user.user_id),
            additional_claims={
                "business_id": new_business.business_id,
                "role": new_user.role
            }
        )

        return jsonify({
            "status": "success",
            "message": "Business registered successfully!",

            "business": {
                "business_id": new_business.business_id,
                "business_name": new_business.business_name
            },

            "user": {
                "user_id": new_user.user_id,
                "full_name": new_user.full_name,
                "email": new_user.email,
                "role": new_user.role
            },

            "access_token": access_token,
            "refresh_token": refresh_token

        }), 201

    except IntegrityError:

        db.session.rollback()

        return jsonify({
            "status": "error",
            "message": "An account with this email may already exist."
        }), 409

    except Exception:

        db.session.rollback()

        return jsonify({
            "status": "error",
            "message": "Registration failed due to a server error."
        }), 500



# =====================================
# USER LOGIN API
# =====================================

@auth_bp.route("/login", methods=["POST"])
@limiter.limit("5 per minute")
def login():

    data = request.get_json(silent=True)

    if not isinstance(data, dict):
        return jsonify({
            "status": "error",
            "message": "Request body must contain valid JSON."
        }), 400

    email = data.get("email")
    password = data.get("password")

    # Validate required fields
    if not isinstance(email, str) or not isinstance(password, str):
        return jsonify({
            "status": "error",
            "message": "Email and password are required."
        }), 400

    email = email.strip().lower()

    if not email or not password:
        return jsonify({
            "status": "error",
            "message": "Email and password are required."
        }), 400

    # Find user
    user = User.query.filter_by(email=email).first()

    # Verify password
    if user is None or not check_password_hash(
        user.password_hash,
        password
    ):
        return jsonify({
            "status": "error",
            "message": "Invalid email or password."
        }), 401

    # Generate JWT token
    access_token = create_access_token(
        identity=str(user.user_id),
        additional_claims={
            "business_id": user.business_id,
            "role": user.role
        }
    )
    refresh_token = create_refresh_token(
        identity=str(user.user_id),
        additional_claims={
            "business_id": user.business_id,
            "role": user.role
        }
    )

    return jsonify({

        "status": "success",

        "message": "Login successful!",

        "user": {
            "user_id": user.user_id,
            "full_name": user.full_name,
            "email": user.email,
            "role": user.role,
            "business_id": user.business_id
        },

        "access_token": access_token,
        "refresh_token": refresh_token

    }), 200


# =====================================
# JWT PROTECTED PROFILE API
# =====================================

@auth_bp.route("/profile", methods=["GET"])
@jwt_required()
def profile():

    # Get logged-in user's ID from JWT
    user_id = get_jwt_identity()

    # Find user in database
    user = db.session.get(User, int(user_id))

    if user is None:
        return jsonify({
            "status": "error",
            "message": "User not found."
        }), 404

    return jsonify({
        "status": "success",
        "message": "Authenticated user profile retrieved successfully!",
        "user": {
            "user_id": user.user_id,
            "full_name": user.full_name,
            "email": user.email,
            "role": user.role,
            "business_id": user.business_id,
            "business_name": user.business.business_name
        }
    }), 200

# =====================================
# JWT TOKEN REFRESH API
# =====================================

@auth_bp.route("/refresh", methods=["POST"])
@jwt_required(refresh=True)
def refresh():

    user_id = get_jwt_identity()
    current_token = get_jwt()

    # Verify the user still exists
    user = db.session.get(User, int(user_id))

    if user is None:
        return jsonify({
            "status": "error",
            "message": "User not found."
        }), 404

    try:
        # Revoke the old refresh token
        revoked_token = RevokedToken(
            jti=current_token["jti"],
            token_type="refresh"
        )

        db.session.add(revoked_token)
        db.session.commit()

        # Generate a new access token
        access_token = create_access_token(
            identity=str(user.user_id),
            additional_claims={
                "business_id": user.business_id,
                "role": user.role
            }
        )

        # Generate a new refresh token
        refresh_token = create_refresh_token(
            identity=str(user.user_id),
            additional_claims={
                "business_id": user.business_id,
                "role": user.role
            }
        )

        return jsonify({
            "status": "success",
            "access_token": access_token,
            "refresh_token": refresh_token
        }), 200

    except Exception:

        db.session.rollback()

        current_app.logger.exception(
            "Token refresh failed."
        )

        return jsonify({
            "status": "error",
            "message": "Unable to refresh session."
        }), 500

# =====================================
# USER LOGOUT API
# =====================================

@auth_bp.route("/logout", methods=["POST"])
@jwt_required(refresh=True)
def logout():

    user_id = get_jwt_identity()
    refresh_token_data = get_jwt()

    data = request.get_json(silent=True)

    if not isinstance(data, dict):
        return jsonify({
            "status": "error",
            "message": "Access token is required."
        }), 400

    access_token = data.get("access_token")

    if not isinstance(access_token, str) or not access_token:
        return jsonify({
            "status": "error",
            "message": "Access token is required."
        }), 400

    # Decode access token, allowing expiration.
    # Signature and other JWT validations remain enabled.
    try:
        access_token_data = decode_token(
            access_token,
            allow_expired=True
        )

    except Exception:
        return jsonify({
            "status": "error",
            "message": "Invalid access token."
        }), 400

    # Verify token type and ownership
    if (
        access_token_data.get("type") != "access"
        or access_token_data.get("sub") != user_id
    ):
        return jsonify({
            "status": "error",
            "message": "Invalid access token."
        }), 400

    access_jti = access_token_data["jti"]
    refresh_jti = refresh_token_data["jti"]

    try:
        existing_access = RevokedToken.query.filter_by(
            jti=access_jti
        ).first()

        existing_refresh = RevokedToken.query.filter_by(
            jti=refresh_jti
        ).first()

        if existing_access or existing_refresh:
            return jsonify({
                "status": "error",
                "message": "Token has already been revoked."
            }), 400

        db.session.add_all([
            RevokedToken(
                jti=access_jti,
                token_type="access"
            ),
            RevokedToken(
                jti=refresh_jti,
                token_type="refresh"
            )
        ])

        db.session.commit()

        return jsonify({
            "status": "success",
            "message": "Logged out successfully."
        }), 200

    except Exception:

        db.session.rollback()

        current_app.logger.exception("Logout failed.")

        return jsonify({
            "status": "error",
            "message": "Unable to log out."
        }), 500

# =====================================
# FORGOT PASSWORD API
# =====================================

@auth_bp.route("/forgot-password", methods=["POST"])
def forgot_password():

    data = request.get_json(silent=True)

    if not isinstance(data, dict):
        return jsonify({
            "status": "error",
            "message": "Invalid request."
        }), 400

    email = data.get("email")

    if not isinstance(email, str) or not email.strip():
        return jsonify({
            "status": "error",
            "message": "Valid email address is required."
        }), 400

    email = email.strip().lower()

    user = User.query.filter_by(email=email).first()

    # Do not reveal whether an account exists
    if user is None:
        return jsonify({
            "status": "success",
            "message": "If an account exists, a password reset link will be sent."
        }), 200

    try:

        serializer = URLSafeTimedSerializer(
            current_app.config["SECRET_KEY"]
        )

        password_fingerprint = hashlib.sha256(
            user.password_hash.encode("utf-8")
        ).hexdigest()

        token = serializer.dumps(
            {
                "user_id": user.user_id,
                "password_hash_fingerprint": password_fingerprint
        },
        salt="password-reset"
    )

        reset_link = (
            f"{current_app.config['FRONTEND_URL']}"
            f"/reset-password?token={token}"
        )

        emailjs_config = {
            "service_id": current_app.config["EMAILJS_SERVICE_ID"],
            "template_id": current_app.config["EMAILJS_TEMPLATE_ID"],
            "user_id": current_app.config["EMAILJS_PUBLIC_KEY"],
            "accessToken": current_app.config["EMAILJS_PRIVATE_KEY"],
            "template_params": {
                "email": user.email,
                "link": reset_link
            }
        }

        required_settings = [
            emailjs_config["service_id"],
            emailjs_config["template_id"],
            emailjs_config["user_id"],
            emailjs_config["accessToken"]
        ]

        if not all(required_settings):
            raise RuntimeError("EmailJS configuration is incomplete.")

        email_data = json.dumps(emailjs_config).encode("utf-8")

        email_request = Request(
            current_app.config["EMAILJS_API_URL"],
            data=email_data,
            headers={
                "Content-Type": "application/json"
            },
            method="POST"
        )

        with urlopen(email_request, timeout=15) as response:
            if response.status != 200:
                raise RuntimeError(
                    f"EmailJS returned status {response.status}."
                )

        return jsonify({
            "status": "success",
            "message": "If an account exists, a password reset link will be sent."
        }), 200

    except Exception:

        current_app.logger.exception(
            "Password reset email could not be sent."
        )

        return jsonify({
            "status": "error",
            "message": "Unable to send password reset email."
        }), 500


# =====================================
# RESET PASSWORD API
# =====================================

@auth_bp.route("/reset-password", methods=["POST"])
def reset_password():

    data = request.get_json(silent=True)

    if not isinstance(data, dict):
        return jsonify({
            "status": "error",
            "message": "Invalid request."
        }), 400

    token = data.get("token")
    new_password = data.get("new_password")

    if not isinstance(token, str) or not token:
        return jsonify({
            "status": "error",
            "message": "Reset token is required."
        }), 400

    if not isinstance(new_password, str):
        return jsonify({
            "status": "error",
            "message": "Password must be a valid string."
        }), 400

    password_error = validate_password_strength(new_password)

    if password_error:
        return jsonify({
            "status": "error",
            "message": password_error
        }), 400

    try:

        serializer = URLSafeTimedSerializer(
            current_app.config["SECRET_KEY"]
        )

        token_data = serializer.loads(
            token,
            salt="password-reset",
            max_age=int(
                current_app.config.get(
                    "RESET_TOKEN_EXPIRY_MINUTES",
                    15
                )
            ) * 60
        )

        # Validate token payload
        if (
            not isinstance(token_data, dict)
            or "user_id" not in token_data
            or not isinstance(
                token_data.get("password_hash_fingerprint"),
                str
            )
        ):
            raise BadSignature("Invalid token data.")

        user = db.session.get(
            User,
            token_data["user_id"]
        )

        if user is None:
            raise BadSignature("User not found.")

        # Reject tokens issued before a password change
        current_fingerprint = hashlib.sha256(
            user.password_hash.encode("utf-8")
        ).hexdigest()

        if not hmac.compare_digest(
            current_fingerprint,
            token_data["password_hash_fingerprint"]
        ):
            raise BadSignature("Password has already changed.")

        user.password_hash = generate_password_hash(new_password)

        db.session.commit()

        return jsonify({
            "status": "success",
            "message": "Password reset successfully. Please log in with your new password."
        }), 200

    except SignatureExpired:

        return jsonify({
            "status": "error",
            "message": "Password reset link has expired."
        }), 400

    except BadSignature:

        return jsonify({
            "status": "error",
            "message": "Invalid or already used password reset link."
        }), 400

    except Exception:

        db.session.rollback()

        current_app.logger.exception(
            "Password reset failed."
        )

        return jsonify({
            "status": "error",
            "message": "Unable to reset password."
        }), 500