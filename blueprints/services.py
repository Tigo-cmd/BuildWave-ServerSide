from flask import Blueprint, current_app, jsonify

services_bp = Blueprint("services", __name__)

@services_bp.route("/", methods=["GET"])
def list_services():
    db = current_app.db
    services = list(db.services.find({}, {"_id": 0}))
    # if empty, return some mock
    if not services:
        services = [
            {"id":"s1","title":"Project Development (Undergraduate)","description":"Full-stack project build","tags":["web","embedded"],"level":"Undergraduate","fromPrice":15000,"examples":["BW-2025-0001"]},
            {"id":"s2","title":"Research Writing (Masters)","description":"Thesis writing assistance","tags":["writing"],"level":"Masters","fromPrice":30000,"examples":[]}
        ]
    return jsonify(services), 200
