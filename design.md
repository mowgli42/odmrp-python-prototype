# Design

## Architecture (one glance)

Svelte UI ↔ FastAPI (SimulationEngine, NodeHost, EventBus) ↔ per-node `ODMRPNode` implementations. Simulator owns transmission, time, and tracing.

## Key decisions

### Single-process simulation
**Choice**: One Python process for all nodes and topology.
**Reason**: Deterministic tests and trivial WebSocket push. Roadmap: `odmrp-faw`, `odmrp-32m`.

### Distance-based connectivity
**Choice**: Symmetric unit-disk neighbors (distance ≤ range).
**Reason**: Matches classic MANET papers and the UI.

### Soft-state timers with simulation clock
**Choice**: All protocol timers advance on the simulation clock, not wall-clock.
**Reason**: Deterministic, fast tests. Defaults: `ProtocolParams` in `odmrp_sim.model.params` (enforced by unit tests).

### ADR-001 — Canonical identifiers
**Choice**: `NodeId = int`; `GroupId = str`; one per-source `uint32` sequence space with RFC 1982 freshness (`odmrp_sim.protocol.seqnum`).
**Reason**: Shared counter matches the draft's "Join Query is a data packet with a header". Bead `odmrp-e47`.

### ADR-002 — Join Query piggyback
**Choice**: Hybrid: piggyback JQ on queued data; else standalone empty-payload JQ. Trace `kind=JOIN_QUERY` with `piggybacked: bool`.
**Reason**: Matches draft §3.1 / ns-2 style. Bead `odmrp-4i9`.

### ADR-003 — Forwarding Group table scope
**Choice**: Key FG by `group` (default). Param `fg_scope: "group" | "source_group"`.
**Reason**: Draft §3.6.2. Bead `odmrp-1wq`.

### ADR-004 — Join Reply table form
**Choice**: JR is a table of `(Sender, NextHop[, RET])` with R/F flags; intermediate nodes rebuild and broadcast once per refresh when new.
**Reason**: Required for multi-source. Bead `odmrp-3fq`.

### ADR-005 — ODMRPNode interface
**Choice**: Time-driven, pure-output protocol; simulator owns TX and tracing. Normative surface: `odmrp_sim.protocol.interface.ODMRPNode` (seven ops). Same ops are the NDJSON IPC contract.
**Reason**: External C++/Rust nodes need explicit time/timers. Bead `odmrp-e7x`.

### ADR-006 — Trace / event schema v1
**Choice**: JSON-lines envelope `t, seq, node, kind` with kinds `tx|rx|drop|state.*|timer|deliver|transfer|topology|sim`. Order key `(t, seq)`.
**Reason**: One event surface for UI, tests, and multi-impl diffs. Bead `odmrp-0e3`.

### ADR-007 — Frontend rendering
**Choice**: Svelte 5 + plain SVG. Do **not** use vis-network. Graph is dumb; positions come from the WebSocket store.
**Reason**: Simulator owns positions. Bead `odmrp-4z9`.

## Messaging

Text = one (or few) packets. Files = fixed-size chunks (`ProtocolParams.chunk_size`) with transfer-id / index / total.

## Out of scope (beads)

Unidirectional links, JR aggregation, mobility prediction, full RFC 5444, multi-machine deploy — see `bd list --parent odmrp-azt`.
