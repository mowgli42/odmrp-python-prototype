#!/usr/bin/env bash
set -euo pipefail
: "${CHECKOUT_ARTIFACTS:?}"
: "${PORT:?}"
: "${API_PORT:?}"
: "${LOOP_ROOT:?}"

# shellcheck source=/dev/null
source "${LOOP_ROOT}/scripts/checkout/_lib.sh"

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
ROOT="$(cd "${SCRIPT_DIR}/.." && pwd)"
BACKEND_PY="${ROOT}/backend/.venv/bin/python"
PIDS="${CHECKOUT_ARTIFACTS}/pids.txt"
: >"$PIDS"

mkdir -p "$CHECKOUT_ARTIFACTS"

if [[ ! -x "$BACKEND_PY" ]]; then
  python3 -m venv "${ROOT}/backend/.venv"
fi
if ! "$BACKEND_PY" -c "import odmrp_sim" 2>/dev/null; then
  (cd "${ROOT}/backend" && "$BACKEND_PY" -m pip install -e '.[dev]' -q)
fi
if [[ ! -d "${ROOT}/frontend/node_modules" ]]; then
  (cd "${ROOT}/frontend" && npm ci -q)
fi

# setsid: session leader PID == process group for stop.sh teardown.
start_session() {
  local workdir="$1" logfile="$2"
  shift 2
  setsid bash -c 'cd -- "$1" && shift && exec "$@"' _ "$workdir" "$@" >>"$logfile" 2>&1 &
  echo $!
}

api_pid="$(
  start_session "${ROOT}/backend" "${CHECKOUT_ARTIFACTS}/uvicorn.log" \
    env PYTHONPATH=. "$BACKEND_PY" -m uvicorn odmrp_sim.api.app:app --host 127.0.0.1 --port "${API_PORT}"
)"
echo "$api_pid" >>"$PIDS"

ui_pid="$(
  start_session "${ROOT}/frontend" "${CHECKOUT_ARTIFACTS}/vite.log" \
    npm run dev -- --config ../checkout/vite.checkout.config.mjs --host 127.0.0.1 --port "${PORT}"
)"
echo "$ui_pid" >>"$PIDS"

wait_for_port "$API_PORT" 60
wait_for_port "$PORT" 60