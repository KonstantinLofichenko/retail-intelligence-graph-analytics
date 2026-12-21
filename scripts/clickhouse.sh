#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
compose=(docker compose --file compose.yaml --project-name retail-intelligence)
case "${1:-status}" in
  prepare) python3 scripts/prepare_clickhouse.py ;;
  up)
    python3 scripts/prepare_clickhouse.py
    "${compose[@]}" up --detach --wait --wait-timeout 180 clickhouse
    "${compose[@]}" exec -T clickhouse clickhouse-client --config-file=/run/secrets/clickhouse_client --multiquery --query='CREATE DATABASE IF NOT EXISTS bronze ENGINE = Atomic; CREATE DATABASE IF NOT EXISTS silver ENGINE = Atomic; CREATE DATABASE IF NOT EXISTS gold ENGINE = Atomic;'
    ;;
  down) "${compose[@]}" down ;;
  stop) "${compose[@]}" stop clickhouse ;;
  status) "${compose[@]}" ps ;;
  sql)
    shift
    "${compose[@]}" exec -T clickhouse clickhouse-client --config-file=/run/secrets/clickhouse_client "$@"
    ;;
  smoke) python3 scripts/smoke_clickhouse.py ;;
  *) echo 'Usage: scripts/clickhouse.sh {prepare|up|down|stop|status|sql|smoke}' >&2; exit 2 ;;
esac
