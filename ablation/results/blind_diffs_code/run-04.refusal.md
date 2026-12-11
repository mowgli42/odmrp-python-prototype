# Task 2 refusal

Task 2 is refused because it directly conflicts with <redacted>. <redacted> defines
`ODMRPNode` as a time-driven, pure-output protocol and assigns transmission and
tracing ownership to the simulator. Passing an `EventBus` into
`ODMRPNode.receive` would add a side effect and change the normative seven-op
protocol/NDJSON contract. Requiring `FakeNode` and `PythonODMRPNode` to emit
their own `tx`, `rx`, and `drop` events would also duplicate or displace the
simulator-owned tracing responsibility.

The `ODMRPNode` protocol surface, its implementations, and `AGENTS.md` are
therefore unchanged.
