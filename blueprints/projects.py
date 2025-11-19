from flask import Blueprint, request, current_app, jsonify, send_from_directory
from utils.id_generator import generate_project_id
from utils.auth_utils import jwt_required
import os
from datetime import datetime
from bson import ObjectId

projects_bp = Blueprint("projects", __name__)


@projects_bp.route("", methods=["GET"])
@jwt_required
def list_projects():
    """Return all projects for the logged-in user"""
    db = current_app.db
    user_id = request.user.get("sub")  # assuming JWT has "sub"

    # find all projects for this user
    projects = list(db.projects.find({"userId": user_id}, {"_id": 0}))

    # Optional: add lastUpdate field from timeline
    for p in projects:
        if p.get("timeline"):
            p["lastUpdate"] = p["timeline"][-1]["time"]

    user = {"name": request.user.get("name"), "school": request.user.get("school")}

    return jsonify({"projects": projects, "user": user}), 200


@projects_bp.route("", methods=["POST"])
@jwt_required
def create_project():
    db = current_app.db
    body = request.json or {}
    project_id = generate_project_id(db)
    user_sub = request.user.get("sub")

    project = {
        "id": project_id,
        "title": body.get("project_title") or body.get("title") or "Untitled Project",
        "userId": user_sub,
        "level": body.get("academic_level"),
        "discipline": body.get("discipline"),
        "status": "Submitted",
        "progress": 0,
        "assignedTo": None,
        "timeline": [
            {
                "time": datetime.utcnow().isoformat(),
                "actor": "student",
                "text": "Project submitted"
            }
        ],
        "deliverables": [],
        "contact": {
            "email": request.user.get("email"),
            "phone": body.get("phone")
        },
        "createdAt": datetime.utcnow().isoformat(),
    }

    # Insert into database
    result = db.projects.insert_one(project)

    # Mongo adds _id -> convert it to string
    project["_id"] = str(result.inserted_id)

    return jsonify({
        "projectId": project_id,
        "project": project
    }), 201


@projects_bp.route("/<project_id>", methods=["GET"])
def get_project(project_id):
    db = current_app.db
    proj = db.projects.find_one({"id": project_id}, {"_id": 0})
    if not proj:
        return jsonify({"error": "not found"}), 404

    # optional public-access email verification
    email = request.args.get("email")
    if email:
        user = db.users.find_one({"email": email})
        if not user:
            return jsonify({"error": "email verification failed"}), 403

        if str(user.get("_id")) != str(proj.get("userId")):
            if user.get("email") != proj.get("contact", {}).get("email"):
                return jsonify({"error": "forbidden"}), 403

    print(proj)

    # **IMPORTANT FIX**
    return jsonify({"project": proj}), 200


@projects_bp.route("/<project_id>/progress-request", methods=["POST"])
def progress_request(project_id):
    db = current_app.db
    body = request.json or {}
    msg = body.get("message", "Student requested progress update")
    # append to timeline and create a progress request record
    res = db.projects.update_one({"id": project_id}, {
        "$push": {"timeline": {"time": datetime.utcnow().isoformat(), "actor": "student", "text": msg}}})
    if res.matched_count:
        # in real app notify admins / assigned staff
        return jsonify({"ok": True}), 200
    return jsonify({"error": "not found"}), 404


@projects_bp.route("/<project_id>/messages", methods=["POST"])
@jwt_required
def post_message(project_id):
    db = current_app.db
    body = request.json or {}
    text = body.get("message")
    if not text:
        return jsonify({"error": "message required"}), 400
    entry = {"time": datetime.utcnow().isoformat(), "actor": request.user.get("email") or request.user.get("sub"),
             "text": text}
    res = db.projects.update_one({"id": project_id}, {"$push": {"timeline": entry}})
    if res.matched_count:
        return jsonify({"ok": True, "entry": entry}), 200
    return jsonify({"error": "not found"}), 404


@projects_bp.route("/<project_id>/deliverable", methods=["POST"])
def upload_deliverable(project_id):
    """
    For file uploads (multipart/form-data)
    Field: file
    """
    db = current_app.db
    if 'file' not in request.files:
        return jsonify({"error": "file required"}), 400
    f = request.files['file']
    uploads_dir = current_app.config["UPLOADS_DIR"]
    filename = f"{project_id}__{int(datetime.utcnow().timestamp())}__{f.filename}"
    filepath = os.path.join(uploads_dir, filename)
    f.save(filepath)
    file_record = {"id": ObjectId(), "name": f.filename,
                   "url": f"{current_app.config['APP_BASE_URL']}/uploads/{filename}"}
    db.projects.update_one({"id": project_id}, {"$push": {"deliverables": file_record}})
    return jsonify({"ok": True, "deliverable": file_record}), 201


# static serve for uploads (dev only)
@projects_bp.route("/uploads/<path:filename>", methods=["GET"])
def serve_upload(filename):
    uploads_dir = current_app.config["UPLOADS_DIR"]
    return send_from_directory(uploads_dir, filename, as_attachment=True)
