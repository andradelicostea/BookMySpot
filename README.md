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
 
> **Notă de reziliență la pornire:** Crearea indexurilor MongoDB și popularea celor 4 săli inițiale (prin `upsert` pe nume, fără duplicate între replici) rulează idempotent în `/health/ready` imediat ce MongoDB devine accesibil — eliminând orice race condition la pornirea simultană în Kubernetes.
 
## Build și testare locală
```bash
# Build imagini versionate (tag explicit, nu latest)
./scripts/build.sh 1.0.0
 
# Ruleaza testele unitare backend
pytest backend/tests
 
# Pornire locala cu Docker Compose (optional, pentru dev)
cp .env.example .env
docker compose up -d --build
```
 
## Pregătire cluster local (`kind`) — prerechizite infrastructură
```bash
# 1. Creare cluster kind
kind create cluster --name bookmyspot
 
# 2. Metrics Server (necesar pentru HPA pe CPU)
kubectl apply -f https://github.com/kubernetes-sigs/metrics-server/releases/latest/download/components.yaml
kubectl patch deployment metrics-server -n kube-system --type='json' \
  -p='[{"op":"add","path":"/spec/template/spec/containers/0/args/-","value":"--kubelet-insecure-tls"}]'
 
# 3. Prometheus + Grafana (kube-prometheus-stack)
helm repo add prometheus-community https://prometheus-community.github.io/helm-charts
helm repo update
helm upgrade --install kube-prometheus-stack prometheus-community/kube-prometheus-stack \
  -n monitoring --create-namespace \
  --set grafana.sidecar.dashboards.enabled=true \
  --set grafana.sidecar.dashboards.label=grafana_dashboard
```
 
## Instalare în Kubernetes cu Helm
```bash
# Incarcare imagini in kind
LOAD_KIND=true ./scripts/build.sh 1.0.0
 
# Validare chart (pass: 0 chart(s) failed)
helm lint ./helm/bookmyspot -f ./helm/bookmyspot/values-demo.yaml
helm template bookmyspot ./helm/bookmyspot -n bookmyspot -f ./helm/bookmyspot/values-demo.yaml
 
# Instalare
helm upgrade --install bookmyspot ./helm/bookmyspot \
  -n bookmyspot --create-namespace \
  -f ./helm/bookmyspot/values-demo.yaml
 
# Verificare stare si smoke test
kubectl get pods,svc,pvc,hpa -n bookmyspot
kubectl get servicemonitor,prometheusrule -n bookmyspot
./scripts/smoke-test.sh
```
 
*(Dacă instalați aplicația **înainte** de `kube-prometheus-stack`, adăugați temporar `--set observability.serviceMonitor.enabled=false --set observability.prometheusRule.enabled=false`.)*
 
## Acces din exterior și verificare MongoDB (pentru `kind`)
```bash
# Port-forward (in terminale separate)
kubectl port-forward -n bookmyspot svc/bookmyspot-frontend 8080:80
kubectl port-forward -n bookmyspot svc/bookmyspot-backend 5000:5000
kubectl port-forward -n monitoring svc/kube-prometheus-stack-prometheus 9090:9090
kubectl port-forward -n monitoring svc/kube-prometheus-stack-grafana 3000:80
 
# Inspectare date persistente MongoDB
kubectl exec -it bookmyspot-mongodb-0 -n bookmyspot -- mongosh -u bms_user -p change-me-demo-pass --authenticationDatabase admin
# -> use bookmyspot && db.rooms.find().pretty() && db.reservations.find().pretty()
```
 
## Observabilitate, SLI & SLO
- Metrici expuse la `http://bookmyspot-backend:5000/metrics` (colectate prin `ServiceMonitor`; target `2 / 2 up` în Prometheus).
- Dashboard Grafana auto-provisionat: **BookMySpot - Observability Dashboard** (`observability/dashboards/bookmyspot-dashboard.json`).
- Interogări PromQL: `observability/queries/`.
- **SLI**: rata cererilor HTTP fără erori 5xx (409 Conflict exclus).
- **SLO**: ≥ 99% succes și latență p95 < 500 ms în timpul unui test de 5 minute.
 
## Load Testing și HPA
```bash
kubectl get hpa -n bookmyspot -w
kubectl top pods -n bookmyspot
locust -f scripts/load-test.py --host http://localhost:8080 --users 30 --spawn-rate 5 --run-time 3m --headless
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
LOAD_KIND=true ./scripts/build.sh 1.1.0
helm upgrade bookmyspot ./helm/bookmyspot -n bookmyspot -f ./helm/bookmyspot/values-demo.yaml --set backend.image.tag=1.1.0
helm history bookmyspot -n bookmyspot
helm rollback bookmyspot 1 -n bookmyspot
helm uninstall bookmyspot -n bookmyspot
```
 
*(Pe Windows, scripturile `.sh` se rulează din **Git Bash**; pentru PowerShell, comenzile echivalente `docker build` / `kind load` / `helm upgrade` pot fi rulate direct.)*
 
## Contribuția membrilor echipei
- **Membru 1 Iulia (Frontend, Backend & Database)** — Pagini HTML/CSS/JS/Bootstrap, integrare REST API, `nginx.conf`, Dockerfile frontend.
 — Flask API, PyMongo, index unic anti-conflict, bootstrap idempotent în `/health/ready`, metrici Prometheus, teste pytest, Dockerfile backend.
- **Membru 2 Andra (DevOps & Cloud)** — Helm chart, resurse Kubernetes, `ServiceMonitor`/`PrometheusRule`, Grafana dashboard, HPA + Metrics Server, Locust load test, scripturi automatizare.
 