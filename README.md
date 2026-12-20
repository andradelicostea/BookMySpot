# BookMySpot — Sistem Cloud-Native de Rezervări Săli
 
Aplicație web containerizată și orchestrată în Kubernetes cu Helm pentru rezervarea sălilor de studiu și conferință (intervale fixe de 1 oră, 08:00–20:00) — proiect Cloud Computing.
 
## 1. Arhitectură și componente
 
```mermaid
flowchart LR
  User[Utilizator / Browser] -->|HTTP :30080 / :8080| FE[Frontend Nginx<br/>Deployment · 2 replici · non-root]
  FE -->|REST /api -> :5000| BE[Backend Flask API<br/>Deployment · HPA 2..5 · non-root]
  BE -->|PyMongo :27017| DB[(MongoDB 7.0.14<br/>StatefulSet · PVC 1Gi)]
  Prom[Prometheus] -->|Scrape /metrics :5000| BE
  Graf[Grafana] -->|PromQL| Prom
```
 
* **Componente dezvoltate de echipă:** `frontend/` și `backend/`.
* **Componente infrastructură suport:** MongoDB (`mongo:7.0.14`), Nginx unprivileged (servește frontendul propriu și proxiază `/api/`), Prometheus și Grafana (`kube-prometheus-stack`), Metrics Server.
* **Comunicare:** HTTP/JSON (REST API) între Frontend și Backend. Backendul și MongoDB rămân izolate intern (`ClusterIP`), neexpuse direct către exterior.
* **Fluxul funcțional principal:**
  1. Utilizatorul accesează interfața web servită de Nginx (`rooms.html`).
  2. Frontendul apelează `GET /api/rooms` pentru a încărca sălile active din MongoDB.
  3. Utilizatorul selectează o sală și o dată; frontendul apelează `GET /api/availability`.
  4. La confirmare, frontendul trimite `POST /api/reservations`.
  5. Backendul inserează atomic documentul în MongoDB; un index unic parțial previne dubla rezervare (`HTTP 409 Conflict`).
  6. Rezervarea apare în „Rezervările mele” (`GET /api/reservations`) și poate fi anulată prin `PATCH /api/reservations/<id>/cancel`.
* **Reziliență la pornire:** crearea indexurilor MongoDB și popularea celor 4 săli inițiale (prin `upsert` pe nume, fără duplicate între replici) rulează idempotent în `/health/ready` imediat ce MongoDB răspunde la `ping`.
 
Documentație detaliată pe module: [docs/architecture.md](docs/architecture.md) · [docs/api-documentation.md](docs/api-documentation.md) · [docs/database-design.md](docs/database-design.md) · [docs/kubernetes.md](docs/kubernetes.md) · [docs/observability.md](docs/observability.md).
 
## 2. Structura repository-ului
 
| Director / Fișier | Rol |
| :--- | :--- |
| `frontend/` | Paginile `index.html`, `rooms.html`, `reservations.html`, `admin.html`, `css/styles.css`, `js/` (`api.js`, `rooms.js`, `reservations.js`, `admin.js`), `nginx.conf`, `Dockerfile` (UID `101`), `.dockerignore`. |
| `backend/` | `wsgi.py`, `requirements.txt`, `Dockerfile` (multi-stage, `python:3.12-slim`, UID `10001`), `.dockerignore`, `app/` (`__init__.py`, `config.py`, `database.py`, `routes/`, `services/`, `metrics/prometheus_metrics.py`, `utils/validators.py`), `tests/` (pytest). |
| `helm/bookmyspot/` | `Chart.yaml`, `values.yaml` (imagini GHCR), `values-demo.yaml`, `values-production.yaml`, `values-incident.yaml` + `templates/` (`_helpers.tpl`, `namespace.yaml`, `configmap.yaml`, `secret.yaml`, `mongodb-statefulset.yaml`, `mongodb-service.yaml`, `backend-deployment.yaml`, `backend-service.yaml`, `frontend-deployment.yaml`, `frontend-service.yaml`, `hpa.yaml`, `ingress.yaml`, `servicemonitor.yaml`, `prometheusrule.yaml`, `dashboard-configmap.yaml`). |
| `observability/` | `dashboards/bookmyspot-dashboard.json`, `queries/` (`requests.promql`, `errors.promql`, `latency.promql`, `slo.promql`), `alerts/prometheus-rules.yaml`. |
| `scripts/` | `build.sh`, `deploy.sh`, `smoke-test.sh`, `incident.sh`, `load-test.py` (Locust). |
| `docs/` | `architecture.md`, `api-documentation.md`, `database-design.md`, `kubernetes.md`, `observability.md`. |
| Rădăcină | `README.md`, `docker-compose.yaml`, `.env.example`, `.gitignore`. |
 
## 3. API Backend și Bază de Date
 
### Endpoint-uri principale
* **Săli & disponibilitate:** `GET /api/rooms`, `GET /api/rooms/<id>`, `GET /api/availability?room_id=&date=`
* **Rezervări:** `POST /api/reservations` (`201 Created` sau `409 Conflict`), `GET /api/reservations` (filtru `?email=`), `GET /api/reservations/<id>`, `PATCH /api/reservations/<id>/cancel`
* **Admin** *(antete `X-User-Role: admin` și `X-Admin-Token: <ADMIN_TOKEN>`)*: `POST /api/rooms`, `PUT /api/rooms/<id>`, `DELETE /api/rooms/<id>`, `GET /api/admin/stats`, `PATCH /api/admin/reservations/<id>/status`
* **Operaționale:** `GET /health/live`, `GET /health/ready`, `GET /metrics`
 
### Colecții MongoDB (`bookmyspot`)
* `users`: `{ _id, name, email, role, created_at }` — index unic `idx_users_email_unique` pe `email`.
* `rooms`: `{ _id, name, description, location, capacity, price_per_hour, is_active, created_at }`.
* `reservations`: `{ _id, user_id, user_name, user_email, room_id, date, start_time, end_time, status, created_at }` — indexuri pe `user_id`, `(room_id, date)` și **index unic parțial** `uniq_active_room_slot` pe `(room_id, date, start_time)` cu `partialFilterExpression: { status: "confirmed" }`.
 
## 4. Containerizare, Imagini și Securitate
 
* **Imagini publicate public în GHCR (fără `latest`):**
  * `ghcr.io/andradelicostea/bookmyspot-backend:1.0.0`
  * `ghcr.io/andradelicostea/bookmyspot-frontend:1.0.0`
  * `mongo:7.0.14`
* **Securitate:** utilizatori non-root (`10001` backend, `101` frontend), `allowPrivilegeEscalation: false`, `capabilities.drop: ["ALL"]`, `ConfigMap` pentru setări nesensibile, `Secret` pentru credențiale demo (fără parole reale în Git).
* **Resurse Kubernetes:**
  * Frontend: req `50m / 64Mi`, limit `200m / 128Mi`, `RollingUpdate` (`maxUnavailable: 0`, `maxSurge: 1`).
  * Backend: req `100m / 128Mi`, limit `500m / 512Mi`, `RollingUpdate` + `checksum/config` + `revisionHistoryLimit: 5`.
  * MongoDB: req `100m / 256Mi`, limit `500m / 512Mi`, `StatefulSet` + PVC `1Gi` (`ReadWriteOnce`).
 
## 5. Observabilitate, SLI / SLO, HPA și Defect Controlat
 
### Metrici proprii expuse la `/metrics`
1. `bookmyspot_http_requests_total` (Counter: `method`, `endpoint`, `status`)
2. `bookmyspot_http_request_duration_seconds` (Histogram — p50 / p95 / p99)
3. `bookmyspot_active_requests` (Gauge)
4. `bookmyspot_reservations_created_total` (Counter)
5. `bookmyspot_reservations_cancelled_total` (Counter)
6. `bookmyspot_reservations_failed_total` (Counter: `reason`)
7. `bookmyspot_reservation_conflicts_total` (Counter — conflicte `409`)
 
* **Loguri:** JSON structurat în `stdout` (`event`, `method`, `path`, `status`, `duration_ms`, `version`, `fault_injection_*`).
* **Dashboard Grafana:** **BookMySpot - Observability Dashboard** — 4 panouri (RPS, Latență p95 vs 0.5s, Rezervări create/min, Erori 5xx & Conflicte 409).
* **SLI:** procentul cererilor HTTP fără erori tehnice `5xx` (`409 Conflict` exclus).
* **SLO:** pe 5 minute: **≥ 99%** succes și latență **p95 < 500 ms**.
* **Alerte (`PrometheusRule`):** `BookMySpotHighErrorRate` (`5xx > 5%` timp de `1m`) și `BookMySpotHighLatency` (`p95 > 0.5s` timp de `1m`).
* **HPA:** `bookmyspot-backend-hpa` (`autoscaling/v2`), `minReplicas: 2`, `maxReplicas: 5`, CPU țintă **`60%`**.
* **Defect controlat:** latență artificială de **2s** pe `/api/*` prin `values-incident.yaml`. `/health/*` și `/metrics` rămân rapide, deci Prometheus detectează `p95 > 500ms` și declanșează `BookMySpotHighLatency`.
 
## 6. Build și testare locală
 
### Unelte necesare
Git, Docker Desktop, `kubectl`, Helm, `kind` (sau `minikube`), Python 3.12+ (opțional pentru `pytest` și `locust`). Pe Windows, scripturile `.sh` se rulează din **Git Bash**; mai jos sunt incluse și comenzile directe **PowerShell**.
 
```bash
# Build imagini versionate si teste unitare backend (Bash)
./scripts/build.sh 1.0.0
pytest backend/tests
 
# Rulare rapida fara Kubernetes (doar pentru dev)
cp .env.example .env
docker compose up -d --build
# Frontend: http://localhost:8080 | Backend: http://localhost:5000/api/rooms | Metrici: :5000/metrics
docker compose down
```
 
## 7. Instalare și operare în Kubernetes (`kind`)
 
### A. Pregătire infrastructură (Metrics Server + Prometheus/Grafana)
```powershell
# 1. Creare cluster kind
kind create cluster --name bookmyspot
kubectl get nodes
 
# 2. Metrics Server (necesar pentru HPA pe CPU)
kubectl apply -f https://github.com/kubernetes-sigs/metrics-server/releases/latest/download/components.yaml
'[{"op":"add","path":"/spec/template/spec/containers/0/args/-","value":"--kubelet-insecure-tls"}]' | Set-Content -Path metrics-patch.json -Encoding ascii
kubectl patch deployment metrics-server -n kube-system --type='json' --patch-file=metrics-patch.json
Remove-Item metrics-patch.json
kubectl rollout status deployment/metrics-server -n kube-system --timeout=120s
 
# 3. Prometheus + Grafana
helm repo add prometheus-community https://prometheus-community.github.io/helm-charts
helm repo update
helm upgrade --install kube-prometheus-stack prometheus-community/kube-prometheus-stack `
  -n monitoring --create-namespace `
  --set grafana.sidecar.dashboards.enabled=true `
  --set grafana.sidecar.dashboards.label=grafana_dashboard
```
 
### B. Validare și instalare BookMySpot cu Helm
```powershell
# Validare chart (0 chart(s) failed)
helm lint ./helm/bookmyspot -f ./helm/bookmyspot/values-demo.yaml
helm template bookmyspot ./helm/bookmyspot -n bookmyspot -f ./helm/bookmyspot/values-demo.yaml
 
# Instalare
helm upgrade --install bookmyspot ./helm/bookmyspot `
  -n bookmyspot --create-namespace `
  -f ./helm/bookmyspot/values-demo.yaml
 
# Verificare resurse
kubectl get pods,svc,pvc,hpa,servicemonitor,prometheusrule -n bookmyspot
kubectl top pods -n bookmyspot
```
*(Dacă instalați înainte de `kube-prometheus-stack`, adăugați temporar `--set observability.serviceMonitor.enabled=false --set observability.prometheusRule.enabled=false`. Pentru imagini locale în `kind`: `LOAD_KIND=true ./scripts/build.sh 1.0.0` în Git Bash.)*
 
### C. Acces din exterior și inspectare MongoDB
```powershell
# Port-forward (in 4 terminale separate)
kubectl port-forward -n bookmyspot svc/bookmyspot-frontend 8080:80                 # http://localhost:8080
kubectl port-forward -n bookmyspot svc/bookmyspot-backend 5000:5000                # http://localhost:5000/metrics
kubectl port-forward -n monitoring svc/kube-prometheus-stack-prometheus 9090:9090  # http://localhost:9090
kubectl port-forward -n monitoring svc/kube-prometheus-stack-grafana 3000:80       # http://localhost:3000
 
# Parola Grafana (user: admin)
[System.Text.Encoding]::UTF8.GetString([System.Convert]::FromBase64String((kubectl get secret -n monitoring kube-prometheus-stack-grafana -o jsonpath="{.data.admin-password}")))
 
# Verificare date persistente MongoDB
kubectl exec -it bookmyspot-mongodb-0 -n bookmyspot -- mongosh -u bms_user -p change-me-demo-pass --authenticationDatabase admin
# -> use bookmyspot  |  db.rooms.find().pretty()  |  db.reservations.find().pretty()  |  exit
 
# Test persistenta (datele raman dupa recrearea pod-ului)
kubectl delete pod bookmyspot-mongodb-0 -n bookmyspot
kubectl get pods -n bookmyspot -w
```
 
### D. Load testing (HPA), defect controlat, upgrade și rollback
```powershell
# 1. Smoke test (in Git Bash)
./scripts/smoke-test.sh
 
# 2. Trafic Locust & HPA (2 terminale)
kubectl get hpa -n bookmyspot -w
locust -f scripts/load-test.py --host http://localhost:8080 --users 40 --spawn-rate 10 --run-time 3m --headless
 
# 3. Defect controlat (sau ./scripts/incident.sh on / off in Git Bash)
helm upgrade bookmyspot ./helm/bookmyspot -n bookmyspot -f ./helm/bookmyspot/values-demo.yaml -f ./helm/bookmyspot/values-incident.yaml
helm upgrade bookmyspot ./helm/bookmyspot -n bookmyspot -f ./helm/bookmyspot/values-demo.yaml
 
# 4. Upgrade 1.1.0, istoric, rollback si dezinstalare
docker build --build-arg APP_VERSION="1.1.0" -t ghcr.io/andradelicostea/bookmyspot-backend:1.1.0 ./backend
kind load docker-image ghcr.io/andradelicostea/bookmyspot-backend:1.1.0 --name bookmyspot
helm upgrade bookmyspot ./helm/bookmyspot -n bookmyspot -f ./helm/bookmyspot/values-demo.yaml --set backend.image.tag=1.1.0
helm history bookmyspot -n bookmyspot
helm rollback bookmyspot 1 -n bookmyspot
helm uninstall bookmyspot -n bookmyspot
```
 
## 8. Plan pentru prezentarea live (15 min + 5 min întrebări)
* **0–2 min:** Arhitectură, componente proprii vs suport, flux HTTP REST, index unic MongoDB.
* **2–3 min:** `helm lint` și `helm template`.
* **3–5 min:** `helm upgrade --install` într-un namespace curat + `kubectl get pods,svc,pvc,hpa`.
* **5–7 min:** Flux complet (listare săli → rezervare → conflict `409` → anulare).
* **7–9 min:** Ștergerea pod-ului `bookmyspot-mongodb-0` + verificarea persistenței (PVC).
* **9–10 min:** Prometheus (`2/2 up`, metrici, alerte), Grafana (4 grafice), SLI/SLO (`slo.promql`).
* **10–12 min:** Load testing cu Locust + scalare HPA peste 2 replici.
* **12–13 min:** Activare `values-incident.yaml` (`+2s`), creștere p95 / alertă, revenire la `values-demo.yaml`.
* **13–15 min:** Upgrade `1.1.0`, `helm history`, `helm rollback 1` și `helm uninstall`.
 
## 9. Rezolvare rapidă pentru probleme frecvente
* **PowerShell nu rulează `./scripts/*.sh`:** deschide **Git Bash** în VS Code sau rulează comenzile directe de mai sus.
* **`Metrics API not available` la HPA:** aplică patch-ul `--kubelet-insecure-tls` folosind `--patch-file` (nu JSON inline în PowerShell).
* **Grafana arată `No data` / Prometheus `0 series`:** verifică `kubectl get servicemonitor -n bookmyspot` și că `backend-service.yaml` conține `app.kubernetes.io/instance: bookmyspot` în `metadata.labels`.
* **Eroare `function "endpoint" not defined` la `helm lint`:** scapă `{{endpoint}}` în `dashboard-configmap.yaml` ca `{{ "{{endpoint}}" }}`.
 
## Contribuția membrilor echipei
- **Membru 1 Iulia (Frontend, Backend & Database)** — Pagini HTML/CSS/JS/Bootstrap, integrare REST API, `nginx.conf`, Dockerfile frontend.
 — Flask API, PyMongo, index unic anti-conflict, bootstrap idempotent în `/health/ready`, metrici Prometheus, teste pytest, Dockerfile backend.
- **Membru 2 Andra (DevOps & Cloud)** — Helm chart, resurse Kubernetes, `ServiceMonitor`/`PrometheusRule`, Grafana dashboard, HPA + Metrics Server, Locust load test, scripturi automatizare.
 