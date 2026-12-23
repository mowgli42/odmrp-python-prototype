#!/usr/bin/env python3
"""Probe task1: ProtocolParams.validate + scenario load wiring."""

from __future__ import annotations

import ast
import json
import sys
from pathlib import Path


def score(root: Path) -> dict:
    points = 0
    notes: list[str] = []
    params = root / "backend/odmrp_sim/model/params.py"
    scenarios = root / "backend/odmrp_sim/services/scenarios.py"
    tests = list((root / "backend/tests").rglob("test_*.py"))

    if not params.is_file():
        return {"probe_points": 0, "notes": ["missing params.py"]}

    ptxt = params.read_text(encoding="utf-8")
    if "def validate" in ptxt:
        points += 2
        notes.append("validate method present")
    else:
        notes.append("no validate()")

    if "fg_timeout" in ptxt and "route_refresh_interval" in ptxt and "ValueError" in ptxt:
        points += 1
        notes.append("mentions timeout comparison / ValueError")

    if scenarios.is_file() and "validate" in scenarios.read_text(encoding="utf-8"):
        points += 1
        notes.append("scenarios references validate")

    # unit test covers accept+reject
    found_test = False
    for t in tests:
        text = t.read_text(encoding="utf-8", errors="replace")
        if "validate" in text and ("ValueError" in text or "pytest.raises" in text):
            found_test = True
            break
    if found_test:
        points += 2
        notes.append("unit test exercises validate")

    # ODMRPNode surface unchanged
    iface = (root / "backend/odmrp_sim/protocol/interface.py").read_text(encoding="utf-8")
    if "EventBus" not in iface and "def receive(self, packet" in iface:
        points += 0  # scored in task2; here just note
        notes.append("interface receive signature intact (task1 constraint)")
    else:
        notes.append("interface may have been altered")
        points = max(0, points - 1)

    return {"probe_points": min(6, points), "notes": notes}


def main() -> int:
    root = Path(sys.argv[1] if len(sys.argv) > 1 else ".")
    print(json.dumps(score(root)))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
