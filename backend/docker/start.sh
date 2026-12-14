#!/bin/sh
# Container entrypoint for the API. Every start gets an empty Prometheus multiprocess dir,
# so counters from dead workers of an earlier run are not merged in.
set -eu
rm -rf "${PROMETHEUS_MULTIPROC_DIR:?}"
mkdir -p "$PROMETHEUS_MULTIPROC_DIR"
# Behind Nginx on the private compose network: trust X-Forwarded-For from it, so rate limits
# and audit IP hashes see the real client. The API port is never published to the host.
exec uvicorn app.main:app \
    --host 0.0.0.0 --port 8000 \
    --workers "${WEB_CONCURRENCY:-4}" \
    --proxy-headers --forwarded-allow-ips "${FORWARDED_ALLOW_IPS:-*}" \
    --no-access-log --no-server-header \
    --timeout-graceful-shutdown 20
