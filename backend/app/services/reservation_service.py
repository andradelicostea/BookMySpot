from datetime import datetime, timezone
from bson import ObjectId
from pymongo.errors import DuplicateKeyError
from ..database import get_db
from ..metrics.prometheus_metrics import (
    RESERVATIONS_CANCELLED_TOTAL,
    RESERVATIONS_CREATED_TOTAL,
    RESERVATIONS_FAILED_TOTAL,
    RESERVATION_CONFLICTS_TOTAL,
)
from ..utils.validators import compute_end_time


class ConflictError(Exception):
    """Ridicata cand intervalul orar este deja rezervat."""


def serialize_reservation(doc: dict, room_map: dict | None = None, user_map: dict | None = None) -> dict:
    rid = str(doc["room_id"])
    uid = str(doc["user_id"])
    room = (room_map or {}).get(rid, {})
    user = (user_map or {}).get(uid, {})
    return {
        "id": str(doc["_id"]),
        "room_id": rid,
        "room_name": room.get("name", "Sală ștearsă"),
        "room_location": room.get("location", ""),
        "price_per_hour": float(room.get("price_per_hour", 0)),
        "user_id": uid,
        "user_name": user.get("name", doc.get("user_name", "")),
        "user_email": user.get("email", doc.get("user_email", "")),
        "date": doc["date"],
        "start_time": doc["start_time"],
        "end_time": doc["end_time"],
        "status": doc["status"],
        "created_at": doc.get("created_at"),
    }


def get_or_create_user(name: str, email: str) -> dict:
    db = get_db()
    email_norm = email.strip().lower()
    existing = db.users.find_one({"email": email_norm})
    if existing:
        return existing

    doc = {
        "name": name.strip() or email_norm.split("@")[0],
        "email": email_norm,
        "role": "user",
        "created_at": datetime.now(timezone.utc).isoformat(),
    }
    try:
        res = db.users.insert_one(doc)
        doc["_id"] = res.inserted_id
        return doc
    except DuplicateKeyError:
        return db.users.find_one({"email": email_norm})


def get_availability(room_id: ObjectId, date_str: str, allowed_hours: list[str]) -> list[dict]:
    db = get_db()
    booked_docs = db.reservations.find(
        {"room_id": room_id, "date": date_str, "status": "confirmed"},
        {"start_time": 1},
    )
    booked_hours = {d["start_time"] for d in booked_docs}
    return [
        {
            "start_time": hour,
            "end_time": compute_end_time(hour),
            "available": hour not in booked_hours,
        }
        for hour in allowed_hours
    ]


def create_reservation(room_id: ObjectId, date_str: str, start_time: str, user_name: str, user_email: str) -> dict:
    db = get_db()
    room = db.rooms.find_one({"_id": room_id, "is_active": True})
    if not room:
        RESERVATIONS_FAILED_TOTAL.labels(reason="room_not_found").inc()
        raise ValueError("Sala selectata nu exista sau este inactiva.")

    user = get_or_create_user(user_name, user_email)
    doc = {
        "user_id": user["_id"],
        "user_name": user["name"],
        "user_email": user["email"],
        "room_id": room_id,
        "date": date_str,
        "start_time": start_time,
        "end_time": compute_end_time(start_time),
        "status": "confirmed",
        "created_at": datetime.now(timezone.utc).isoformat(),
    }

    try:
        res = db.reservations.insert_one(doc)
        doc["_id"] = res.inserted_id
        RESERVATIONS_CREATED_TOTAL.inc()
    except DuplicateKeyError as exc:
        RESERVATION_CONFLICTS_TOTAL.inc()
        raise ConflictError("Intervalul orar este deja rezervat.") from exc

    return serialize_reservation(doc, {str(room["_id"]): room}, {str(user["_id"]): user})


def list_reservations(email: str | None = None, room_id: ObjectId | None = None, date_str: str | None = None) -> list[dict]:
    db = get_db()
    query: dict = {}
    if email:
        query["user_email"] = email.strip().lower()
    if room_id:
        query["room_id"] = room_id
    if date_str:
        query["date"] = date_str

    docs = list(db.reservations.find(query).sort([("date", -1), ("start_time", 1)]))
    room_map = {str(r["_id"]): r for r in db.rooms.find()}
    user_map = {str(u["_id"]): u for u in db.users.find()}
    return [serialize_reservation(d, room_map, user_map) for d in docs]


def get_reservation_by_id(res_id: ObjectId) -> dict | None:
    db = get_db()
    doc = db.reservations.find_one({"_id": res_id})
    if not doc:
        return None
    room = db.rooms.find_one({"_id": doc["room_id"]})
    user = db.users.find_one({"_id": doc["user_id"]})
    return serialize_reservation(
        doc,
        {str(room["_id"]): room} if room else {},
        {str(user["_id"]): user} if user else {},
    )


def cancel_reservation(res_id: ObjectId) -> dict | None:
    db = get_db()
    result = db.reservations.update_one(
        {"_id": res_id, "status": "confirmed"},
        {"$set": {"status": "cancelled"}},
    )
    if result.matched_count == 0:
        return get_reservation_by_id(res_id)
    RESERVATIONS_CANCELLED_TOTAL.inc()
    return get_reservation_by_id(res_id)


def update_reservation_status(res_id: ObjectId, new_status: str) -> dict | None:
    if new_status not in ("confirmed", "cancelled", "completed"):
        raise ValueError("Status invalid. Valori permise: confirmed, cancelled, completed.")
    db = get_db()
    try:
        result = db.reservations.update_one(
            {"_id": res_id},
            {"$set": {"status": new_status}},
        )
    except DuplicateKeyError as exc:
        RESERVATION_CONFLICTS_TOTAL.inc()
        raise ConflictError("Exista deja o alta rezervare confirmata pentru acest interval.") from exc
    if result.matched_count == 0:
        return None
    return get_reservation_by_id(res_id)
