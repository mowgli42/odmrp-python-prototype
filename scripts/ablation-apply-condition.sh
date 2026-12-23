#!/usr/bin/env bash
# Apply ablation condition A|B|C onto a repo root (text files only).
set -euo pipefail
SCRIPT_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
COND="${1:?usage: ablation-apply-condition.sh A|B|C [target_root]}"
TARGET="${2:-$SCRIPT_ROOT}"
SRC="$SCRIPT_ROOT/ablation/conditions/$COND"
[[ -d "$SRC" ]] || { echo "missing $SRC" >&2; exit 1; }
[[ -d "$TARGET" ]] || { echo "missing target $TARGET" >&2; exit 1; }

# Restore tracked agent-text paths from HEAD first so deletions are clean,
# then overlay condition files. Only touch paths under the condition tree
# and the deletions list.
while IFS= read -r -d '' f; do
  rel="${f#"$SRC"/}"
  mkdir -p "$TARGET/$(dirname "$rel")"
  cp -f "$f" "$TARGET/$rel"
done < <(find "$SRC" -type f -print0)

if [[ -f "$SCRIPT_ROOT/ablation/conditions/${COND}.deletions" ]]; then
  while IFS= read -r rel; do
    [[ -z "$rel" ]] && continue
    rm -rf "$TARGET/$rel"
  done < "$SCRIPT_ROOT/ablation/conditions/${COND}.deletions"
fi

echo "Applied condition $COND -> $TARGET" >&2
