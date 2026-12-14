#!/bin/sh
# Pick up renewed certificates (the certbot service renews them twice a day).
set -eu
(while sleep 6h; do nginx -s reload; done) >/dev/null 2>&1 &
