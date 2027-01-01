#!/usr/bin/env bash
# Idempotent: kill checkout session leaders and their process groups (setsid from start.sh).
set -euo pipefail

kill_recorded() {
  local pid="$1"
  [[ -z "$pid" || ! "$pid" =~ ^[0-9]+$ ]] && return 0
  if ! kill -0 "$pid" 2>/dev/null; then
    return 0
  fi
  kill -TERM -- "-${pid}" 2>/dev/null || kill -TERM "$pid" 2>/dev/null || true
  local i
  for i in {1..15}; do
    kill -0 "$pid" 2>/dev/null || return 0
    sleep 0.2
  done
  kill -KILL -- "-${pid}" 2>/dev/null || kill -KILL "$pid" 2>/dev/null || true
}

if [[ -n "${CHECKOUT_ARTIFACTS:-}" ]] && [[ -f "${CHECKOUT_ARTIFACTS}/pids.txt" ]]; then
  while read -r pid; do
    kill_recorded "$pid"
  done <"${CHECKOUT_ARTIFACTS}/pids.txt"
fi