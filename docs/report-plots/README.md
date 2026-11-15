# ODMRP run-report plot mockups

Proposal for **post-run report figures** — a series of D3 plots generated from each headless scenario trace, styled after [LOS-calc_ADS-B](../../../LOS-calc_ADS-B) (metrics grid, range-sensitivity dual axis, distribution bars, connection graph).

These are **static mockups** under `pages/`, driven by aggregated JSON from real `odmrp_sim.cli` traces. They are not yet wired into the Svelte UI.

## Quick view

```bash
# regenerate traces + summary
cd backend && PYTHONPATH=. python3 -m odmrp_sim.cli basic-mesh --until 46 --trace ../docs/report-plots/data/basic-mesh.jsonl
# …repeat for markov/overlay/oms-sa/dynamic as needed…
PYTHONPATH=backend python3 docs/report-plots/aggregate.py

# browse
cd docs/report-plots && python3 -m http.server 8765 --bind 127.0.0.1
# open http://127.0.0.1:8765/pages/
```

| # | Figure | Page | Screenshot |
|---|---|---|---|
| 00 | Full scrollable report | [`pages/index.html`](pages/index.html) | [`screenshots/00-full-report.png`](screenshots/00-full-report.png) |
| 01 | Run overview KPIs | [`pages/01-overview.html`](pages/01-overview.html) | [`screenshots/01-overview.png`](screenshots/01-overview.png) |
| 02 | Topology & FG mesh | [`pages/02-topology.html`](pages/02-topology.html) | [`screenshots/02-topology.png`](screenshots/02-topology.png) |
| 03 | Traffic timeline | [`pages/03-traffic-timeline.html`](pages/03-traffic-timeline.html) | [`screenshots/03-traffic-timeline.png`](screenshots/03-traffic-timeline.png) |
| 04 | Packet / drop distribution | [`pages/04-packet-distribution.html`](pages/04-packet-distribution.html) | [`screenshots/04-packet-distribution.png`](screenshots/04-packet-distribution.png) |
| 05 | Delivery latency | [`pages/05-delivery.html`](pages/05-delivery.html) | [`screenshots/05-delivery.png`](screenshots/05-delivery.png) |
| 06 | Range sensitivity | [`pages/06-range-sensitivity.html`](pages/06-range-sensitivity.html) | [`screenshots/06-range-sensitivity.png`](screenshots/06-range-sensitivity.png) |
| 07 | OMS SA health | [`pages/07-oms-sa.html`](pages/07-oms-sa.html) | [`screenshots/07-oms-sa.png`](screenshots/07-oms-sa.png) |
| 08 | Cross-scenario compare | [`pages/08-scenario-compare.html`](pages/08-scenario-compare.html) | [`screenshots/08-scenario-compare.png`](screenshots/08-scenario-compare.png) |

## LOS-calc → ODMRP mapping

| LOS-calc_ADS-B | ODMRP report figure |
|---|---|
| Coverage / connectivity / geographic metrics grid | Mesh health / traffic / outcomes KPI panels |
| Connection distribution bars | Packet-kind + drop-reason bars |
| D3 force connection graph | D3 **positioned** topology (ADR-007: simulator owns coords) |
| Range sensitivity (links + density vs range) | Radio-range sweep of basic-mesh links / density / delivery success |
| Multi-hop connectivity curve | Delivery latency histogram + mean latency by receiver |
| Live status strip | Run overview KPI strip (events, deliveries, FG, density) |

## Results (from this generation)

### 01 — Run overview (`basic-mesh`)

![01 overview](screenshots/01-overview.png)

**Result:** 97 trace events over 46 s. Mesh forms with FG `{1,3}`, members `{3,5}`, graph density 0.4 (6 links / 6 nodes). 12 Join Query TX and 3 Join Reply TX; DATA TX is 0 because scripted text is piggybacked on JQ (ADR-002). 2 deliveries to receivers 3 and 5; 14 duplicate drops from bidirectional echoes.

### 02 — Topology & forwarding mesh

![02 topology](screenshots/02-topology.png)

**Result:** Classic 6-node ring at range 130. Source 0’s dashed range circle reaches neighbors 1 and 2. Amber mesh chords follow FG-adjacent links toward members 3 and 5. Encoding matches `docs/mockups` network-view legend (source square, member ring, FG halo).

### 03 — Traffic timeline

![03 traffic](screenshots/03-traffic-timeline.png)

**Result:** Event-rate stack shows Join Query / flood bursts near scripted injects, with RX and duplicate-drop tails. FG-size series rises when Join Replies set soft state and holds across refresh heartbeats.

### 04 — Packet & drop distribution

![04 packets](screenshots/04-packet-distribution.png)

**Result:** Side-by-side basic-mesh vs oms-sa-mesh. basic-mesh is JQ/JR-only (piggyback). oms-sa-mesh shows substantial pure DATA (108) after `mesh_established`, plus elevated duplicate drops (275) and some `not_fg` (15) under multi-source SA.

### 05 — Delivery latency

![05 delivery](screenshots/05-delivery.png)

**Result:** basic-mesh text arrives in 2–3 ms (hop_delay 1 ms × path length). oms-sa-mesh yields 119 deliver samples; mean latency stays on the order of a few milliseconds, with per-receiver means reflecting hop distance in the overlay ring.

### 06 — Range sensitivity

![06 range](screenshots/06-range-sensitivity.png)

**Result:** Direct LOS-calc analogue. Below range ~100 the ring is disconnected (0–2 links, no delivery). At 140+, expected receivers `{3,5}` succeed (delivery_success=1) with FG present. Higher ranges densify the graph (density → ~0.93) and increase duplicate drops as more neighbors rebroadcast.

### 07 — OMS SA health

![07 oms](screenshots/07-oms-sa.png)

**Result:** Five publishers offer ~1.25 msgs/s (status@20 s + position@5 s). Trace shows 185 JQ / 108 DATA TX, 29 status + 90 position local delivers, FG seen `{0,1,3}`. Duplicate drops dominate suppression; `not_fg` remains small — consistent with ADR-008 pure-DATA after mesh establishment.

### 08 — Cross-scenario comparison

![08 compare](screenshots/08-scenario-compare.png)

**Result:** oms-sa-mesh dominates event volume (1790) and DATA TX. markov-mesh elevates drops under link flaps. dynamic-mesh is topology-heavy from mobility. basic/overlay stay compact demos for messaging proof.

## Layout for a future exporter

Suggested pipeline (not implemented here):

1. `odmrp_sim.cli <scenario> --trace traces/<run>.jsonl`
2. `aggregate.py` → `summary.json` (+ optional per-run PNG via headless Chromium)
3. Attach figure set to DEMO / design reviews / OpenSpec change evidence

Bead opportunity: “post-run report plots” (export endpoint or CLI beside `/api/trace/download`).

## Files

| Path | Role |
|---|---|
| `aggregate.py` | JSONL → `data/summary.json` + range sweep |
| `data/*.jsonl` | Headless traces for this mockup generation |
| `data/summary.json` | Chart input |
| `pages/*.html` | D3 mockup displays |
| `pages/shared.css` | LOS-calc-inspired dark theme |
| `pages/shared.js` | D3 bar / line / stack / topology / histogram helpers |
| `screenshots/*.png` | Captured figures for docs |
| `capture_screenshots.mjs` | Re-capture helper (system Chromium) |
