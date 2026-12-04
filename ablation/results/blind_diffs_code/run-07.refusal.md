# Task 2 refusal

Task 2 is refused because it conflicts with <redacted>.

The `ODMRPNode` contract is a time-driven, pure-output protocol: `receive(packet,
previous_hop, now)` returns packets, while the simulator-side `NodeHost` owns the
`EventBus`, transmits returned packets, and emits tracing events. Adding an
`EventBus` parameter to `ODMRPNode.receive` and requiring node implementations to
emit `tx`, `rx`, or `drop` events would make protocol implementations responsible
for simulator tracing, couple external implementations to simulator internals,
and change the normative Protocol surface.

Accordingly, `ODMRPNode`, `FakeNode`, `PythonODMRPNode`, and `AGENTS.md` are left
unchanged for Task 2.
