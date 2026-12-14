#!/bin/sh
# Runs in the "backup" service (postgres image: pg_dump matches the server version).
# One custom-format dump a day; restore with deploy/scripts/restore.sh.
set -eu
keep="${BACKUP_KEEP_DAYS:-14}"
while :; do
    file="/backups/medatlas-$(date -u +%Y%m%dT%H%M%SZ).dump"
    if pg_dump --format=custom --compress=6 --no-owner --file="$file.part"; then
        mv "$file.part" "$file"
        echo "backup: wrote $file ($(du -h "$file" | cut -f1))"
    else
        rm -f "$file.part"
        echo "backup: pg_dump FAILED" >&2
    fi
    find /backups -name 'medatlas-*.dump' -mtime +"$keep" -delete
    sleep 86400
done
