from flask import Blueprint, current_app, request, jsonify
from utils.auth_utils import admin_required, jwt_required
from datetime import datetime
from bson import ObjectId

admin_bp = Blueprint("admin", __name__)


@admin_bp.route("/dashboard", methods=["GET"])
@jwt_required
def admin_dashboard():
    """
    Admin-only route to test access control.
    Requires Authorization: Bearer <token>
    """
    db = current_app.db
    user_id = request.user.get("sub")

    # Fetch user from DB to check role
    user = db.users.find_one({"_id": ObjectId(user_id)})
    if not user:
        return jsonify({"error": "User not found"}), 404

    if user.get("role") != "admin":
        return jsonify({"error": "Forbidden: Admin access only"}), 403

    # Example: Fetch some summary data
    total_users = db.users.count_documents({})
    total_projects = db.projects.count_documents({}) if "projects" in db.list_collection_names() else 0

    return jsonify({
        "message": "Welcome, admin!",
        "stats": {
            "total_users": total_users,
            "total_projects": total_projects
        }
    }), 200

@admin_bp.route("/projects", methods=["GET"])
@admin_required
def list_projects_admin():
    db = current_app.db
    filters = {}
    level = request.args.get("level")
    status = request.args.get("status")
    if level:
        filters["level"] = level
    if status:
        filters["status"] = status
    projects = list(db.projects.find(filters, {"_id":0}))
    return jsonify(projects), 200

@admin_bp.route("/projects/<project_id>", methods=["PUT"])
@admin_required
def update_project(project_id):
    db = current_app.db
    body = request.json or {}
    update = {}
    if "status" in body:
        update["status"] = body["status"]
        update.setdefault("timeline", []).append({"time": datetime.utcnow().isoformat(), "actor": "admin", "text": f"Status changed to {body['status']}"})
    if "assignedTo" in body:
        update["assignedTo"] = body["assignedTo"]
    if not update:
        return jsonify({"error":"no updates provided"}), 400
    # apply update
    db.projects.update_one({"id": project_id}, {"$set": update})
    return jsonify({"ok": True}), 200


@admin_bp.route("/users", methods=["GET"])
@jwt_required
def get_all_users():
    """
    Admin route: Get all users
    """
    db = current_app.db
    users = db.users

    # only admins can access
    if request.user.get("role") != "admin":
        return jsonify({"error": "Unauthorized"}), 403

    all_users = list(users.find({}, {"password": 0}))  # exclude passwords
    for u in all_users:
        u["_id"] = str(u["_id"])

    return jsonify({"users": all_users}), 200

