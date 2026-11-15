#!/usr/bin/env python3
"""Aggregate ODMRP JSONL traces into summary.json for report plot mockups.

Inspired by LOS-calc_ADS-B metric panels / range-sensitivity / connection graphs.
"""

from __future__ import annotations

import argparse
import collections
import json
import math
import re
from pathlib import Path

from odmrp_sim.services.messaging import MessagingService
from odmrp_sim.services.scenarios import load_scenario, script_horizon
from odmrp_sim.sim.engine import SimulationEngine

ROOT = Path(__file__).resolve().parent
DATA = ROOT / "data"
REPO = ROOT.parents[1]
SCEN = REPO / "scenarios"

MID_RE = re.compile(r'"message_id"\s*:\s*"([^"]+)')


def load_events(path: Path) -> list[dict]:
    events: list[dict] = []
    with path.open() as f:
        for line in f:
            line = line.strip()
            if not line:
                continue
            events.append(json.loads(line))
    return events


def _links_from_positions(positions: dict[int, dict], radio_range: float) -> list[list[int]]:
    ids = sorted(positions)
    links: list[list[int]] = []
    for i, a in enumerate(ids):
        pa = positions[a]
        for b in ids[i + 1 :]:
            pb = positions[b]
            if math.hypot(pa["x"] - pb["x"], pa["y"] - pb["y"]) <= radio_range:
                links.append([a, b])
    return links


def summarize(name: str, events: list[dict], radio_range: float = 130.0) -> dict:
    kinds = collections.Counter(e["kind"] for e in events)
    pkt_tx: collections.Counter[str] = collections.Counter()
    drops: collections.Counter[str] = collections.Counter()
    app_delivers: collections.Counter[str] = collections.Counter()
    tmax = max((float(e["t"]) for e in events), default=0.0)
    buckets = max(1, math.ceil(tmax) + 1)
    series = {k: [0] * buckets for k in ("tx", "rx", "drop", "deliver", "state.fg")}
    positions: dict[int, dict] = {}
    fg_nodes: set[int] = set()
    members: set[int] = set()
    jq_tx = data_tx = jr_tx = 0
    msg_first_tx: dict[str, dict] = {}
    msg_delivers: dict[str, list] = collections.defaultdict(list)
    hop_counts: collections.Counter[int] = collections.Counter()
    degree: collections.Counter[int] = collections.Counter()

    active_fg: dict[int, float] = {}
    fg_count_series = [0] * buckets

    for e in events:
        t = float(e["t"])
        b = min(int(t), buckets - 1)
        k = e["kind"]
        if k in series:
            series[k][b] += 1

        if k == "topology" and e.get("op") == "add" and "pos" in e:
            positions[int(e["a"])] = e["pos"]
        elif k == "topology" and e.get("op") == "move" and "pos" in e:
            positions[int(e["a"])] = e["pos"]

        if k == "tx":
            pkt = e.get("packet") or {}
            pk = str(pkt.get("kind", "?"))
            pkt_tx[pk] += 1
            if pk == "JOIN_QUERY" or pkt.get("join_query"):
                jq_tx += 1
            if pk == "DATA":
                data_tx += 1
            if pk == "JOIN_REPLY":
                jr_tx += 1
            hop = pkt.get("hop_count")
            if hop is not None:
                hop_counts[int(hop)] += 1
            preview = pkt.get("payload_preview") or ""
            m = MID_RE.search(preview)
            if m and m.group(1) not in msg_first_tx:
                msg_first_tx[m.group(1)] = {
                    "t": t,
                    "source": e["node"],
                    "group": pkt.get("group"),
                    "kind": pk,
                }

        if k == "drop":
            drops[str(e.get("reason", "?"))] += 1

        if k == "deliver":
            app_delivers[str(e.get("app_kind") or "unknown")] += 1
            mid = e.get("message_id")
            if mid:
                msg_delivers[mid].append(
                    {
                        "t": t,
                        "node": e["node"],
                        "group": e.get("group"),
                        "app_kind": e.get("app_kind"),
                    }
                )

        if k == "state.fg":
            op = e.get("op")
            node = int(e["node"])
            if op == "set":
                fg_nodes.add(node)
                active_fg[node] = float(e.get("expires_at") or (t + 9.0))
            elif op in ("clear", "expire"):
                active_fg.pop(node, None)
            expired = [n for n, ex in active_fg.items() if ex <= t]
            for n in expired:
                active_fg.pop(n, None)
            fg_count_series[b] = len(active_fg)

        if k == "state.member":
            member = e.get("member")
            if member is None or member is True:
                if e.get("op") in (None, "join", "set"):
                    members.add(int(e["node"]))

    last_fg = 0
    for i in range(buckets):
        if fg_count_series[i]:
            last_fg = fg_count_series[i]
        else:
            fg_count_series[i] = last_fg

    links = _links_from_positions(positions, radio_range)
    for a, b_ in links:
        degree[a] += 1
        degree[b_] += 1

    def _resolve_origin(mid: str) -> dict | None:
        if mid in msg_first_tx:
            return msg_first_tx[mid]
        # Truncated payload_preview may store a prefix of the UUID.
        for key, origin in msg_first_tx.items():
            if mid.startswith(key) or key.startswith(mid):
                return origin
        return None

    latencies = []
    for mid, arrivals in msg_delivers.items():
        origin = _resolve_origin(mid)
        if not origin:
            continue
        for a in arrivals:
            latencies.append(
                {
                    "message_id": mid[:8],
                    "receiver": a["node"],
                    "latency_ms": round((a["t"] - origin["t"]) * 1000.0, 3),
                    "group": a.get("group"),
                    "app_kind": a.get("app_kind"),
                    "t_deliver": a["t"],
                }
            )

    n = max(1, len(positions))
    density = (2.0 * len(links)) / (n * (n - 1)) if n > 1 else 0.0
    originates = max(1, len(msg_first_tx))

    return {
        "scenario": name,
        "radio_range": radio_range,
        "tmax": tmax,
        "event_count": len(events),
        "kinds": dict(kinds),
        "packet_tx_by_kind": dict(pkt_tx),
        "jq_tx": jq_tx,
        "jr_tx": jr_tx,
        "data_tx": data_tx,
        "drops": dict(drops),
        "drop_total": int(sum(drops.values())),
        "delivers_by_app": dict(app_delivers),
        "deliver_total": int(sum(app_delivers.values())),
        "fg_nodes_seen": sorted(fg_nodes),
        "member_nodes_seen": sorted(members),
        "positions": {str(k): v for k, v in positions.items()},
        "links": links,
        "node_degree": {str(k): v for k, v in sorted(degree.items())},
        "avg_degree": round(sum(degree.values()) / max(1, len(degree)), 3),
        "graph_density": round(density, 4),
        "series": {**series, "fg_count": fg_count_series},
        "bucket_seconds": 1.0,
        "latencies": latencies,
        "hop_count_tx": {str(k): v for k, v in sorted(hop_counts.items())},
        "tx_amplification_per_message": round(data_tx / originates, 3) if data_tx else 0.0,
        "message_count": len(msg_first_tx),
        "unique_receivers": sorted({a["node"] for arr in msg_delivers.values() for a in arr}),
    }


def range_sensitivity(scenario: str = "basic-mesh") -> list[dict]:
    path = SCEN / f"{scenario}.yaml"
    results: list[dict] = []
    for r in range(60, 241, 20):
        eng = SimulationEngine()
        msg = MessagingService(eng)
        data = load_scenario(eng, path, msg)
        eng.topology.default_range = float(r)
        for node in eng.topology.nodes.values():
            node.range = float(r)
        eng.topology._recompute()  # noqa: SLF001 — intentional for sweep
        until = script_horizon(data) + 0.5
        eng.run_until(until)
        links = list(eng.topology.links())
        n = max(1, len(eng.topology.nodes))
        density = (2.0 * len(links)) / (n * (n - 1)) if n > 1 else 0.0
        delivered = sorted({e.node for e in eng.bus.ring if e.kind == "deliver"})
        fg = sorted({e.node for e in eng.bus.ring if e.kind == "state.fg"})
        tx = sum(1 for e in eng.bus.ring if e.kind == "tx")
        drops = sum(1 for e in eng.bus.ring if e.kind == "drop")
        expect = set((data.get("expect") or {}).get("delivered_to") or [])
        success = 1.0 if expect and expect.issubset(set(delivered)) else (0.5 if delivered else 0.0)
        if not expect:
            success = 1.0 if delivered else 0.0
        results.append(
            {
                "range": r,
                "links": len(links),
                "graph_density": round(density, 4),
                "delivered_to": delivered,
                "deliver_count": sum(1 for e in eng.bus.ring if e.kind == "deliver"),
                "fg_nodes": fg,
                "fg_count": len(fg),
                "tx": tx,
                "drops": drops,
                "delivery_success": success,
            }
        )
    return results


def oms_metrics_from_summary(s: dict) -> dict:
    """Mirror GET /api/oms-sa/metrics fields for report panels."""
    status = s["delivers_by_app"].get("oms_status", 0)
    position = s["delivers_by_app"].get("oms_position", 0)
    active = s.get("member_nodes_seen") or []
    n = max(1, len(active))
    return {
        "group": "oms.sa",
        "active_nodes": active,
        "offer_msgs_per_s": round(n * (1 / 20 + 1 / 5), 4),
        "jq_tx": s["jq_tx"],
        "data_tx": s["data_tx"],
        "dup_drops": s["drops"].get("duplicate", 0),
        "not_fg_drops": s["drops"].get("not_fg", 0),
        "delivers_oms_status": status,
        "delivers_oms_position": position,
        "expected_peer_pairs": n * (n - 1),
        "tx_amplification_data_per_originate": s["tx_amplification_per_message"],
    }


def main() -> None:
    p = argparse.ArgumentParser()
    p.add_argument("--out", type=Path, default=DATA / "summary.json")
    args = p.parse_args()

    scenarios = {
        "basic-mesh": 130.0,
        "markov-mesh": 130.0,
        "overlay-mesh": 130.0,
        "oms-sa-mesh": 130.0,
        "dynamic-mesh": 130.0,
    }
    runs = {}
    for name, rng in scenarios.items():
        path = DATA / f"{name}.jsonl"
        if not path.exists():
            continue
        runs[name] = summarize(name, load_events(path), radio_range=rng)

    summary = {
        "generated_for": "ODMRP run report plot mockups",
        "layout_inspiration": "LOS-calc_ADS-B (metrics grid, range sensitivity, D3 force graph, distribution bars)",
        "runs": runs,
        "range_sensitivity_basic_mesh": range_sensitivity("basic-mesh"),
        "oms_sa_metrics": oms_metrics_from_summary(runs["oms-sa-mesh"]) if "oms-sa-mesh" in runs else {},
        "comparison": {
            "scenarios": list(runs),
            "event_counts": {k: v["event_count"] for k, v in runs.items()},
            "deliver_totals": {k: v["deliver_total"] for k, v in runs.items()},
            "drop_totals": {k: v["drop_total"] for k, v in runs.items()},
            "jq_tx": {k: v["jq_tx"] for k, v in runs.items()},
            "data_tx": {k: v["data_tx"] for k, v in runs.items()},
            "graph_density": {k: v["graph_density"] for k, v in runs.items()},
        },
    }
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps(summary, indent=2))
    print(f"wrote {args.out} runs={list(runs)} range_pts={len(summary['range_sensitivity_basic_mesh'])}")


if __name__ == "__main__":
    main()
