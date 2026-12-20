from datetime import datetime, timezone
from bson import ObjectId
from ..database import get_db


def serialize_room(doc: dict) -> dict:
    return {
        "id": str(doc["_id"]),
        "name": doc.get("name", ""),
        "description": doc.get("description", ""),
        "location": doc.get("location", ""),
        "capacity": int(doc.get("capacity", 0)),
        "price_per_hour": float(doc.get("price_per_hour", 0)),
        "is_active": bool(doc.get("is_active", True)),
        "created_at": doc.get("created_at"),
    }


def list_rooms(include_inactive: bool = False) -> list[dict]:
    query = {} if include_inactive else {"is_active": True}
    cursor = get_db().rooms.find(query).sort("name", 1)
    return [serialize_room(doc) for doc in cursor]


def get_room_by_id(room_id: ObjectId) -> dict | None:
    doc = get_db().rooms.find_one({"_id": room_id})
    return serialize_room(doc) if doc else None


def create_room(data: dict) -> dict:
    now = datetime.now(timezone.utc).isoformat()
    doc = {
        "name": data["name"].strip(),
        "description": data.get("description", "").strip(),
        "location": data["location"].strip(),
        "capacity": int(data["capacity"]),
        "price_per_hour": float(data.get("price_per_hour", 0)),
        "is_active": bool(data.get("is_active", True)),
        "created_at": now,
    }
    res = get_db().rooms.insert_one(doc)
    doc["_id"] = res.inserted_id
    return serialize_room(doc)


def update_room(room_id: ObjectId, data: dict) -> dict | None:
    updates = {}
    for field in ("name", "description", "location"):
        if field in data:
            updates[field] = str(data[field]).strip()
    if "capacity" in data:
        updates["capacity"] = int(data["capacity"])
    if "price_per_hour" in data:
        updates["price_per_hour"] = float(data["price_per_hour"])
    if "is_active" in data:
        updates["is_active"] = bool(data["is_active"])

    if not updates:
        return get_room_by_id(room_id)

    db = get_db()
    result = db.rooms.update_one({"_id": room_id}, {"$set": updates})
    if result.matched_count == 0:
        return None
    return get_room_by_id(room_id)


def deactivate_room(room_id: ObjectId) -> bool:
    result = get_db().rooms.update_one({"_id": room_id}, {"$set": {"is_active": False}})
    return result.matched_count > 0
