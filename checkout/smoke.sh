#!/usr/bin/env bash
set -euo pipefail
: "${PORT:?}"
: "${API_PORT:?}"

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
ROOT="$(cd "${SCRIPT_DIR}/.." && pwd)"
BACKEND_PY="${ROOT}/backend/.venv/bin/python"

curl -fsS "http://127.0.0.1:${API_PORT}/api/health" | grep -q '"version"'
curl -fsS "http://127.0.0.1:${PORT}/" | grep -qi 'ODMRP mesh laboratory'
curl -fsS "http://127.0.0.1:${PORT}/api/health" | grep -q '"mode"'

scenarios_json="$(curl -fsS "http://127.0.0.1:${API_PORT}/api/scenarios")"
echo "$scenarios_json" | grep -q 'basic-mesh'

[[ -x "$BACKEND_PY" ]] || { echo "missing backend venv; run checkout/start.sh first" >&2; exit 1; }
cd "${ROOT}/backend"
PYTHONPATH=. "$BACKEND_PY" -m pytest tests/unit tests/api -q