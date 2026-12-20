# Observabilitate, SLI/SLO și Scenariul de Defect

## Metrici expuse la `/metrics`
- `bookmyspot_http_requests_total` (Counter: method, endpoint, status)
- `bookmyspot_http_request_duration_seconds` (Histogram: method, endpoint)
- `bookmyspot_active_requests` (Gauge)
- `bookmyspot_reservations_created_total` (Counter)
- `bookmyspot_reservations_cancelled_total` (Counter)
- `bookmyspot_reservations_failed_total` (Counter: reason)
- `bookmyspot_reservation_conflicts_total` (Counter)

## SLI și SLO
- **SLI**: procentul cererilor HTTP finalizate fără erori de server (`status != 5..`). Răspunsurile `409 Conflict` sunt rezultate funcționale corecte și nu sunt penalizate ca erori tehnice.
- **SLO**: pe o fereastră de 5 minute în timpul testului de încărcare:
  - Minimum **99%** dintre cereri trebuie să se finalizeze fără erori 5xx.
  - Latența **p95** trebuie să rămână sub **500 ms**.

## Scenariul controlat de defect
Activăm o latență artificială de 2s pe `/api/*` prin `values-incident.yaml` (`./scripts/incident.sh on`). Probele `/health/*` și `/metrics` nu sunt întârziate, astfel încât Prometheus detectează creșterea latenței p95 și activează alerta `BookMySpotHighLatency`. Revenirea se face prin `./scripts/incident.sh off` (sau `helm rollback`).
