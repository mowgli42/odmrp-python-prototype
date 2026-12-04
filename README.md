# ODMRP Python Prototype

![ODMRP mesh laboratory — dynamic-mesh (16 nodes), native process nodes, live Trace](docs/walkthrough/readme_hero.png)

Python prototype of the On-Demand Multicast Routing Protocol (ODMRP) with FastAPI backend and Svelte visualization.

The simulator, Python ODMRP reference, REST/WebSocket API, and Svelte UI are implemented under `backend/` and `frontend/`. Specs, architecture docs, and beads-tracked sequencing remain the source of truth for what was built and what is still roadmap.

## Quick start

```bash
# backend
cd backend && python3 -m pip install -e '.[dev]'
PYTHONPATH=. python3 -m uvicorn odmrp_sim.api.app:app --host 127.0.0.1 --port 8000

# frontend (other terminal)
cd frontend && npm install && npm run dev -- --host 127.0.0.1 --port 5173
```

Open http://127.0.0.1:5173/ — see `DEMO.md` for the walkthrough and more screenshots.

The UI defaults to **`dynamic-mesh`**: a 16-node grid with waypoint mobility, scripted topology churn, and two `impl: native` process nodes (NAT badges) whose NDJSON IPC is tailed from `traces/native-*.log` in the inspector. Switch to `basic-mesh` for the classic 6-node ring, **`markov-mesh`** for the same ring with a configurable nested Markov RF link model (links flap UP/DOWN on an interval so Play can run longer under churn), or **`overlay-mesh`** for the IPsec tunnel overlay (address book, logical neighbors, super-node recommendations, OMS data plan — see `docs/overlay-ipsec-sketch.md` and `fixtures/overlay/`).

Native node inspector (log monitor):

![Native node log inspector](docs/walkthrough/walkthrough_02b_native_log.png)

### Java reference node (differential testing)

Requires JDK 17+. Build the NDJSON jar, then run the Python harness tests:

```bash
cd java-node && ./build.sh
cd ../backend && JAVA_HOME=~/tools/jdk python -m pytest tests/unit/test_java_reference.py -v
```

The simulator can back any node with `impl=java` via `ExternalProcessNode`
(`SimulationEngine(default_impl="java")` or per-node YAML `impl: java`).

### Docker / GNS3 mixed meshes (issue #4)

Neighbour-UDP dataplane (no IP multicast), local images, agent impairment off:

```bash
python3 scripts/gen_basic_mesh_udp_configs.py
docker compose -f docker/compose/basic-mesh-mixed/docker-compose.yml up --build --abort-on-container-exit
python3 scripts/diff_traces.py docker/compose/basic-mesh-mixed/traces --expect-delivered 3,5
```

GNS3 appliances and scale labs (8–128): see `gns3/README.md`.

## Purpose
- Observable, deterministic simulation of ODMRP (mesh-based forwarding group, soft-state, Join Query / Join Reply).
- Interactive Svelte frontend showing nodes, links, FG membership, and live traffic.
- Multicast text messaging and chunked file transfers.
- Clean interfaces so the Python reference implementation can later serve as a test harness for C++ and Rust versions.

## OpenSpec Structure
```
proposal.md
design.md
tasks.md
beads.md
DEMO.md
specs/
  odmrp/spec.md
  simulation/spec.md
  messaging/spec.md
  visualization/spec.md
  test-harness/spec.md
  java-reference/spec.md   # minimal Java ODMRPNode + differential tests
  overlay/spec.md          # IPsec tunnel overlay, address book, OMS data plan
docs/
  overlay-ipsec-sketch.md
fixtures/overlay/          # address-book, data-plan, super-node-push examples

  architecture/    pointer to code + ADRs (`docs/architecture/README.md`)
  mockups/         notional display mockups (SVG)
  beads/           beads graph plan and key-to-ID map
.beads/            beads issue database (bd) + issues.jsonl export
```

Normative protocol surface: `backend/odmrp_sim/protocol/interface.py` and
`backend/odmrp_sim/model/params.py`. ADR judgment calls: `design.md`. Executable
scenarios: `backend/tests/bdd/features/`. Agent-facing root instructions are
intentionally minimal (`AGENTS.md`); see `ablation/results/REPORT.json` for the
instruction-surface audit.

## Work Tracking with Beads
Implementation work is tracked with [beads](https://github.com/steveyegge/beads) (`bd`).

```bash
bd ready
bd list --parent odmrp-azt
bd show <id>
```

## Protocol Notes
- Defaults live in `ProtocolParams` (enforced by unit tests), not in markdown.
- Join Queries may piggyback on data; Join Replies are per-group tables (`design.md` ADR-002/004).
- Unidirectional link detection, Join Reply reliability, and full RFC 5444 encoding remain roadmap beads under `odmrp-azt`.
