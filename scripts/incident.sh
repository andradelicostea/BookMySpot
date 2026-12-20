#!/usr/bin/env bash
set -euo pipefail

ACTION="${1:-}"
NAMESPACE="${NAMESPACE:-bookmyspot}"
RELEASE="${RELEASE:-bookmyspot}"
CHART_DIR="./helm/bookmyspot"

case "$ACTION" in
  on)
    echo "Activez scenariul de incident (latenta artificiala 2s)..."
    helm upgrade "$RELEASE" "$CHART_DIR" -n "$NAMESPACE" \
      -f "${CHART_DIR}/values-demo.yaml" \
      -f "${CHART_DIR}/values-incident.yaml"
    kubectl rollout status deployment/"${RELEASE}"-backend -n "$NAMESPACE" --timeout=120s
    echo "Incident ACTIV. Ruleaza load test si verifica latenta p95 in Grafana."
    ;;
  off)
    echo "Dezactivez incidentul si revin la configuratia normala..."
    helm upgrade "$RELEASE" "$CHART_DIR" -n "$NAMESPACE" \
      -f "${CHART_DIR}/values-demo.yaml"
    kubectl rollout status deployment/"${RELEASE}"-backend -n "$NAMESPACE" --timeout=120s
    echo "Incident DEZACTIVAT. Aplicatia a revenit la parametrii normali."
    ;;
  status)
    kubectl get configmap "${RELEASE}"-config -n "$NAMESPACE" -o jsonpath='{.data}' && echo ""
    ;;
  *)
    echo "Utilizare: $0 {on|off|status}"
    exit 1
    ;;
esac
