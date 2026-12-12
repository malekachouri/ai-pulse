# syntax=docker/dockerfile:1.7
# Redis 7 as Celery broker / result backend, rate-limit and telemetry store.
# Password comes from REDIS_PASSWORD_FILE (Docker secret); runs as the unprivileged "redis" user.
FROM redis:8.10-alpine
LABEL org.opencontainers.image.title="ai-pulse-redis"
# OS security updates on top of the base image: redis:*-alpine can lag behind Alpine's fixes, and Trivy
# blocks images with fixable HIGH/CRITICAL CVEs. OS_UPGRADE=false only for air-gapped builds without an
# Alpine mirror. Optional build secret "build_ca" (TLS-inspecting proxy), used for this step only.
# SECURITY_UPDATES_DATE (CI and scripts/update.sh pass today's date) makes this step rerun at least once a day:
# otherwise a build cache keeps an old upgrade layer for as long as the base image does not change.
ARG OS_UPGRADE=true
ARG SECURITY_UPDATES_DATE=
RUN --mount=type=secret,id=build_ca,required=false set -eu; \
    echo "OS security updates (${SECURITY_UPDATES_DATE:-no date given})"; \
    if [ "$OS_UPGRADE" = true ]; then \
      if [ -s /run/secrets/build_ca ]; then export SSL_CERT_FILE=/run/secrets/build_ca; fi; \
      apk upgrade --no-cache; \
    fi
COPY --chown=redis:redis redis.conf /usr/local/etc/redis/redis.conf
COPY --chmod=0755 entrypoint.sh /usr/local/bin/ai-pulse-redis
USER redis
HEALTHCHECK --interval=10s --timeout=3s --start-period=10s --retries=10 \
  CMD REDISCLI_AUTH="$(cat "${REDIS_PASSWORD_FILE:-/dev/null}" 2>/dev/null || printf '%s' "${REDIS_PASSWORD:-}")" redis-cli ping | grep -q PONG
ENTRYPOINT ["/usr/local/bin/ai-pulse-redis"]
