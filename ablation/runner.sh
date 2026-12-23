#!/usr/bin/env bash
# Prepare an isolated worktree for one ablation replicate.
# Usage: ablation/runner.sh <A|B|C> <replicate>
set -euo pipefail
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
COND="${1:?A|B|C}"
REP="${2:?replicate id}"
NAME="ablation-${COND,,}-r${REP}-2084"
WT="$(cd "$ROOT/.." && pwd)/odmrp-python-prototype-${NAME}"

git -C "$ROOT" worktree remove --force "$WT" 2>/dev/null || true
rm -rf "$WT"
git -C "$ROOT" worktree add -B "cursor/${NAME}" "$WT" HEAD
bash "$ROOT/scripts/ablation-apply-condition.sh" "$COND" "$WT"

mkdir -p "$WT/ablation/results"
printf '%s\n' "$COND" > "$WT/ablation/results/CONDITION.txt"
printf '%s\n' "$REP" > "$WT/ablation/results/REPLICATE.txt"
echo "$WT"
