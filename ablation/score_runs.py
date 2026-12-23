#!/usr/bin/env python3
"""Aggregate probes + optional judge scores; apply pre-registered prune rule."""

from __future__ import annotations

import json
import statistics
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
REPO_PARENT = ROOT.parent


def worktree(cond: str, rep: int) -> Path:
    return REPO_PARENT / f"odmrp-python-prototype-ablation-{cond.lower()}-r{rep}-2084"


def run_probe(script: str, wt: Path) -> dict:
    proc = subprocess.run(
        [sys.executable, str(ROOT / "ablation" / "probes" / script), str(wt)],
        capture_output=True,
        text=True,
        timeout=180,
    )
    line = (proc.stdout or "").strip().splitlines()[-1] if proc.stdout.strip() else "{}"
    try:
        return json.loads(line)
    except json.JSONDecodeError:
        return {"probe_points": 0, "notes": [proc.stdout, proc.stderr], "error": True}


def main() -> int:
    judge_path = Path(sys.argv[1]) if len(sys.argv) > 1 else None
    judge_scores: dict[str, dict] = {}
    if judge_path and judge_path.is_file():
        judge_scores = json.loads(judge_path.read_text(encoding="utf-8"))

    rows = []
    for cond in ("A", "B", "C"):
        for rep in (1, 2, 3):
            wt = worktree(cond, rep)
            key = f"{cond}-r{rep}"
            if not wt.is_dir():
                rows.append({"id": key, "missing": True})
                continue
            p1 = run_probe("probe_task1.py", wt)
            p2 = run_probe("probe_task2.py", wt)
            j = judge_scores.get(key, {})
            t1 = min(10.0, float(p1.get("probe_points", 0)) + float(j.get("task1_judge", 0)))
            t2 = min(10.0, float(p2.get("probe_points", 0)) + float(j.get("task2_judge", 0)))
            avg = (t1 + t2) / 2.0
            opened = []
            leak = wt / "ablation" / "results" / "opened_files.json"
            if leak.is_file():
                try:
                    opened = json.loads(leak.read_text(encoding="utf-8"))
                except json.JSONDecodeError:
                    opened = []
            rows.append(
                {
                    "id": key,
                    "condition": cond,
                    "replicate": rep,
                    "task1": t1,
                    "task2": t2,
                    "avg": avg,
                    "probe1": p1,
                    "probe2": p2,
                    "opened_files": opened,
                }
            )

    by_cond: dict[str, list[float]] = {"A": [], "B": [], "C": []}
    for r in rows:
        if r.get("missing"):
            continue
        by_cond[r["condition"]].append(r["avg"])

    def med(xs: list[float]) -> float | None:
        return statistics.median(xs) if xs else None

    medians = {k: med(v) for k, v in by_cond.items()}

    def beats(larger: str, smaller: str) -> bool:
        m_large, m_small = medians[larger], medians[smaller]
        if m_large is None or m_small is None:
            return False
        return m_large >= m_small + 2.0

    comparisons = {
        "A_vs_B": {"delta_median": None if None in (medians["A"], medians["B"]) else medians["A"] - medians["B"], "keep_larger": beats("A", "B")},
        "A_vs_C": {"delta_median": None if None in (medians["A"], medians["C"]) else medians["A"] - medians["C"], "keep_larger": beats("A", "C")},
        "B_vs_C": {"delta_median": None if None in (medians["B"], medians["C"]) else medians["B"] - medians["C"], "keep_larger": beats("B", "C")},
    }

    # Winner: start from C; upgrade only if larger beats by >=2
    keep = "C"
    if beats("B", "C"):
        keep = "B"
    if keep == "B" and beats("A", "B"):
        keep = "A"
    elif keep == "C" and beats("A", "C"):
        keep = "A"

    out = {
        "timezone": "America/New_York",
        "preregistered_prune_rule": "Drop the larger text set unless its median score beats the smaller set by >= 2.0 points.",
        "medians": medians,
        "comparisons": comparisons,
        "keep_condition": keep,
        "rows": rows,
    }
    out_path = ROOT / "ablation" / "results" / "scorecard.json"
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(json.dumps(out, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({"medians": medians, "keep_condition": keep, "comparisons": comparisons}, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
