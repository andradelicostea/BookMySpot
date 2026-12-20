from flask import Blueprint, current_app, jsonify, request
from ..database import get_db
from ..services import reservation_service
from ..services.reservation_service import ConflictError
from ..utils.validators import parse_object_id

admin_bp = Blueprint("admin", __name__)


def _require_admin():
    expected = current_app.config.get("ADMIN_TOKEN", "demo-admin-token")
    if request.headers.get("X-User-Role") != "admin" or request.headers.get("X-Admin-Token") != expected:
        return jsonify({"error": "Acces interzis. Rol de administrator necesar."}), 403
    return None


@admin_bp.route("/stats", methods=["GET"])
def stats():
    denied = _require_admin()
    if denied:
        return denied

    db = get_db()
    total_rooms = db.rooms.count_documents({})
    active_rooms = db.rooms.count_documents({"is_active": True})
    confirmed = db.reservations.count_documents({"status": "confirmed"})
    cancelled = db.reservations.count_documents({"status": "cancelled"})
    completed = db.reservations.count_documents({"status": "completed"})

    return jsonify({
        "rooms": {"total": total_rooms, "active": active_rooms},
        "reservations": {
            "total": confirmed + cancelled + completed,
            "confirmed": confirmed,
            "cancelled": cancelled,
            "completed": completed,
        },
        "fault_injection": {
            "enabled": str(current_app.config.get("FAULT_INJECTION", "false")).lower() == "true",
            "mode": current_app.config.get("FAULT_MODE", "latency"),
            "delay_seconds": current_app.config.get("FAULT_DELAY_SECONDS", 2.0),
        },
    }), 200


@admin_bp.route("/reservations/<res_id>/status", methods=["PATCH"])
def change_status(res_id: str):
    denied = _require_admin()
    if denied:
        return denied

    oid = parse_object_id(res_id)
    if not oid:
        return jsonify({"error": "ID rezervare invalid."}), 400
    data = request.get_json(silent=True) or {}
    new_status = data.get("status", "")
    try:
        updated = reservation_service.update_reservation_status(oid, new_status)
    except ValueError as exc:
        return jsonify({"error": str(exc)}), 400
    except ConflictError as exc:
        return jsonify({"error": str(exc)}), 409

    if not updated:
        return jsonify({"error": "Rezervarea nu a fost gasita."}), 404
    return jsonify(updated), 200
