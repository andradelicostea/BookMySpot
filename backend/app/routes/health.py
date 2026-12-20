from flask import Blueprint, current_app, jsonify
from ..database import bootstrap_if_needed, get_client

health_bp = Blueprint("health", __name__)


@health_bp.route("/health/live", methods=["GET"])
def liveness():
    return jsonify({
        "status": "alive",
        "version": current_app.config.get("APP_VERSION", "1.0.0"),
    }), 200


@health_bp.route("/health/ready", methods=["GET"])
def readiness():
    if current_app.config.get("TESTING"):
        return jsonify({"status": "ready", "database": "mocked"}), 200

    try:
        client = get_client()
        client.admin.command("ping")
        bootstrap_if_needed()
        return jsonify({
            "status": "ready",
            "database": "connected",
            "version": current_app.config.get("APP_VERSION", "1.0.0"),
        }), 200
    except Exception as exc:
        return jsonify({
            "status": "not_ready",
            "database": "disconnected",
            "detail": str(exc),
        }), 503
