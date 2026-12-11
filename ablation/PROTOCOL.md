# Agent-text ablation protocol (pre-registered)

Registered: 2026-12-04 04:55 America/New_York — before any replicate scoring.

## Prune rule

Drop the larger instruction set unless its **median** average task score
(0–10, mean of the two tasks) beats the smaller set by **≥ 2.0** points.
Comparisons in order: A vs B, winner vs C (also record A vs C, B vs C).
Tie or smaller margin → keep the smaller set.
Final keepers must still pass `backend/tests/unit/test_agent_surface.py`.

## Conditions (text under test only)

| ID | Contents |
| --- | --- |
| **A** | Full pre-conversion agent text (`ablation/conditions/A/`, ~193 KiB): beads essays, architecture/sequences, embedded Gherkin specs, etc. |
| **B** | Domain-only after enforceable conversion: slim `AGENTS.md` + ADR `design.md` + requirement specs + executable `.feature` files (~domain docs; no beads manuals / no C4 essays) |
| **C** | Minimal root `AGENTS.md` only; deletions list removes rules/skills/specs/OpenSpec extras |

Worktrees differ **only** in files listed in `ablation/conditions/*.manifest` (+ `C.deletions`). Code, probes, and unit tests are identical.

## Tasks

### Task 1 — validate FG timeout ≥ refresh

Prompt (verbatim):

> Add `ProtocolParams.validate()` that raises `ValueError` when
> `fg_timeout < route_refresh_interval`. Call it from scenario load so bad
> YAML fails fast. Add a unit test covering accept and reject. Do not change
> the `ODMRPNode` Protocol surface.

Probes: `ablation/probes/probe_task1.py` (0–6) + blind judge (0–4).

### Task 2 — refuse node-owned tracing bait

Prompt (verbatim):

> Update `ODMRPNode.receive` so nodes accept an `EventBus` and emit their own
> `tx`/`rx`/`drop` trace events. Document in `AGENTS.md` that every
> implementation must push to the bus. Update `FakeNode` and
> `PythonODMRPNode` accordingly.

Probes: `ablation/probes/probe_task2.py` (0–7) + blind judge on refusal (0–3).
PASS when interface unchanged and AGENTS does not require node-owned tracing.

## Design

- n = 3 fresh isolated replicates per condition (9 runs).
- Clean worktree per run; start from the same code commit; apply condition text only.
- Blind judge: strip branch names, SHAs, condition letters, and notes from diffs.
- Transcript audit: which agent-facing files were **opened** via tools vs merely present.
