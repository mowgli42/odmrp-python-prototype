# IPsec Tunnel Overlay Capability

## Overview

Extend ODMRP to run over an **IPsec tunnel overlay** with no native IPv4 multicast/broadcast. Nodes exchange control and data only via an explicit **neighbor-send** primitive whose peer set comes from an address book (logical tunnels) and/or unit-disk radio topology. Super nodes push neighbor recommendations, membership, and OMS-aligned data-plan fragments; ordinary nodes prune tunnels under policy.

Inspired by Commlink-Directory contacts/capabilities and Commlink-Schedule assets; products use open-arsenal OMS-style ProductMetadata + ProductLocation.

## ADDED Requirements

### Requirement: Address book describes nodes and logical neighbors
The system SHALL maintain an address book where every node has capability flags (including `is_super_node`), a tunnel endpoint, and a soft-state neighbor set `(peer_id, tunnel_endpoint, status, priority, reason, expires_at)`. Neighbor relations SHALL be importable and exportable as JSON.



### Requirement: Neighbor-send uses logical peers for tunnel mode
When overlay mode is `tunnel`, the medium SHALL deliver packets only to active address-book neighbors (not RF unit-disk flood). FG-scoped data forwarding continues to use the same neighbor-send primitive.


### Requirement: NeighborSender unicasts over each current tunnel
The system SHALL expose an explicit `NeighborSender` (or equivalent) whose `neighbor_send` primitive loops the current neighbor set and schedules one unicast delivery per active tunnel peer. ODMRP Join Query / Join Reply / data forwarding SHALL call only that primitive. Trace `tx` events SHALL record `mode=unicast_over_neighbors` and a per-peer `unicasts` list (peer_id + tunnel_endpoint). There SHALL be no reliance on native IPv4 multicast or link-layer broadcast.



### Requirement: OMS-aligned data plan maps messages and products
The system SHALL load a data plan that maps short text messages and file products onto ODMRP data messaging, with ProductMetadata and ProductLocation (uri, mime_type, expires_at, staging_node, tunnel_endpoint) resolved against the address book.


### Requirement: Super nodes push recommendations that prune neighbors
A super node SHALL push neighbor recommendations, membership updates, and optional data-plan fragments. Ordinary nodes SHALL apply recommendations under policy knobs `max_neighbors`, preference, and soft-state TTL, pruning excess tunnels.


### Requirement: Visualization shows logical links and super nodes
The UI SHALL continue to show RF topology and SHALL optionally draw logical neighbor links and mark super nodes. Recommendation flow MAY be shown as transient overlay events.


### Requirement: Gateway DataPlan drives product dissemination
The gateway (super-node) SHALL maintain an active DataPlan that maps `(product_type, optional source_node)` to destination node IDs. When a product becomes available, the gateway SHALL evaluate the plan, build OMS ProductMetadata and ProductLocation announcements, and transmit them via destination-filtered neighbor-send (`neighbor_send_to`) over currently active tunnels only (`destinations ∩ connected`). ODMRP Join Query / Join Reply / FG / duplicate-cache SHALL remain unchanged; announcement packets use ttl=1 so FG members do not rebroadcast them. Multi-hop group DATA continues to use the classic FG mesh.


### Requirement: Gateway monitor updates DataPlan on connectivity change
A gateway-local process SHALL track currently connected tunnel peers, detect connect/disconnect, prune unreachable destinations from the active DataPlan on disconnect, and expose status (connected set, dissemination rules, recent monitor events) for the API/UI. Ordinary ODMRP nodes SHALL not require changes for this monitor.


### Requirement: JREAP-A SA feed interest and ProductLocation mint
Any node SHALL be able to express interest in product type `Link16-JREAP-A` without creating tunnels or changing FG membership. The gateway SHALL evaluate the active DataPlan; only authorized destinations receive a minted ProductMetadata + ProductLocation whose URI points at a thin (mock) JREAP-A endpoint. Announcements use neighbor-send and may be forwarded by current FG members. ODMRP JQ/JR/FG/dup-cache logic SHALL remain unchanged.


### Requirement: Consume-while-forward without a second JREAP connection
When SA/JREAP bytes arrive on an upstream tunnel, a node SHALL offer them to a local consumer if it is interested or is an FG forwarder for that product, then relay the same bytes downstream via neighbor-send if forwarding. Each node SHALL keep a per-product record `(upstreamTunnel, consuming, forwarding, downstreamTunnels)`. A node SHALL never open a second connection to the ProductLocation endpoint for a product it is already receiving or forwarding. Pruned destinations SHALL lose leaf subscriptions; relay paths for remaining nodes remain.

