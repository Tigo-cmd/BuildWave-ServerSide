from datetime import datetime
from werkzeug.security import generate_password_hash


def seed_default_admin(db):
    """
    Create a default admin if none exists
    """
    if db.users.count_documents({"role": "admin"}) == 0:
        default_admin = {
            "name": "Admin",
            "email": "admin@buildwave.com",
            "password": generate_password_hash("Admin123!"),  # hash the password!
            "role": "admin",
            "createdAt": datetime.utcnow().isoformat(),
            "updatedAt": datetime.utcnow().isoformat(),
        }
        db.users.insert_one(default_admin)
        print("[INFO] Default admin created: admin@buildwave.com / Admin123!")
    else:
        print("[INFO] Admin user already exists")

