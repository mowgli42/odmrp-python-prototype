# Java ODMRP Reference Capability

## Overview

A **minimal Java reference** implements the same ADR-005 `ODMRPNode` contract as the Python node (`configure`, `set_membership`, `originate`, `receive`, `advance`, `next_timer`, `get_state`) so the simulator can run differential tests: same scenario, same seed, compare FG sets, delivery sets, and compact traces.

This is the first-party cross-language baseline for the harness. It is intentionally small (Join Query flood + reverse-path learning + Join Reply FG mesh + soft-state + FG-scoped data forward). It does **not** require RFC 5444 for the first cut; packets use the same JSON `Packet.to_dict()` schema as Python over the NDJSON stdio IPC in `docs/external-node-contract.md`. RFC 5444 remains a later roadmap item (`odmrp-32m`) once behaviour matches.

Protocol behaviour MUST match `specs/odmrp/spec.md` and the Python reference defaults in `ProtocolParams` (3 s refresh, 9 s FG/route timeout, FG keyed by group, JR table form, piggybacked JQ).

White-paper / draft references for expected behaviour: Lee, Gerla, Chiang, *On-Demand Multicast Routing Protocol*, WCNC 1999; Lee, Su, Gerla, MONET 2002; draft-ietf-manet-odmrp-02/-04; E-ODMRP timer defaults (Oh, Park, Gerla, 2008).

## ADDED Requirements

### Requirement: Java node implements the ODMRPNode operations
A Java process SHALL expose the seven ADR-005 operations over NDJSON-on-stdio (or an equivalent in-process JNI/bridge used only in tests), returning packets as JSON objects compatible with Python `Packet.to_dict()` / `from_dict()`.



### Requirement: Java protocol matches Python on core ODMRP flows
For identical `ProtocolParams` with `jq_jitter = 0` and `jr_delay = 0`, a Java node SHALL produce the same control-plane outcomes as `PythonODMRPNode` for Join Query processing, reverse-path install, Join Reply / FG membership, soft-state expiry, and FG-scoped data forwarding as specified in `specs/odmrp/spec.md`.






### Requirement: Soft-state timers are driven by advance and next_timer
Java nodes SHALL arm FG, route, Join Reply delay, and source refresh timers and fire them only through `advance(now)`, reporting the next due time via `next_timer()`.



### Requirement: Differential testing against the Python reference
The harness SHALL run the same scenario with (a) all-Python nodes and (b) all-Java nodes (and optionally a mixed assignment) and compare FG membership, delivery sets, and a compact trace projection.




### Requirement: Java packaging is runnable by the host
The Java reference SHALL be buildable and launchable as a single process per node (jar or `java -cp … Main`) suitable for `ExternalProcessNode` and later a Docker appliance.

