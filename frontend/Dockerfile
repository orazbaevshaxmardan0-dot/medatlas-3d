# syntax=docker/dockerfile:1
# MedAtlas 3D web: the built SPA, 3D model files and the reverse proxy/TLS in one Nginx.
# Build from the repository root:
#   docker build -f frontend/Dockerfile -t medatlas-web .

FROM node:22-alpine AS build
WORKDIR /src/frontend
COPY frontend/package.json frontend/package-lock.json ./
RUN --mount=type=cache,target=/root/.npm npm ci --no-audit --no-fund
COPY frontend/ ./
# Same origin as the API (Nginx proxies /api), so no CORS in production.
ARG VITE_API_BASE_URL=/api/v1
ENV VITE_API_BASE_URL=$VITE_API_BASE_URL
RUN npm run build

FROM nginx:1.27-alpine
RUN apk add --no-cache openssl && rm /etc/nginx/conf.d/default.conf
COPY deploy/nginx/nginx.conf /etc/nginx/nginx.conf
COPY deploy/nginx/templates/ /etc/nginx/templates/
COPY --chmod=0755 deploy/nginx/entrypoint/ /docker-entrypoint.d/
COPY --from=build /src/frontend/dist /usr/share/nginx/html
HEALTHCHECK --interval=15s --timeout=5s --retries=3 \
    CMD wget -q -O /dev/null http://127.0.0.1/healthz || exit 1
