from flask import Blueprint, jsonify, request
from ..database import get_db
from ..services.reservation_service import get_or_create_user
from ..utils.validators import validate_email

users_bp = Blueprint("users", __name__)


@users_bp.route("/users", methods=["GET"])
def list_users():
    docs = get_db().users.find().sort("created_at", -1)
    users = [
        {
            "id": str(d["_id"]),
            "name": d.get("name", ""),
            "email": d.get("email", ""),
            "role": d.get("role", "user"),
            "created_at": d.get("created_at"),
        }
        for d in docs
    ]
    return jsonify({"users": users, "count": len(users)}), 200


@users_bp.route("/users", methods=["POST"])
def upsert_user():
    data = request.get_json(silent=True) or {}
    email = data.get("email", "")
    name = data.get("name", "")
    if not validate_email(email):
        return jsonify({"error": "Email invalid."}), 400
    doc = get_or_create_user(name, email)
    return jsonify({
        "id": str(doc["_id"]),
        "name": doc["name"],
        "email": doc["email"],
        "role": doc["role"],
        "created_at": doc["created_at"],
    }), 200
