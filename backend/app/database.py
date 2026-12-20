import json
import logging
from datetime import datetime, timezone
from flask import Flask
from pymongo import ASCENDING, MongoClient
from pymongo.database import Database

logger = logging.getLogger("bookmyspot.db")

_mongo_client: MongoClient | None = None
_db: Database | None = None


def init_db(app: Flask) -> None:
    global _mongo_client, _db
    mongo_uri = app.config["MONGO_URI"]
    db_name = app.config["MONGO_DB"]

    _mongo_client = MongoClient(mongo_uri, serverSelectionTimeoutMS=3000)
    _db = _mongo_client[db_name]

    try:
        ensure_indexes(_db)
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


def seed_initial_data(app: Flask) -> None:
    if _db is None:
        return
    try:
        if _db.rooms.count_documents({}) > 0:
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
        _db.rooms.insert_many(sample_rooms)
        logger.info(json.dumps({"event": "seed_rooms_created", "count": len(sample_rooms)}))
    except Exception as exc:
        logger.warning(json.dumps({"event": "seed_skipped", "reason": str(exc)}))
