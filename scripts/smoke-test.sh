#!/usr/bin/env bash
set -euo pipefail

NAMESPACE="${NAMESPACE:-bookmyspot}"
RELEASE="${RELEASE:-bookmyspot}"

kubectl port-forward -n "${NAMESPACE}" svc/"${RELEASE}"-backend 15000:5000 >/tmp/bms-pf-back.log 2>&1 &
PF_BACK=$!
kubectl port-forward -n "${NAMESPACE}" svc/"${RELEASE}"-frontend 18080:80 >/tmp/bms-pf-front.log 2>&1 &
PF_FRONT=$!
trap 'kill $PF_BACK $PF_FRONT 2>/dev/null || true' EXIT

sleep 3

echo "Check frontend /healthz:"
curl -fsS http://127.0.0.1:18080/healthz

echo "Check backend /health/live:"
curl -fsS http://127.0.0.1:15000/health/live && echo ""

echo "Check backend /health/ready:"
curl -fsS http://127.0.0.1:15000/health/ready && echo ""

echo "Check GET /api/rooms:"
curl -fsS http://127.0.0.1:15000/api/rooms | head -c 300 && echo ""

echo "Check /metrics:"
curl -fsS http://127.0.0.1:15000/metrics | grep -E "bookmyspot_(http_requests|reservations_created)" | head -n 6

echo "Smoke test finalizat cu succes!"
