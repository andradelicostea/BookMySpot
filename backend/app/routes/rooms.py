from flask import Blueprint, current_app, jsonify, request
from ..services import reservation_service, room_service
from ..utils.validators import parse_object_id, validate_date, validate_room_payload

rooms_bp = Blueprint("rooms", __name__)


def _is_admin() -> bool:
    expected = current_app.config.get("ADMIN_TOKEN", "demo-admin-token")
    role = request.headers.get("X-User-Role", "")
    token = request.headers.get("X-Admin-Token", "")
    return role == "admin" and token == expected


@rooms_bp.route("/rooms", methods=["GET"])
def get_rooms():
    include_inactive = request.args.get("include_inactive", "false").lower() == "true"
    rooms = room_service.list_rooms(include_inactive=include_inactive)
    return jsonify({"rooms": rooms, "count": len(rooms)}), 200


@rooms_bp.route("/rooms/<room_id>", methods=["GET"])
def get_room(room_id: str):
    oid = parse_object_id(room_id)
    if not oid:
        return jsonify({"error": "ID sala invalid."}), 400
    room = room_service.get_room_by_id(oid)
    if not room:
        return jsonify({"error": "Sala nu a fost gasita."}), 404
    return jsonify(room), 200


@rooms_bp.route("/rooms", methods=["POST"])
def add_room():
    if not _is_admin():
        return jsonify({"error": "Acces interzis. Rol de administrator necesar."}), 403
    data = request.get_json(silent=True) or {}
    valid, error = validate_room_payload(data, partial=False)
    if not valid:
        return jsonify({"error": error}), 400
    room = room_service.create_room(data)
    return jsonify(room), 201


@rooms_bp.route("/rooms/<room_id>", methods=["PUT"])
def edit_room(room_id: str):
    if not _is_admin():
        return jsonify({"error": "Acces interzis. Rol de administrator necesar."}), 403
    oid = parse_object_id(room_id)
    if not oid:
        return jsonify({"error": "ID sala invalid."}), 400
    data = request.get_json(silent=True) or {}
    valid, error = validate_room_payload(data, partial=True)
    if not valid:
        return jsonify({"error": error}), 400
    updated = room_service.update_room(oid, data)
    if not updated:
        return jsonify({"error": "Sala nu a fost gasita."}), 404
    return jsonify(updated), 200


@rooms_bp.route("/rooms/<room_id>", methods=["DELETE"])
def remove_room(room_id: str):
    if not _is_admin():
        return jsonify({"error": "Acces interzis. Rol de administrator necesar."}), 403
    oid = parse_object_id(room_id)
    if not oid:
        return jsonify({"error": "ID sala invalid."}), 400
    ok = room_service.deactivate_room(oid)
    if not ok:
        return jsonify({"error": "Sala nu a fost gasita."}), 404
    return jsonify({"message": "Sala a fost dezactivata."}), 200


@rooms_bp.route("/availability", methods=["GET"])
def availability():
    room_id = request.args.get("room_id", "")
    date_str = request.args.get("date", "")
    oid = parse_object_id(room_id)
    if not oid:
        return jsonify({"error": "Parametrul 'room_id' lipseste sau este invalid."}), 400
    if not validate_date(date_str):
        return jsonify({"error": "Parametrul 'date' trebuie sa fie in format YYYY-MM-DD."}), 400
    room = room_service.get_room_by_id(oid)
    if not room or not room["is_active"]:
        return jsonify({"error": "Sala nu exista sau este inactiva."}), 404

    slots = reservation_service.get_availability(
        oid, date_str, current_app.config["AVAILABLE_HOURS"]
    )
    return jsonify({
        "room_id": room_id,
        "room_name": room["name"],
        "date": date_str,
        "slots": slots,
    }), 200
