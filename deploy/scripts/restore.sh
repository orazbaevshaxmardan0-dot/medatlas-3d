#!/bin/sh
# Restore a backup into the running production database (DESTROYS current data).
#   sh deploy/scripts/restore.sh backups/medatlas-20261214T030000Z.dump
set -eu
dump="${1:?usage: restore.sh <backups/medatlas-....dump>}"
[ -f "$dump" ] || { echo "no such file: $dump" >&2; exit 1; }
printf 'This replaces ALL data in the production database with %s. Type RESTORE: ' "$dump"
read -r answer
[ "$answer" = "RESTORE" ] || { echo "cancelled"; exit 1; }
compose="docker compose -f docker-compose.prod.yml --env-file .env.production"
$compose stop backend purge
$compose exec -T db sh -c 'pg_restore --clean --if-exists --no-owner -U "$POSTGRES_USER" -d "$POSTGRES_DB"' < "$dump"
$compose up -d backend purge
echo "restored from $dump"
