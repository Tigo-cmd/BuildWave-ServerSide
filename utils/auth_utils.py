import jwt
from functools import wraps
from flask import request, current_app, jsonify
from google.oauth2 import id_token
from google.auth.transport import requests as grequests


# -----------------------
# JWT Helpers
# -----------------------

def create_jwt(payload):
    secret = current_app.config["JWT_SECRET"]
    alg = current_app.config.get("JWT_ALGORITHM", "HS256")
    return jwt.encode(payload, secret, algorithm=alg)


def decode_jwt(token):
    secret = current_app.config["JWT_SECRET"]
    alg = current_app.config.get("JWT_ALGORITHM", "HS256")
    return jwt.decode(token, secret, algorithms=[alg])


# -----------------------
# Decorators
# -----------------------

def jwt_required(f):
    @wraps(f)
    def wrapper(*args, **kwargs):
        auth_header = request.headers.get("Authorization", "")
        if not auth_header.startswith("Bearer "):
            return jsonify({"error": "Missing or invalid token"}), 401

        token = auth_header.split(" ")[1]

        try:
            payload = decode_jwt(token)
        except jwt.ExpiredSignatureError:
            return jsonify({"error": "Token expired"}), 401
        except jwt.InvalidTokenError:
            return jsonify({"error": "Invalid token"}), 401

        # Attach user payload to request object
        request.user = payload
        print("Decoded payload:", payload)
        return f(*args, **kwargs)

    return wrapper


def admin_required(fn):
    @wraps(fn)
    @jwt_required
    def wrapper(*args, **kwargs):
        user = getattr(request, "user", {})
        if user.get("role") != "admin":
            return jsonify({"error": "Admin role required"}), 403
        print("User role:", user.get("role"))

        return fn(*args, **kwargs)

    return wrapper


# -----------------------
# Google OAuth Verification
# -----------------------

def verify_google_id_token(id_token_str):
    CLIENT_ID = current_app.config["GOOGLE_CLIENT_ID"]
    try:
        return id_token.verify_oauth2_token(
            id_token_str,
            grequests.Request(),
            CLIENT_ID
        )
    except Exception:
        raise
