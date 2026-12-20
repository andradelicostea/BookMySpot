import re
from datetime import datetime
from bson import ObjectId
from bson.errors import InvalidId

EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")
DATE_RE = re.compile(r"^\d{4}-\d{2}-\d{2}$")
TIME_RE = re.compile(r"^\d{2}:00$")


def parse_object_id(value: str) -> ObjectId | None:
    try:
        return ObjectId(value)
    except (InvalidId, TypeError):
        return None


def validate_date(date_str: str) -> bool:
    if not date_str or not DATE_RE.match(date_str):
        return False
    try:
        datetime.strptime(date_str, "%Y-%m-%d")
        return True
    except ValueError:
        return False


def validate_hour_slot(start_time: str, allowed_hours: list[str]) -> bool:
    return bool(start_time and TIME_RE.match(start_time) and start_time in allowed_hours)


def compute_end_time(start_time: str) -> str:
    hour = int(start_time.split(":")[0])
    return f"{hour + 1:02d}:00"


def validate_email(email: str) -> bool:
    return bool(email and EMAIL_RE.match(email.strip()))


def validate_room_payload(data: dict, partial: bool = False) -> tuple[bool, str | None]:
    if not isinstance(data, dict):
        return False, "Payload JSON invalid."

    required = ["name", "location", "capacity"]
    if not partial:
        for field in required:
            if field not in data or str(data[field]).strip() == "":
                return False, f"Campul '{field}' este obligatoriu."

    if "capacity" in data:
        try:
            cap = int(data["capacity"])
            if cap < 1 or cap > 500:
                return False, "Capacitatea trebuie sa fie intre 1 si 500 persoane."
        except (ValueError, TypeError):
            return False, "Capacitatea trebuie sa fie un numar intreg."

    if "price_per_hour" in data:
        try:
            price = float(data["price_per_hour"])
            if price < 0 or price > 10000:
                return False, "Pretul pe ora trebuie sa fie pozitiv."
        except (ValueError, TypeError):
            return False, "Pretul pe ora trebuie sa fie numeric."

    return True, None
