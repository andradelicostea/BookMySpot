# Arhitectura BookMySpot

```mermaid
flowchart LR
  User[Utilizator / Browser] -->|HTTP :30080| FE[Frontend Nginx<br/>Deployment · 2 replici]
  FE -->|REST API /api -> HTTP :5000| BE[Backend Flask API<br/>Deployment · HPA 2..5 replici]
  BE -->|PyMongo :27017| DB[(MongoDB 7.0.14<br/>StatefulSet · PVC 1Gi)]
  Prom[Prometheus] -->|Scrape /metrics :5000| BE
  Graf[Grafana] -->|PromQL| Prom
```

## Responsabilitățile componentelor
1. **Frontend (HTML/CSS/JS + Bootstrap + Nginx unprivileged)** — dezvoltată de echipă. Afișează sălile, intervalele orare disponibile, formularul de rezervare, istoricul și zona de administrare. Proxiază `/api/*` către backendul intern.
2. **Backend (Python 3.12 + Flask + PyMongo + Gunicorn)** — dezvoltată de echipă. Implementează validările, verificarea disponibilității, inserarea atomică a rezervărilor, protecția rolului admin, probele de sănătate și metricile Prometheus.
3. **MongoDB (StatefulSet + PVC)** — componentă externă de stocare persistentă. Păstrează colecțiile `users`, `rooms` și `reservations` chiar dacă Pod-ul este șters și recreat.

## Justificarea modului de comunicare
- **HTTP/JSON (REST)** între Frontend și Backend: simplu de depanat, standard pentru API-uri web, decuplare clară între prezentare și logică de business, ușor de observat prin metrici (status HTTP, latență, RPS).
- Backendul nu este expus public; doar Nginx îl apelează prin numele DNS intern Kubernetes `bookmyspot-backend:5000`.
