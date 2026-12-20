from flask import Response
from prometheus_client import (
    CONTENT_TYPE_LATEST,
    Counter,
    Gauge,
    Histogram,
    generate_latest,
)

# 1. Trafic HTTP total
HTTP_REQUESTS_TOTAL = Counter(
    "bookmyspot_http_requests_total",
    "Numarul total de cereri HTTP primite de BookMySpot Backend",
    ["method", "endpoint", "status"],
)

# 2. Latenta cererilor HTTP (histograma pentru calcul p50 / p95 / p99)
HTTP_REQUEST_DURATION = Histogram(
    "bookmyspot_http_request_duration_seconds",
    "Durata procesarii cererilor HTTP in secunde",
    ["method", "endpoint"],
    buckets=(0.01, 0.025, 0.05, 0.1, 0.25, 0.5, 1.0, 2.0, 3.0, 5.0),
)

# 3. Cereri aflate in procesare (saturatie)
ACTIVE_REQUESTS = Gauge(
    "bookmyspot_active_requests",
    "Numarul curent de cereri HTTP aflate in procesare",
)

# 4. Metrici de business pentru rezervari
RESERVATIONS_CREATED_TOTAL = Counter(
    "bookmyspot_reservations_created_total",
    "Numarul total de rezervari create cu succes",
)

RESERVATIONS_CANCELLED_TOTAL = Counter(
    "bookmyspot_reservations_cancelled_total",
    "Numarul total de rezervari anulate",
)

RESERVATIONS_FAILED_TOTAL = Counter(
    "bookmyspot_reservations_failed_total",
    "Numarul total de incercari de rezervare esuate din motive tehnice sau validare",
    ["reason"],
)

RESERVATION_CONFLICTS_TOTAL = Counter(
    "bookmyspot_reservation_conflicts_total",
    "Numarul de conflicte (409) cand un interval era deja rezervat",
)


def metrics_response() -> Response:
    return Response(generate_latest(), mimetype=CONTENT_TYPE_LATEST)
