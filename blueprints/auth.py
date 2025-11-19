from flask import Blueprint, request, current_app, jsonify
from utils.auth_utils import verify_google_id_token, create_jwt
from utils.auth_utils import jwt_required
from bson import ObjectId
from flask import Blueprint, current_app, jsonify
from werkzeug.security import generate_password_hash, check_password_hash
from datetime import datetime

auth_bp = Blueprint("auth", __name__)



@auth_bp.route("/seed-admin", methods=["POST"])
def seed_admin():
    """
    One-time endpoint to create a default admin user.
    POST request required.
    Only creates admin if not exists.
    """
    db = current_app.db
    users = db.users

    admin_email = "admin2@buildwave.com"
    admin_password = "admin123"  # Change this to a secure password
    admin_name = "Super Admin"

    existing_admin = users.find_one({"email": admin_email})
    if existing_admin:
        return jsonify({"message": "Admin already exists"}), 200

    hashed_pw = generate_password_hash(admin_password)

    admin_doc = {
        "email": admin_email,
        "password": hashed_pw,
        "name": admin_name,
        "role": "admin",
        "createdAt": datetime.utcnow().isoformat(),
        "updatedAt": datetime.utcnow().isoformat(),
    }

    result = users.insert_one(admin_doc)
    admin_doc["_id"] = str(result.inserted_id)

    return jsonify({
        "message": "Default admin created successfully",
        "admin": {
            "id": admin_doc["_id"],
            "email": admin_email,
            "name": admin_name,
            "role": "admin"
        }
    }), 201


# @auth_bp.route("/seed-admin", methods=["POST"])
# def seed_admin():
#     """
#     One-time endpoint to create a default admin user.
#     POST request required.
#     Only creates admin if not exists.
#     """
#     db = current_app.db
#     users = db.users
#
#     admin_email = "admin@buildwave.com"
#     admin_password = "admin123"  # Change this to a secure password
#     admin_name = "Super Admin"
#
#     existing_admin = users.find_one({"email": admin_email})
#     if existing_admin:
#         return jsonify({"message": "Admin already exists"}), 200
#
#     hashed_pw = generate_password_hash(admin_password)
#
#     admin_doc = {
#         "email": admin_email,
#         "password": hashed_pw,
#         "name": admin_name,
#         "role": "admin",
#         "createdAt": datetime.utcnow().isoformat(),
#         "updatedAt": datetime.utcnow().isoformat(),
#     }
#
#     result = users.insert_one(admin_doc)
#     admin_doc["_id"] = str(result.inserted_id)
#
#     return jsonify({
#         "message": "Default admin created successfully",
#         "admin": {
#             "id": admin_doc["_id"],
#             "email": admin_email,
#             "name": admin_name,
#             "role": "admin"
#         }
#     }), 201
#
#
# @auth_bp.route("/google", methods=["POST"])
# def google_signin():
#     """
#     POST { id_token: string }
#     Response: { token, user }
#     """
#     data = request.json or {}
#     id_token_str = data.get("id_token")
#     if not id_token_str:
#         return jsonify({"error": "id_token required"}), 400
#
#     try:
#         idinfo = verify_google_id_token(id_token_str)
#     except Exception as e:
#         return jsonify({"error": "invalid id_token", "details": str(e)}), 400
#
#     db = current_app.db
#     users = db.users
#
#     user = users.find_one({"google_sub": idinfo["sub"]})
#     now = datetime.utcnow().isoformat()
#     user_doc = {
#         "google_sub": idinfo["sub"],
#         "email": idinfo.get("email"),
#         "name": idinfo.get("name"),
#         "picture": idinfo.get("picture"),
#         "role": "student",
#         "updatedAt": now,
#     }
#
#     if user:
#         users.update_one({"_id": user["_id"]}, {"$set": user_doc})
#         user_doc = users.find_one({"_id": user["_id"]})
#     else:
#         user_doc.update({"createdAt": now})
#         res = users.insert_one(user_doc)
#         user_doc["_id"] = res.inserted_id
#
#     # generate app JWT
#     payload = {
#         "sub": str(user_doc["_id"]),
#         "email": user_doc["email"],
#         "name": user_doc["name"],
#         "role": user_doc.get("role", "student"),
#         "iat": int(datetime.utcnow().timestamp())
#     }
#     token = create_jwt(payload)
#
#     return jsonify({"token": token, "user": {"id": str(user_doc["_id"]), "name": user_doc["name"], "email": user_doc["email"], "role": user_doc["role"]}}), 200
#

# (auth_bp already defined above)

@auth_bp.route("/me", methods=["PUT"])
@jwt_required
def update_profile():
    """
    Update the authenticated user's profile (onboarding step).
    Requires Authorization: Bearer <app_jwt>
    Body may include: name, phone, school, location, course, level, hasProject, needsTopic
    """
    db = current_app.db
    users = db.users
    body = request.json or {}
    user_id = request.user.get("sub")  # this is string of ObjectId inserted earlier

    if not user_id:
        return jsonify({"error": "invalid token payload"}), 400

    allowed = {"name", "phone", "school", "location", "course", "level", "hasProject", "needsTopic"}
    update = {k: body[k] for k in allowed if k in body}

    if not update:
        return jsonify({"error": "no valid fields to update"}), 400

    update["updatedAt"] = datetime.utcnow().isoformat()

    try:
        users.update_one({"_id": ObjectId(user_id)}, {"$set": update})
    except Exception as e:
        return jsonify({"error": "update failed", "details": str(e)}), 500

    user_doc = users.find_one({"_id": ObjectId(user_id)}, {"google_sub": 0})
    # remove internal _id serialization issue for JSON: convert _id to string
    if user_doc and "_id" in user_doc:
        user_doc["id"] = str(user_doc["_id"])
        del user_doc["_id"]

    return jsonify({"user": user_doc}), 200


@auth_bp.route("/register", methods=["POST"])
def register_user():
    try:
        data = request.json or {}
        email = data.get("email")
        password = data.get("password")
        name = data.get("name")

        if not all([email, password, name]):
            return jsonify({"error": "Missing required fields"}), 400

        db = current_app.db
        users = db.users

        # Check if user already exists
        if users.find_one({"email": email}):
            return jsonify({"error": "User already exists"}), 409

        # ✅ Hash password before saving
        hashed_pw = generate_password_hash(password)

        user_doc = {
            "email": email,
            "password": hashed_pw,
            "name": name,
            "role": "student",
            "createdAt": datetime.utcnow().isoformat(),
            "updatedAt": datetime.utcnow().isoformat(),
        }

        result = users.insert_one(user_doc)
        user_doc["_id"] = result.inserted_id

        # Create JWT
        payload = {
            "sub": str(user_doc["_id"]),
            "email": email,
            "role": "student",
            "iat": int(datetime.utcnow().timestamp())
        }
        token = create_jwt(payload)

        return jsonify({
            "token": token,
            "user": {
                "id": str(user_doc["_id"]),
                "email": email,
                "name": name,
                "role": "student"
            }
        }), 201

    except Exception as e:
        print("Registration error:", e)
        return jsonify({"error": str(e)}), 500

@auth_bp.route("/login", methods=["POST"])
def login_user():
    try:
        data = request.json or {}
        email = data.get("email")
        password = data.get("password")

        if not all([email, password]):
            return jsonify({"error": "Missing email or password"}), 400

        db = current_app.db
        users = db.users

        user = users.find_one({"email": email})
        if not user:
            return jsonify({"error": "User not found"}), 404

        # ✅ Check the hashed password properly
        if not check_password_hash(user["password"], password):
            return jsonify({"error": "Invalid credentials"}), 401

        # Create JWT payload
        payload = {
            "sub": str(user["_id"]),
            "email": user["email"],
            "name": user.get("name"),
            "role": user.get("role", "student"),
            "iat": int(datetime.utcnow().timestamp())
        }
        token = create_jwt(payload)

        return jsonify({
            "token": token,
            "user": {
                "id": str(user["_id"]),
                "email": user["email"],
                "name": user.get("name"),
                "role": user.get("role", "student"),
            }
        }), 200

    except Exception as e:
        print("Login error ", e)
        return jsonify({"error": str(e)}), 500

