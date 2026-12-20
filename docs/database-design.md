# Design bază de date MongoDB

## Colecții
1. `users`: `{ _id, name, email, role, created_at }`
2. `rooms`: `{ _id, name, description, location, capacity, price_per_hour, is_active, created_at }`
3. `reservations`: `{ _id, user_id, user_name, user_email, room_id, date, start_time, end_time, status, created_at }`

## Indexuri
- `idx_users_email_unique` pe `users.email` (unic)
- `idx_reservations_user` pe `reservations.user_id`
- `idx_reservations_room_date` pe `(room_id, date)`
- `uniq_active_room_slot` pe `(room_id, date, start_time)` cu `unique: true` și `partialFilterExpression: { status: "confirmed" }`

Ultimul index garantează la nivel de bază de date că două cereri concurente pentru aceeași sală, dată și oră nu pot produce rezervări duble; a doua cerere primește `DuplicateKeyError`, pe care backendul îl transformă în `HTTP 409 Conflict` și incrementează metrica `bookmyspot_reservation_conflicts_total`.
