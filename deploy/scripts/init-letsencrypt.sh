#!/bin/sh
# First Let's Encrypt certificate for $DOMAIN (run once on the server, after DNS points to it).
#   sh deploy/scripts/init-letsencrypt.sh you@example.com
# Before the first start the web container made a temporary self-signed certificate.
set -eu
email="${1:?usage: init-letsencrypt.sh <email for expiry notices>}"
. ./.env.production
: "${DOMAIN:?DOMAIN missing in .env.production}"
compose="docker compose -f docker-compose.prod.yml --env-file .env.production"
staging="${LE_STAGING:-0}"   # LE_STAGING=1 to test without hitting rate limits

$compose up -d web
# Remove the self-signed placeholder so certbot can create its own lineage.
$compose run --rm --entrypoint sh certbot -c \
    "rm -rf /etc/letsencrypt/live/$DOMAIN /etc/letsencrypt/archive/$DOMAIN /etc/letsencrypt/renewal/$DOMAIN.conf"
# nginx still holds the old certificate in memory, so the HTTP-01 challenge keeps working.
extra=""
[ "$staging" = "1" ] && extra="--staging"
$compose run --rm --entrypoint certbot certbot certonly --webroot -w /var/www/certbot \
    -d "$DOMAIN" --email "$email" --agree-tos --no-eff-email --rsa-key-size 4096 $extra
$compose exec web nginx -s reload
$compose --profile tls up -d certbot
echo "certificate installed for $DOMAIN"
