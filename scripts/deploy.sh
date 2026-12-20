#!/usr/bin/env bash
set -euo pipefail

NAMESPACE="${NAMESPACE:-bookmyspot}"
RELEASE="${RELEASE:-bookmyspot}"
CHART_DIR="./helm/bookmyspot"
VALUES_FILE="${1:-${CHART_DIR}/values-demo.yaml}"

echo "1. Validare Helm chart..."
helm lint "${CHART_DIR}" -f "${VALUES_FILE}"

echo "2. Instalare / upgrade release '${RELEASE}' in namespace '${NAMESPACE}'..."
helm upgrade --install "${RELEASE}" "${CHART_DIR}" \
  --namespace "${NAMESPACE}" \
  --create-namespace \
  -f "${VALUES_FILE}"

echo "3. Asteptare rollout Deployment-uri si StatefulSet..."
kubectl rollout status statefulset/"${RELEASE}"-mongodb -n "${NAMESPACE}" --timeout=120s
kubectl rollout status deployment/"${RELEASE}"-backend -n "${NAMESPACE}" --timeout=120s
kubectl rollout status deployment/"${RELEASE}"-frontend -n "${NAMESPACE}" --timeout=120s

kubectl get pods,svc,pvc,hpa -n "${NAMESPACE}"
