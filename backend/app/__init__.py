import json
import logging
import os
import random
import sys
import time
from flask import Flask, g, jsonify, request
from flask_cors import CORS

from .config import Config
from .database import init_db, seed_initial_data
from .metrics.prometheus_metrics import (
    HTTP_REQUEST_DURATION,
    HTTP_REQUESTS_TOTAL,
    ACTIVE_REQUESTS,
    metrics_response,
)
from .routes.admin import admin_bp
from .routes.health import health_bp
from .routes.reservations import reservations_bp
from .routes.rooms import rooms_bp
from .routes.users import users_bp


def configure_logging() -> None:
    level = os.getenv("LOG_LEVEL", "INFO").upper()
    handler = logging.StreamHandler(sys.stdout)
    handler.setFormatter(logging.Formatter("%(message)s"))
    root = logging.getLogger()
    root.handlers.clear()
    root.addHandler(handler)
    root.setLevel(level)


def create_app(test_config: dict | None = None) -> Flask:
    configure_logging()
    logger = logging.getLogger("bookmyspot")

    app = Flask(__name__)
    app.config.from_object(Config)
    if test_config:
        app.config.update(test_config)

    allowed_origins = app.config.get("CORS_ORIGINS", "*")
    CORS(app, resources={r"/api/*": {"origins": allowed_origins}})

    if not app.config.get("TESTING"):
        init_db(app)
        seed_initial_data(app)

    @app.before_request
    def before_request_hook():
        g.start_time = time.perf_counter()
        if request.path != "/metrics":
            ACTIVE_REQUESTS.inc()

        # Scenariu controlat de defect (latenta artificiala sau rata de erori)
        # Se aplica doar endpoint-urilor API, astfel incat probele /health si /metrics raman functionale
        if request.path.startswith("/api/"):
            fault_enabled = str(app.config.get("FAULT_INJECTION", "false")).lower() == "true"
            if fault_enabled:
                fault_mode = app.config.get("FAULT_MODE", "latency")
                delay = float(app.config.get("FAULT_DELAY_SECONDS", 2.0))
                error_rate = float(app.config.get("FAULT_ERROR_RATE", 0.0))

                if fault_mode in ("latency", "both") and delay > 0:
                    logger.warning(json.dumps({
                        "event": "fault_injection_latency",
                        "path": request.path,
                        "delay_seconds": delay,
                    }))
                    time.sleep(delay)

                if fault_mode in ("errors", "both") and error_rate > 0:
                    if random.random() < error_rate:
                        logger.error(json.dumps({
                            "event": "fault_injection_error",
                            "path": request.path,
                            "error_rate": error_rate,
                        }))
                        return jsonify({
                            "error": "Eroare injectata controlat (scenariu de incident)",
                            "fault_injection": True,
                        }), 500

    @app.after_request
    def after_request_hook(response):
        endpoint = request.url_rule.rule if request.url_rule else request.path
        duration = time.perf_counter() - getattr(g, "start_time", time.perf_counter())

        if request.path != "/metrics":
            ACTIVE_REQUESTS.dec()
            HTTP_REQUESTS_TOTAL.labels(
                method=request.method,
                endpoint=endpoint,
                status=str(response.status_code),
            ).inc()
            HTTP_REQUEST_DURATION.labels(
                method=request.method,
                endpoint=endpoint,
            ).observe(duration)

            logger.info(json.dumps({
                "event": "http_request",
                "method": request.method,
                "path": request.path,
                "endpoint": endpoint,
                "status": response.status_code,
                "duration_ms": round(duration * 1000, 2),
                "version": app.config.get("APP_VERSION", "1.0.0"),
            }))

        response.headers["X-App-Version"] = app.config.get("APP_VERSION", "1.0.0")
        return response

    @app.route("/metrics", methods=["GET"])
    def prometheus_metrics():
        return metrics_response()

    @app.route("/", methods=["GET"])
    def index():
        return jsonify({
            "service": "bookmyspot-backend",
            "version": app.config.get("APP_VERSION", "1.0.0"),
            "status": "running",
        })

    app.register_blueprint(health_bp)
    app.register_blueprint(rooms_bp, url_prefix="/api")
    app.register_blueprint(reservations_bp, url_prefix="/api")
    app.register_blueprint(users_bp, url_prefix="/api")
    app.register_blueprint(admin_bp, url_prefix="/api/admin")

    @app.errorhandler(404)
    def not_found(_err):
        return jsonify({"error": "Resursa nu a fost gasita"}), 404

    @app.errorhandler(500)
    def internal_error(err):
        logger.exception(json.dumps({"event": "unhandled_exception", "detail": str(err)}))
        return jsonify({"error": "Eroare interna de server"}), 500

    return app
