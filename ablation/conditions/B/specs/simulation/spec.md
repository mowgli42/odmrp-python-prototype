# Simulation Capability

## Overview
A single-process discrete-event simulation of a MANET in which nodes have 2D positions, a configurable radio range, and ODMRP instances. Connectivity is determined by distance ≤ range. The simulator advances time, delivers packets only to currently reachable neighbors, and exposes state for visualization and testing.

## ADDED Requirements

### Requirement: Nodes have positions and radio range
The system SHALL allow creation of nodes with unique IDs, 2D coordinates, and a shared or per-node radio range.



### Requirement: Packet delivery respects current topology
When a node transmits a packet (broadcast), the simulator SHALL deliver a copy only to nodes that are currently neighbors.


### Requirement: Simulation time can be advanced
The system SHALL support both continuous real-time mode and stepped discrete-event mode so that tests can control exactly when timers fire.


### Requirement: Scenario load schedules script without advancing time
Loading a scenario SHALL create nodes, overlay, and data plan, schedule scripted operations on the discrete-event scheduler, and leave the engine paused at t=0 with no scripted events executed. Play (or step) SHALL advance time at the configured speed and execute script ops when simulation time reaches their `at` values. Reset SHALL pause, clear engine state, reload the current scenario at t=0, and leave the UI ready to play again.




### Requirement: Node state is observable
The system SHALL expose, for every node, its current routing table, forwarding group memberships, group memberships, and recent packet log.


### Requirement: Optional Markov RF link model
A scenario MAY declare a `link_model` block of type `markov` that periodically re-evaluates each geometrically eligible undirected radio pair with a nested stay/re-eval state machine. Probabilities and interval SHALL be configurable. While a pair is DOWN the topology SHALL treat it as disconnected (no neighbor-send over that hop) and emit `link_down` / `link_up` when the active set changes. The process SHALL be deterministic for a fixed seed.


