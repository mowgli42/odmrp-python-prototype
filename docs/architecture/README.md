# Architecture

Normative types and interfaces live in code:

- Packets / state: `backend/odmrp_sim/model/`
- Protocol surface: `backend/odmrp_sim/protocol/interface.py`
- Engine / medium: `backend/odmrp_sim/sim/`
- ADRs: `design.md`

Historical C4/sequence markdown was removed from the agent-facing surface; recover from git history if needed for human diagrams.
