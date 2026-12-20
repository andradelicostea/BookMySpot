FROM nginxinc/nginx-unprivileged:1.27-alpine

ARG APP_VERSION=1.0.0
LABEL org.opencontainers.image.title="bookmyspot-frontend" \
      org.opencontainers.image.version="${APP_VERSION}" \
      org.opencontainers.image.description="BookMySpot Web Frontend (HTML/CSS/JS + Nginx)"

# Copiem configuratia custom Nginx (reverse proxy /api -> backend)
COPY nginx.conf /etc/nginx/conf.d/default.conf

# Copiem fisierele statice ale aplicatiei dezvoltate de echipa
COPY --chown=101:101 index.html rooms.html reservations.html admin.html /usr/share/nginx/html/
COPY --chown=101:101 css/ /usr/share/nginx/html/css/
COPY --chown=101:101 js/ /usr/share/nginx/html/js/

USER 101:101

EXPOSE 8080

HEALTHCHECK --interval=30s --timeout=3s --start-period=5s --retries=3 \
  CMD wget -qO- http://127.0.0.1:8080/healthz || exit 1

CMD ["nginx", "-g", "daemon off;"]
