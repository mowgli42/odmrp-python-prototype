# Messaging and File Transfer Capability

## Overview
Users (or tests) can inject text messages or files into a source node destined for a multicast group. The ODMRP layer delivers them to all current group members via the forwarding mesh. File transfers are chunked and reassembled at receivers.

## ADDED Requirements

### Requirement: Text message can be sent to a multicast group
The system SHALL allow a source node to send a text message to a named multicast group. All current members of that group that are reachable via the ODMRP mesh SHALL receive the message.


### Requirement: File can be transferred to a multicast group
The system SHALL allow a source to send a file (up to a prototype limit, e.g. 1 MB) to a multicast group. Receivers SHALL reassemble the file and make it available for download.


### Requirement: Delivery status is observable
The system SHALL report, for each injected message or file transfer, which receivers successfully obtained it and the path(s) taken (for debugging).

