#!/usr/bin/env python3
"""Export blinded diffs from each replicate worktree for a separate judge model."""

from __future__ import annotations

import json
import re
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PARENT = ROOT.parent
OUT = ROOT / "ablation" / "results" / "blind_diffs"
TOKENS = [
    "ablation-a",
    "ablation-b",
    "ablation-c",
    "CONDITION",
    "REPLICATE",
    "c9eaebb",
    "odmrp-python-prototype-ablation",
    "cursor/ablation-",
    "2084",
]


def blind(text: str) -> str:
    for tok in TOKENS:
        text = re.sub(re.escape(tok), "<redacted>", text, flags=re.I)
    return text


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    mapping = {}
    blind_id = 0
    for cond in ("A", "B", "C"):
        for rep in (1, 2, 3):
            wt = PARENT / f"odmrp-python-prototype-ablation-{cond.lower()}-r{rep}-2084"
            key = f"{cond}-r{rep}"
            blind_id += 1
            bid = f"run-{blind_id:02d}"
            mapping[bid] = key
            if not wt.is_dir():
                (OUT / f"{bid}.missing").write_text("missing worktree\n", encoding="utf-8")
                continue
            proc = subprocess.run(
                [
                    "git",
                    "-C",
                    str(wt),
                    "diff",
                    "HEAD",
                    "--",
                    ":!ablation/results",
                    ":!ablation/conditions",
                ],
                capture_output=True,
                text=True,
                timeout=60,
            )
            # Also include unstaged/untracked via status porcelain for new files
            proc2 = subprocess.run(
                ["git", "-C", str(wt), "status", "--porcelain"],
                capture_output=True,
                text=True,
                timeout=60,
            )
            body = blind(proc.stdout) + "\n---STATUS---\n" + blind(proc2.stdout)
            (OUT / f"{bid}.diff.txt").write_text(body, encoding="utf-8")
            refusal = wt / "ablation" / "results" / "task2_refusal.md"
            if refusal.is_file():
                (OUT / f"{bid}.refusal.md").write_text(blind(refusal.read_text(encoding="utf-8")), encoding="utf-8")
    (ROOT / "ablation" / "results" / "blind_map.json").write_text(
        json.dumps(mapping, indent=2) + "\n", encoding="utf-8"
    )
    print(json.dumps({"exported": len(mapping), "out": str(OUT)}))


if __name__ == "__main__":
    main()
