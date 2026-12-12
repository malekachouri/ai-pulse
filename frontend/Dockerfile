# syntax=docker/dockerfile:1.7
FROM node:26-alpine AS deps
WORKDIR /app
COPY package.json package-lock.json ./
# Optional build secret "build_ca": CA bundle of a TLS-inspecting corporate proxy (never stored in the image).
RUN --mount=type=cache,target=/root/.npm --mount=type=secret,id=build_ca,required=false \
    if [ -s /run/secrets/build_ca ]; then export npm_config_cafile=/run/secrets/build_ca; fi; \
    npm ci --no-audit --no-fund

FROM node:26-alpine AS build
WORKDIR /app
ENV NEXT_TELEMETRY_DISABLED=1
COPY --from=deps /app/node_modules ./node_modules
COPY . .
# Demo mode is a build-time flag; production images are built without it.
# Rewrites (/api/v1 -> FastAPI) are resolved at build time, so the backend address is a build arg.
ARG BACKEND_URL=http://api:8000
ENV BACKEND_URL=$BACKEND_URL
ARG NEXT_PUBLIC_DEMO_MODE=false
ENV NEXT_PUBLIC_DEMO_MODE=$NEXT_PUBLIC_DEMO_MODE
RUN npm run build

FROM node:26-alpine AS runtime
WORKDIR /app
ENV NODE_ENV=production NEXT_TELEMETRY_DISABLED=1 PORT=3000 HOSTNAME=0.0.0.0
# OS security updates on top of the base image: node:26-alpine can lag behind Alpine's fixes, and Trivy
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
# Runtime only needs `node`: drop npm/npx/corepack (and their bundled dependencies) from the image.
RUN rm -rf /usr/local/lib/node_modules/npm /usr/local/lib/node_modules/corepack \
      /usr/local/bin/npm /usr/local/bin/npx /usr/local/bin/corepack /opt/yarn* /usr/local/bin/yarn /usr/local/bin/yarnpkg \
    && addgroup -S -g 10001 app && adduser -S -u 10001 -G app -h /app app
COPY --from=build --chown=app:app /app/.next/standalone ./
COPY --from=build --chown=app:app /app/.next/static ./.next/static
COPY --from=build --chown=app:app /app/public ./public
USER 10001:10001
EXPOSE 3000
HEALTHCHECK --interval=30s --timeout=5s --start-period=20s --retries=3 \
  CMD wget -qO- http://127.0.0.1:3000/login >/dev/null || exit 1
CMD ["node", "server.js"]
