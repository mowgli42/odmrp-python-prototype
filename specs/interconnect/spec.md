# Satellite Domain Interconnect

## Overview

ODMRP multicast domains are separate RF meshes. Specific gateway nodes interconnect those domains over satellite links. Each gateway filters which data is relayed into its local domain and which data is held back. Join Query, Join Reply, forwarding-group state, and the duplicate cache stay local to a domain. The satellite link is not an ODMRP neighbor.

## Requirements

### Requirement: Domains do not share radio neighbors
When a scenario defines multicast domains, the topology SHALL form a radio link only between nodes in the same domain, even if two nodes in different domains are inside radio range.

### Requirement: Satellite links terminate on gateways
A satellite link SHALL connect two gateway nodes with a configured delay. ODMRP neighbor-send SHALL NOT include the satellite peer. Relay frames travel only on that satellite path.

### Requirement: Gateway filters data relayed into a domain
Each gateway SHALL apply an ingress allow-list before injecting satellite data into its local domain. The allow-list matches multicast group and MAY also restrict original source node and application payload kind. An empty group list SHALL deny all relay. A denied payload SHALL be dropped and traced with reason `gateway_filter`, and SHALL NOT be originated into the local domain.

### Requirement: Allowed data is re-originated locally
When ingress allows a payload, the gateway SHALL originate that payload into the local multicast group so the local ODMRP mesh delivers it. The gateway SHALL NOT relay that injected payload back across the satellite.

### Requirement: Egress uses the same filter model
A gateway SHALL join groups on its egress allow-list. When it receives local multicast data, it SHALL send the payload to its satellite peers only if the egress filter allows the group, original source, and payload kind. Control packets with no application payload SHALL stay inside the domain.
