#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
python3 scripts/verify_jfrog_release.py
# Fail before even reading the Compose config if settings are incomplete.
# Explicit -f suppresses ambiguity with the legacy docker-compose.yaml file.
docker compose --env-file .env -f compose.yaml -f compose.override.yaml config --quiet
case "${1:---up}" in
  --check)
    echo "PASS: Settings and Compose syntax valid (not network/build certified)" ;;
  --build)
    docker compose --env-file .env -f compose.yaml -f compose.override.yaml --profile jobs build ;;
  --up)
    docker compose --env-file .env -f compose.yaml -f compose.override.yaml up -d --build ;;
  *)
    echo "Usage: ./scripts/build_jfrog.sh [--check|--build|--up]" >&2
    exit 2 ;;
esac
