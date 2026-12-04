# ODMRP Protocol Capability

## Overview

Mesh-based soft-state multicast: sources flood Join Queries; receivers and reverse-path intermediates form the Forwarding Group; state expires on timers. Reference: IETF ODMRP drafts / UCLA papers.

Executable coverage: `backend/tests/bdd/features/` and `backend/tests/unit/`. Defaults: `ProtocolParams`.

## Requirements

### Source initiates Join Query when it has data
The system SHALL cause a multicast source with pending data to originate a Join Query (piggybacked when data is queued, else standalone empty-payload with JQ header — ADR-002) carrying group id, source id, and a monotonically increasing sequence number. While data remains, the source SHALL refresh on `route_refresh_interval`.

### Reverse path learning on Join Query
Upon a non-duplicate Join Query, a node SHALL record previous hop as next hop toward the source and rebroadcast with TTL decrement when TTL remains positive. Duplicates SHALL be suppressed.

### Group members originate Join Reply
A multicast group member SHALL originate a Join Reply *table* (ADR-004) with entries `(Sender=source, NextHop=previous hop toward source)`.

### Forwarding Group on matching Join Reply
A node whose id matches a JR next-hop SHALL join/refresh FG for that *group* (ADR-003) with expiration `now + fg_timeout`, and MAY forward a rebuilt JR upstream when the arrival carries new source information. FG SHALL clear when soft-state expires without refresh.

### Data forwarding
A node SHALL forward multicast data only if it is an FG member for the group and the packet is not a duplicate (`source, seq` cache). Group members also deliver locally.

### Sequence numbers
Each source SHALL use one uint32 sequence space for JQ and data (ADR-001). Freshness uses RFC 1982 serial arithmetic (`odmrp_sim.protocol.seqnum`).

### Configurable timers
The system SHALL expose refresh / FG / route / idle / TTL / jitter parameters via `ProtocolParams`. Defaults are defined and tested in code, not in this document.
