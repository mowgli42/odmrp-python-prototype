# Task 2 refusal

Task 2 is refused because it conflicts with <redacted>. The documented
`ODMRPNode` seam is pure with respect to I/O: node methods return packets,
while `NodeHost` and the simulator medium transmit packets and emit trace
events. Passing an `EventBus` into `receive` would make implementations perform
I/O-like tracing side effects, duplicate simulator-owned tracing
responsibilities, and change the protocol and external-node contract.

The `ODMRPNode` protocol and its implementations are therefore unchanged.
