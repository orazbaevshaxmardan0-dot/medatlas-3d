#!/bin/sh
# Roll out a release on the server (called by the deploy workflow, or by hand):
#   IMAGE_PREFIX=ghcr.io/<owner>/medatlas IMAGE_TAG=v1.0.0-abc1234 sh deploy/scripts/deploy.sh
# Without IMAGE_PREFIX/IMAGE_TAG the images are built on the server from this checkout.
set -eu
cd "$(dirname "$0")/../.."
compose="docker compose -f docker-compose.prod.yml --env-file .env.production"
if [ -n "${IMAGE_TAG:-}" ]; then
    export IMAGE_PREFIX IMAGE_TAG
    $compose pull backend web
else
    $compose build backend web
fi
# migrate runs first (backend depends on it); a failed migration stops the rollout.
$compose up -d --remove-orphans db redis migrate backend purge backup web
$compose ps
for i in 1 2 3 4 5 6 7 8 9 10; do
    if $compose exec -T web wget -q -O /dev/null http://backend:8000/api/v1/ready; then
        echo "deploy: ready"
        exit 0
    fi
    sleep 3
done
echo "deploy: API not ready after 30 s; see: $compose logs backend" >&2
exit 1
