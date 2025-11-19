from flask import Blueprint, current_app, jsonify, request
from utils.auth_utils import jwt_required, admin_required

testimonials_bp = Blueprint("testimonials", __name__)


@testimonials_bp.route("/", methods=["GET"])
def list_testimonials():
    db = current_app.db
    q_pending = request.args.get("pending")
    query = {}
    if q_pending and q_pending.lower() == "true":
        query["approved"] = False
    docs = list(db.testimonials.find(query, {"_id": 0}))
    if not docs:
        docs = [{
            "id": "t1",
            "name": "Amaka Okoye",
            "school": "University of Lagos",
            "course": "Computer Engineering (Final Year)",
            "photoUrl": "/images/testimonials/amaka.jpg",
            "rating": 5,
            "review": "BuildWave handled my final year project from proposal to deployment...",
            "approved": True
        }]
    return jsonify(docs), 200


@testimonials_bp.route("/<tid>/approve", methods=["PUT"])
@admin_required
def approve_testimonial(tid):
    db = current_app.db
    res = db.testimonials.update_one({"id": tid}, {"$set": {"approved": True}})
    if res.matched_count:
        return jsonify({"ok": True}), 200
    return jsonify({"error": "not found"}), 404
