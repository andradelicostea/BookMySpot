from app import create_app
from app.utils.validators import compute_end_time, validate_date, validate_email


def test_validators():
    assert validate_date("2026-12-20") is True
    assert validate_date("20-12-2026") is False
    assert compute_end_time("10:00") == "11:00"
    assert validate_email("student@upb.ro") is True
    assert validate_email("invalid-email") is False


def test_create_reservation_rejects_invalid_date():
    app = create_app({"TESTING": True})
    client = app.test_client()
    resp = client.post("/api/reservations", json={
        "room_id": "507f1f77bcf86cd799439011",
        "date": "2026-99-99",
        "start_time": "10:00",
        "user_name": "Ana",
        "user_email": "ana@example.com",
    })
    assert resp.status_code == 400
