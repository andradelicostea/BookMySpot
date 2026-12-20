import os
from urllib.parse import quote_plus


def build_mongo_uri() -> str:
    explicit_uri = os.getenv("MONGO_URI")
    if explicit_uri:
        return explicit_uri

    host = os.getenv("MONGO_HOST", "localhost")
    port = os.getenv("MONGO_PORT", "27017")
    db_name = os.getenv("MONGO_DB", "bookmyspot")
    username = os.getenv("MONGO_USERNAME", "")
    password = os.getenv("MONGO_PASSWORD", "")
    auth_source = os.getenv("MONGO_AUTH_SOURCE", "admin")

    if username and password:
        user_esc = quote_plus(username)
        pass_esc = quote_plus(password)
        return f"mongodb://{user_esc}:{pass_esc}@{host}:{port}/{db_name}?authSource={auth_source}"

    return f"mongodb://{host}:{port}/{db_name}"


class Config:
    APP_VERSION = os.getenv("APP_VERSION", "1.0.0")
    MONGO_URI = build_mongo_uri()
    MONGO_DB = os.getenv("MONGO_DB", "bookmyspot")
    CORS_ORIGINS = os.getenv("CORS_ORIGINS", "*")
    ADMIN_TOKEN = os.getenv("ADMIN_TOKEN", "demo-admin-token")

    # Fault injection (controlat prin values-incident.yaml)
    FAULT_INJECTION = os.getenv("FAULT_INJECTION", "false")
    FAULT_MODE = os.getenv("FAULT_MODE", "latency")  # latency | errors | both
    FAULT_DELAY_SECONDS = float(os.getenv("FAULT_DELAY_SECONDS", "2.0"))
    FAULT_ERROR_RATE = float(os.getenv("FAULT_ERROR_RATE", "0.0"))

    # Intervale orare fixe suportate (1 ora)
    AVAILABLE_HOURS = [
        "08:00", "09:00", "10:00", "11:00", "12:00", "13:00",
        "14:00", "15:00", "16:00", "17:00", "18:00", "19:00",
    ]
