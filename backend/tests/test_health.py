from app import create_app


def test_health_live():
    app = create_app({"TESTING": True, "APP_VERSION": "1.0.0"})
    client = app.test_client()
    resp = client.get("/health/live")
    assert resp.status_code == 200
    assert resp.get_json()["status"] == "alive"


def test_health_ready_testing():
    app = create_app({"TESTING": True})
    client = app.test_client()
    resp = client.get("/health/ready")
    assert resp.status_code == 200
    assert resp.get_json()["status"] == "ready"


def test_metrics_endpoint_exposed():
    app = create_app({"TESTING": True})
    client = app.test_client()
    client.get("/health/live")
    resp = client.get("/metrics")
    assert resp.status_code == 200
    body = resp.data.decode("utf-8")
    assert "bookmyspot_http_requests_total" in body
    assert "bookmyspot_http_request_duration_seconds" in body
    assert "bookmyspot_reservations_created_total" in body
