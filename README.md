# BookMySpot — Sistem Cloud-Native de Rezervări Săli

Aplicație web containerizată și orchestrată în Kubernetes cu Helm pentru rezervarea sălilor de studiu și conferință (proiect Cloud Computing).

## Arhitectură

```mermaid
flowchart LR
  User[Utilizator] -->|HTTP :30080| FE[Frontend Nginx<br/>2 replici · non-root]
  FE -->|REST /api :5000| BE[Backend Flask API<br/>HPA 2..5 replici · non-root]
  BE -->|PyMongo :27017| DB[(MongoDB 7.0.14<br/>StatefulSet + PVC 1Gi)]
  Prom[Prometheus] -->|GET /metrics| BE
  Graf[Grafana] -->|PromQL| Prom
```

Detalii suplimentare: [docs/architecture.md](docs/architecture.md) · [docs/api-documentation.md](docs/api-documentation.md) · [docs/database-design.md](docs/database-design.md) · [docs/kubernetes.md](docs/kubernetes.md) · [docs/observability.md](docs/observability.md).

## Fluxul funcțional principal
1. Utilizatorul accesează interfața web servită de Nginx.
2. Frontendul apelează `GET /api/rooms` pentru a încărca sălile active din MongoDB.
3. Utilizatorul selectează o sală și o dată; frontendul apelează `GET /api/availability`.
4. La confirmare, frontendul trimite `POST /api/reservations`.
5. Backendul inserează atomic documentul în MongoDB; un index unic parțial previne dubla rezervare (`HTTP 409 Conflict`).
6. Rezervarea apare în „Rezervările mele” și poate fi anulată prin `PATCH /api/reservations/<id>/cancel`.

## Build și testare locală
```bash
# Build imagini versionate (tag explicit, nu latest)
./scripts/build.sh 1.0.0

# Ruleaza testele unitare backend
pytest backend/tests

# Pornire locala cu Docker Compose (optional, pentru dev)
docker compose up --build
```

## Instalare în Kubernetes cu Helm
```bash
# Validare chart
helm lint ./helm/bookmyspot -f ./helm/bookmyspot/values-demo.yaml
helm template bookmyspot ./helm/bookmyspot -n bookmyspot -f ./helm/bookmyspot/values-demo.yaml

# Instalare
helm upgrade --install bookmyspot ./helm/bookmyspot \
  -n bookmyspot --create-namespace \
  -f ./helm/bookmyspot/values-demo.yaml

# Verificare stare si smoke test
kubectl get pods,svc,pvc,hpa -n bookmyspot
./scripts/smoke-test.sh
```

## Observabilitate, SLI & SLO
- Metrici expuse la `http://bookmyspot-backend:5000/metrics` (colectate prin `ServiceMonitor`).
- Dashboard Grafana: `observability/dashboards/bookmyspot-dashboard.json`.
- Interogări PromQL: `observability/queries/`.
- **SLI**: rata cererilor HTTP fără erori 5xx (409 Conflict exclus).
- **SLO**: ≥ 99% succes și latență p95 < 500 ms în timpul unui test de 5 minute.

## Load Testing și HPA
```bash
kubectl get hpa -n bookmyspot -w
locust -f scripts/load-test.py --host http://localhost:30080 --users 30 --spawn-rate 5 --run-time 3m --headless
```

## Scenariul controlat de defect
```bash
# Activare latenta artificiala 2s
./scripts/incident.sh on

# Dezactivare si revenire la normal
./scripts/incident.sh off
```

## Upgrade, istoric, rollback și dezinstalare
```bash
./scripts/build.sh 1.1.0
helm upgrade bookmyspot ./helm/bookmyspot -n bookmyspot -f ./helm/bookmyspot/values-demo.yaml --set backend.image.tag=1.1.0
helm history bookmyspot -n bookmyspot
helm rollback bookmyspot 1 -n bookmyspot
helm uninstall bookmyspot -n bookmyspot
```

## Contribuția membrilor echipei
- **Membru 1 (Frontend)** — Pagini HTML/CSS/JS/Bootstrap, integrare REST API, `nginx.conf`, Dockerfile frontend.
- **Membru 2 (Backend & Database)** — Flask API, PyMongo, index unic anti-conflict, metrici Prometheus, teste pytest, Dockerfile backend.
- **Membru 3 (DevOps & Cloud)** — Helm chart, resurse Kubernetes, HPA, Prometheus/Grafana/alerte, Locust load test, scripturi automatizare.
