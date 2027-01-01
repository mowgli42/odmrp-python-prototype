#!/usr/bin/env bash
set -euo pipefail
: "${PORT:?}"
: "${API_PORT:?}"

ROOT="$(pwd)"

curl -fsS "http://127.0.0.1:${API_PORT}/api/health" | grep -q '"version"'
curl -fsS "http://127.0.0.1:${PORT}/" | grep -qi 'ODMRP mesh laboratory'
curl -fsS "http://127.0.0.1:${PORT}/api/health" | grep -q '"mode"'

scenarios_json="$(curl -fsS "http://127.0.0.1:${API_PORT}/api/scenarios")"
echo "$scenarios_json" | grep -q 'basic-mesh'

cd "${ROOT}/backend"
PYTHONPATH=. python3 -m pytest tests/unit tests/api -q