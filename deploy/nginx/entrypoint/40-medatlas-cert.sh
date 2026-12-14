#!/bin/sh
# Nginx cannot start its HTTPS server without a certificate, and Let's Encrypt needs Nginx
# running to answer the HTTP challenge. On the very first start (no certificate yet) create a
# short-lived self-signed one; deploy/scripts/init-letsencrypt.sh then replaces it.
set -eu
: "${DOMAIN:?DOMAIN must be set}"
live="/etc/letsencrypt/live/$DOMAIN"
if [ ! -s "$live/fullchain.pem" ] || [ ! -s "$live/privkey.pem" ]; then
    echo "medatlas: no certificate for $DOMAIN yet, creating a temporary self-signed one"
    mkdir -p "$live"
    openssl req -x509 -nodes -newkey rsa:2048 -days 2 \
        -keyout "$live/privkey.pem" -out "$live/fullchain.pem" \
        -subj "/CN=$DOMAIN" >/dev/null 2>&1
fi
