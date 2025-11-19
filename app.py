from flask import Flask
from flask import jsonify
from flask_cors import CORS
import os
from pymongo import MongoClient
from dotenv import load_dotenv

load_dotenv()
from utils.db_utils import seed_default_admin


def create_app():
    app = Flask(__name__)
    CORS(app, resources={r"/*": {"origins": "*"}})
    app.config.from_mapping(
        MONGO_URI=os.getenv("MONGO_URI"),
        JWT_SECRET=os.getenv("JWT_SECRET"),
        JWT_ALGORITHM=os.getenv("JWT_ALGORITHM", "HS256"),
        GOOGLE_CLIENT_ID=os.getenv("GOOGLE_CLIENT_ID"),
        UPLOADS_DIR=os.getenv("UPLOADS_DIR", "./uploads"),
        APP_BASE_URL=os.getenv("APP_BASE_URL", "http://localhost:3000")
    )

    # DB client
    client = MongoClient(app.config["MONGO_URI"])
    db = client.get_default_database()
    app.db = db

    # ensure uploads dir
    os.makedirs(app.config["UPLOADS_DIR"], exist_ok=True)
    # register blueprints
    from blueprints.auth import auth_bp
    from blueprints.services import services_bp
    from blueprints.testimonials import testimonials_bp
    from blueprints.projects import projects_bp
    from blueprints.admin import admin_bp

    app.register_blueprint(auth_bp, url_prefix="/auth")
    app.register_blueprint(services_bp, url_prefix="/api/services")
    app.register_blueprint(testimonials_bp, url_prefix="/api/testimonials")
    app.register_blueprint(projects_bp, url_prefix="/api/projects")
    app.register_blueprint(admin_bp, url_prefix="/api/admin")

    @app.get("/")
    def health():
        return jsonify({"status": "ok", "message": "BuildWave API"}), 200

    return app


if __name__ == "__main__":
    app = create_app()
    port = int(os.getenv("PORT", 5000))
    app.run(host="0.0.0.0", port=port, debug=True)
