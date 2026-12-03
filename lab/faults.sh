#!/usr/bin/env bash
# The single quoted commands run inside the containers, not in this shell.
# shellcheck disable=SC2016
# Break the lab hosts on purpose, one fault per check. Run from the repo root after provisioning.
#   bash lab/faults.sh break     fill the disk on web-01, stop nginx on web-01, load the CPU on app-01, cut app-01 off the network
#   bash lab/faults.sh fix       undo every fault
set -euo pipefail
C=(docker compose -f lab/docker-compose.yml)

case "${1:-}" in
  break)
    echo "disk: filling /data on web-01"
    "${C[@]}" exec -T web-01 sh -c 'dd if=/dev/zero of=/data/fill.bin bs=1M count=62 2>/dev/null || true; df -h /data'
    echo "service: stopping nginx on web-01"
    "${C[@]}" exec -T web-01 sh -c 'nginx -s quit; sleep 1; pgrep nginx || echo "nginx stopped"'
    echo "cpu: one busy loop per core on app-01 for 4 minutes"
    "${C[@]}" exec -T -d app-01 sh -c 'for i in $(seq "$(nproc)"); do timeout 240 sh -c "while :; do :; done" & done; wait'
    sleep 100
    echo "network: disconnecting app-01 from the lab network"
    docker network disconnect monlab "$("${C[@]}" ps -q app-01)"
    ;;
  fix)
    docker network connect --alias app-01 monlab "$("${C[@]}" ps -q app-01)" || true
    "${C[@]}" exec -T web-01 sh -c 'rm -f /data/fill.bin; nginx; df -h /data; pgrep nginx'
    ;;
  *)
    echo "usage: $0 break|fix" >&2
    exit 2
    ;;
esac
