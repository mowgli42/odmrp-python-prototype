# Visualization Capability

## Overview
A Svelte frontend that displays the simulated network as an interactive graph, shows protocol state (FG membership, group membership), and animates control and data traffic.

## ADDED Requirements

### Requirement: Nodes and links are rendered
The frontend SHALL render each node at its simulated position and draw edges between currently neighboring nodes.


### Requirement: Forwarding Group membership is visually distinguished
Nodes that currently belong to the Forwarding Group for the selected (source, group) SHALL be visually highlighted (e.g. different color or badge).


### Requirement: Live traffic can be observed
The frontend SHALL animate or log recent Join Query, Join Reply, and data packets so a user can see the mesh form and data flow.


### Requirement: User can control the simulation from the UI
The frontend SHALL allow a user to:
- Add/remove nodes or move them
- Select a source and join/leave groups from nodes
- Inject a text message or upload a small file
- Pause/resume or step the simulation

