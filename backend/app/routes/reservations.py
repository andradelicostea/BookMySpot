from flask import Blueprint, current_app, jsonify, request
from ..metrics.prometheus_metrics import RESERVATIONS_FAILED_TOTAL
from ..services import reservation_service
from ..services.reservation_service import ConflictError
from ..utils.validators import (
    parse_object_id,
    validate_date,
    validate_email,
    validate_hour_slot,
)

reservations_bp = Blueprint("reservations", __name__)


@reservations_bp.route("/reservations", methods=["POST"])
def create_reservation():
    data = request.get_json(silent=True) or {}
    room_oid = parse_object_id(data.get("room_id", ""))
    date_str = data.get("date", "")
    start_time = data.get("start_time", "")
    user_name = data.get("user_name", "")
    user_email = data.get("user_email", "")

    if not room_oid:
        RESERVATIONS_FAILED_TOTAL.labels(reason="invalid_room_id").inc()
        return jsonify({"error": "Campul 'room_id' este invalid."}), 400
    if not validate_date(date_str):
        RESERVATIONS_FAILED_TOTAL.labels(reason="invalid_date").inc()
        return jsonify({"error": "Data trebuie sa fie in format YYYY-MM-DD."}), 400
    if not validate_hour_slot(start_time, current_app.config["AVAILABLE_HOURS"]):
        RESERVATIONS_FAILED_TOTAL.labels(reason="invalid_slot").inc()
        return jsonify({"error": "Interval orar invalid."}), 400
    if not validate_email(user_email):
        RESERVATIONS_FAILED_TOTAL.labels(reason="invalid_email").inc()
        return jsonify({"error": "Adresa de email este invalida."}), 400

    try:
        reservation = reservation_service.create_reservation(
            room_oid, date_str, start_time, user_name, user_email
        )
        return jsonify(reservation), 201
    except ConflictError as exc:
        return jsonify({"error": str(exc), "code": "SLOT_CONFLICT"}), 409
    except ValueError as exc:
        return jsonify({"error": str(exc)}), 404


@reservations_bp.route("/reservations", methods=["GET"])
def list_reservations():
    email = request.args.get("email")
    date_str = request.args.get("date")
    room_id_raw = request.args.get("room_id")
    room_oid = parse_object_id(room_id_raw) if room_id_raw else None
    items = reservation_service.list_reservations(email=email, room_id=room_oid, date_str=date_str)
    return jsonify({"reservations": items, "count": len(items)}), 200


@reservations_bp.route("/reservations/<res_id>", methods=["GET"])
def get_reservation(res_id: str):
    oid = parse_object_id(res_id)
    if not oid:
        return jsonify({"error": "ID rezervare invalid."}), 400
    item = reservation_service.get_reservation_by_id(oid)
    if not item:
        return jsonify({"error": "Rezervarea nu a fost gasita."}), 404
    return jsonify(item), 200


@reservations_bp.route("/reservations/<res_id>/cancel", methods=["PATCH"])
def cancel_reservation(res_id: str):
    oid = parse_object_id(res_id)
    if not oid:
        return jsonify({"error": "ID rezervare invalid."}), 400
    item = reservation_service.cancel_reservation(oid)
    if not item:
        return jsonify({"error": "Rezervarea nu a fost gasita."}), 404
    return jsonify(item), 200
