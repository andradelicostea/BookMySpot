# Documentație API REST — BookMySpot

| Metodă | Endpoint | Rol | Descriere |
| :--- | :--- | :--- | :--- |
| GET | `/api/rooms` | Public | Listează sălile active (`?include_inactive=true` pentru toate) |
| GET | `/api/rooms/<id>` | Public | Detaliile unei săli |
| POST | `/api/rooms` | Admin | Adaugă o sală nouă |
| PUT | `/api/rooms/<id>` | Admin | Modifică detaliile unei săli |
| DELETE | `/api/rooms/<id>` | Admin | Dezactivează o sală (`is_active: false`) |
| GET | `/api/availability?room_id=&date=` | Public | Intervale fixe de 1h (08:00–20:00) și disponibilitatea lor |
| POST | `/api/reservations` | Public | Creează o rezervare (201 sau 409 Conflict) |
| GET | `/api/reservations` | Public | Listează rezervările (filtrare opțională `?email=`, `?date=`) |
| GET | `/api/reservations/<id>` | Public | Detaliile unei rezervări |
| PATCH | `/api/reservations/<id>/cancel` | Public | Anulează o rezervare confirmată |
| GET | `/api/admin/stats` | Admin | Statistici săli, rezervări și stare Fault Injection |
| PATCH | `/api/admin/reservations/<id>/status` | Admin | Actualizează statusul (`confirmed` / `cancelled` / `completed`) |
| GET | `/health/live` | Intern | Liveness probe |
| GET | `/health/ready` | Intern | Readiness probe (ping real MongoDB) |
| GET | `/metrics` | Intern | Metrici Prometheus |

Pentru endpoint-urile **Admin** sunt necesare antetele:
- `X-User-Role: admin`
- `X-Admin-Token: <ADMIN_TOKEN>`
