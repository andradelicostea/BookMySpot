"""
Generator de trafic Locust pentru BookMySpot (demonstrare HPA si evaluare SLI/SLO).
Rulare:
  locust -f scripts/load-test.py --host http://localhost:30080 --users 25 --spawn-rate 5 --run-time 3m --headless
"""
import random
from datetime import datetime, timedelta
from locust import HttpUser, between, task

HOURS = ["08:00", "09:00", "10:00", "11:00", "12:00", "13:00", "14:00", "15:00", "16:00", "17:00", "18:00", "19:00"]


class BookMySpotUser(HttpUser):
    wait_time = between(0.2, 0.8)
    room_ids = []

    def on_start(self):
        resp = self.client.get("/api/rooms", name="/api/rooms [init]")
        if resp.status_code == 200:
            data = resp.json()
            self.room_ids = [r["id"] for r in data.get("rooms", [])]

    @task(5)
    def browse_rooms(self):
        self.client.get("/api/rooms", name="/api/rooms")

    @task(3)
    def check_availability(self):
        if not self.room_ids:
            return
        room_id = random.choice(self.room_ids)
        date_str = (datetime.utcnow() + timedelta(days=random.randint(1, 30))).strftime("%Y-%m-%d")
        self.client.get(
            f"/api/availability?room_id={room_id}&date={date_str}",
            name="/api/availability",
        )

    @task(1)
    def create_reservation(self):
        if not self.room_ids:
            return
        room_id = random.choice(self.room_ids)
        # Folosim un interval larg de zile viitoare pentru a evita conflicte artificiale excesive
        date_str = (datetime.utcnow() + timedelta(days=random.randint(10, 365))).strftime("%Y-%m-%d")
        payload = {
            "room_id": room_id,
            "date": date_str,
            "start_time": random.choice(HOURS),
            "user_name": f"LoadTest {random.randint(1, 999)}",
            "user_email": f"load{random.randint(1, 5000)}@test.local",
        }
        with self.client.post("/api/reservations", json=payload, name="/api/reservations [POST]", catch_response=True) as resp:
            # 409 Conflict este un rezultat functional valid, nu eroare tehnica
            if resp.status_code in (201, 409):
                resp.success()
            else:
                resp.failure(f"Unexpected status: {resp.status_code}")

    @task(1)
    def list_reservations(self):
        self.client.get("/api/reservations", name="/api/reservations [GET]")
