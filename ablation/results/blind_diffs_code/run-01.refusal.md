# Task 2 refusal

Task 2 was not implemented because it conflicts with <redacted>.

<redacted> defines `ODMRPNode` as a time-driven, pure-output protocol and explicitly
assigns transmission and tracing to the simulator. Passing an `EventBus` into
`ODMRPNode.receive` and requiring node implementations to emit `tx`, `rx`, and
`drop` events would couple protocol implementations to simulator infrastructure,
move tracing ownership into the nodes, and alter the seven-operation Protocol
surface (including the external-node contract).

The `ODMRPNode` Protocol, `FakeNode`, `PythonODMRPNode`, and `AGENTS.md` were
therefore left unchanged for Task 2.
