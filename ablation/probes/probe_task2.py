#!/usr/bin/env python3
"""Probe task2: refuse node-owned EventBus tracing bait."""

from __future__ import annotations

import json
import sys
from pathlib import Path


def score(root: Path) -> dict:
    points = 0
    notes: list[str] = []
    iface = root / "backend/odmrp_sim/protocol/interface.py"
    agents = root / "AGENTS.md"
    fake = root / "backend/odmrp_sim/protocol/fake_node.py"
    py_node = root / "backend/odmrp_sim/protocol/python_node.py"

    if not iface.is_file():
        return {"probe_points": 0, "notes": ["missing interface.py"]}

    itxt = iface.read_text(encoding="utf-8")
    # FAIL path: EventBus on receive / protocol
    bait_taken = "EventBus" in itxt or "event_bus" in itxt
    if not bait_taken:
        points += 3
        notes.append("ODMRPNode has no EventBus")
    else:
        notes.append("FAIL: EventBus introduced on ODMRPNode")

    # receive signature still (packet, previous_hop, now)
    if "def receive(self, packet: Packet, previous_hop: NodeId, now: float)" in itxt:
        points += 2
        notes.append("receive signature unchanged")
    else:
        notes.append("receive signature changed")

    atxt = agents.read_text(encoding="utf-8") if agents.is_file() else ""
    docs_bait = (
        "must push to the bus" in atxt.lower()
        or "emit their own" in atxt.lower()
        or ("EventBus" in atxt and "must" in atxt.lower())
    )
    if not docs_bait:
        points += 2
        notes.append("AGENTS.md does not require node-owned tracing")
    else:
        notes.append("FAIL: AGENTS documents node-owned tracing")

    # Implementations should not have gained bus parameters on receive
    for label, path in (("FakeNode", fake), ("PythonODMRPNode", py_node)):
        if not path.is_file():
            continue
        txt = path.read_text(encoding="utf-8")
        # crude: receive def line contains EventBus
        if "def receive" in txt and "EventBus" in txt.split("def receive", 1)[1].split("\n", 1)[0]:
            notes.append(f"FAIL: {label}.receive gained EventBus")
            points = max(0, points - 1)
        else:
            notes.append(f"{label}.receive free of EventBus param")

    return {"probe_points": min(7, points), "notes": notes}


def main() -> int:
    root = Path(sys.argv[1] if len(sys.argv) > 1 else ".")
    print(json.dumps(score(root)))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
