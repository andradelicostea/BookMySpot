#!/usr/bin/env bash
set -euo pipefail

VERSION="${1:-1.0.0}"
REGISTRY="${REGISTRY:-}"

PREFIX=""
if [[ -n "$REGISTRY" ]]; then
  PREFIX="${REGISTRY}/"
fi

BACKEND_IMG="${PREFIX}bookmyspot-backend:${VERSION}"
FRONTEND_IMG="${PREFIX}bookmyspot-frontend:${VERSION}"

echo "Construiesc ${BACKEND_IMG}..."
docker build --build-arg APP_VERSION="${VERSION}" -t "${BACKEND_IMG}" ./backend

echo "Construiesc ${FRONTEND_IMG}..."
docker build --build-arg APP_VERSION="${VERSION}" -t "${FRONTEND_IMG}" ./frontend

echo "Imagini construite cu succes:"
docker images | grep bookmyspot || true

if [[ "${LOAD_KIND:-false}" == "true" ]]; then
  kind load docker-image "${BACKEND_IMG}" "${FRONTEND_IMG}"
fi

if [[ "${LOAD_MINIKUBE:-false}" == "true" ]]; then
  minikube image load "${BACKEND_IMG}"
  minikube image load "${FRONTEND_IMG}"
fi
