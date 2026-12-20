import json
import logging
import threading
from datetime import datetime, timezone
from flask import Flask
from pymongo import ASCENDING, MongoClient
from pymongo.database import Database

logger = logging.getLogger("bookmyspot.db")

_mongo_client: MongoClient | None = None
_db: Database | None = None
_bootstrapped = False
_bootstrap_lock = threading.Lock()


def init_db(app: Flask) -> None:
    global _mongo_client, _db, _bootstrapped
    mongo_uri = app.config["MONGO_URI"]
    db_name = app.config["MONGO_DB"]

    _mongo_client = MongoClient(mongo_uri, serverSelectionTimeoutMS=3000)
    _db = _mongo_client[db_name]
    _bootstrapped = False

    try:
        bootstrap_if_needed()
        logger.info(json.dumps({"event": "mongo_indexes_ready", "db": db_name}))
    except Exception as exc:
        logger.warning(json.dumps({
            "event": "mongo_init_deferred",
            "reason": str(exc),
        }))


def get_db() -> Database:
    if _db is None:
        raise RuntimeError("Conexiunea MongoDB nu a fost initializata.")
    return _db


def get_client() -> MongoClient:
    if _mongo_client is None:
        raise RuntimeError("Clientul MongoDB nu a fost initializat.")
    return _mongo_client


def ensure_indexes(db: Database) -> None:
    # 1. Index unic pe email utilizator
    db.users.create_index([("email", ASCENDING)], unique=True, name="idx_users_email_unique")

    # 2. Index pe istoricul rezervarilor unui utilizator
    db.reservations.create_index([("user_id", ASCENDING)], name="idx_reservations_user")

    # 3. Index compus pentru verificarea rapida a disponibilitatii
    db.reservations.create_index(
        [("room_id", ASCENDING), ("date", ASCENDING)],
        name="idx_reservations_room_date",
    )

    # 4. Index UNIC compus aplicat DOAR rezervarilor active (status == "confirmed")
    # Previne dubla rezervare chiar daca doua cereri ajung simultan la backend
    db.reservations.create_index(
        [("room_id", ASCENDING), ("date", ASCENDING), ("start_time", ASCENDING)],
        unique=True,
        partialFilterExpression={"status": "confirmed"},
        name="uniq_active_room_slot",
    )


def bootstrap_if_needed() -> None:
    """Ruleaza o singura data indexurile si seed-ul imediat ce MongoDB devine accesibil."""
    global _bootstrapped
    if _bootstrapped or _db is None:
        return
    with _bootstrap_lock:
        if _bootstrapped or _db is None:
            return
        ensure_indexes(_db)
        _seed_rooms(_db)
        _bootstrapped = True


def _seed_rooms(db: Database) -> None:
    if db.rooms.count_documents({}) > 0:
        return

    now = datetime.now(timezone.utc).isoformat()
    sample_rooms = [
        {
            "name": "Sala de conferințe A",
            "description": "Sală luminoasă cu masă de stejar, ecran 75 inch și videoconferință 4K.",
            "location": "București · Pipera",
            "capacity": 16,
            "price_per_hour": 120,
            "is_active": True,
            "created_at": now,
        },
        {
            "name": "Hub de studiu Liniștit",
            "description": "Spațiu izolat fonic cu birouri de mesteacăn și iluminat ergonomic pentru focus.",
            "location": "București · Regie",
            "capacity": 8,
            "price_per_hour": 45,
            "is_active": True,
            "created_at": now,
        },
        {
            "name": "Boardroom Central",
            "description": "Sală executivă pentru ședințe de echipă, cu perete de sticlă mată și sistem audio.",
            "location": "Cluj-Napoca · Centru",
            "capacity": 12,
            "price_per_hour": 140,
            "is_active": True,
            "created_at": now,
        },
        {
            "name": "Studio Workshop Lab",
            "description": "Configurație modulară cu tablă panoramică din sticlă, ideală pentru brainstorming.",
            "location": "Iași · Palas",
            "capacity": 20,
            "price_per_hour": 95,
            "is_active": True,
            "created_at": now,
        },
    ]
    for room in sample_rooms:
        # Upsert pe nume ca doua pod-uri backend pornite simultan sa nu dubleze salile
        db.rooms.update_one({"name": room["name"]}, {"$setOnInsert": room}, upsert=True)
    logger.info(json.dumps({"event": "seed_rooms_ready", "count": len(sample_rooms)}))


def seed_initial_data(app: Flask) -> None:
    if _db is None:
        return
    try:
        bootstrap_if_needed()
    except Exception as exc:
        logger.warning(json.dumps({"event": "seed_skipped", "reason": str(exc)}))
