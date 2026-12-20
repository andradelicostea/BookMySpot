from app import create_app
from app.utils.validators import validate_room_payload


def test_validate_room_payload_ok():
    ok, err = validate_room_payload({
        "name": "Sala Test",
        "location": "Bucuresti",
        "capacity": 12,
        "price_per_hour": 60,
    })
    assert ok is True
    assert err is None


def test_validate_room_payload_missing_name():
    ok, err = validate_room_payload({"location": "Cluj", "capacity": 10})
    assert ok is False
    assert "name" in err


def test_add_room_requires_admin():
    app = create_app({"TESTING": True, "ADMIN_TOKEN": "secret-test"})
    client = app.test_client()
    resp = client.post("/api/rooms", json={"name": "X", "location": "Y", "capacity": 5})
    assert resp.status_code == 403
