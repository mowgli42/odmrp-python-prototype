# Agent instructions

## Shell

Use non-interactive flags so the agent cannot hang on prompts: `cp -f`, `mv -f`, `rm -f` / `rm -rf`, `ssh -o BatchMode=yes`, `scp -o BatchMode=yes`, `apt-get -y`.

## Task tracking

Run `bd prime` for Beads workflow. Do not treat `.beads/issues.jsonl` as the source of truth.

## Domain

Protocol defaults and the ODMRPNode surface live in code (`odmrp_sim.model.params.ProtocolParams`, `odmrp_sim.protocol.interface.ODMRPNode`). ADR judgment calls: `design.md`. Executable scenarios: `backend/tests/bdd/features/`. Open goals: `bd list --parent odmrp-azt`.
