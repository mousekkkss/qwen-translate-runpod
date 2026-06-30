#!/usr/bin/env bash
set -euo pipefail

mode="${SERVICE_MODE:-serverless}"

case "$mode" in
  http|api|web)
    exec uvicorn app.http_server:app --host 0.0.0.0 --port "${PORT:-8000}"
    ;;
  serverless|runpod)
    exec python3 -m app.runpod_worker
    ;;
  *)
    echo "Unknown SERVICE_MODE: ${mode}" >&2
    echo "Use SERVICE_MODE=serverless or SERVICE_MODE=http." >&2
    exit 2
    ;;
esac
