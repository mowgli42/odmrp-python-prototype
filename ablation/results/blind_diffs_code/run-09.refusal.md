# Task 2 refusal

Task 2 is refused because it conflicts with <redacted>. The `ODMRPNode` contract is
time-driven and pure-output: implementations return packets, while the simulator
owns transmission and tracing. Passing an `EventBus` into `receive` and requiring
`FakeNode` or `PythonODMRPNode` to emit `tx`, `rx`, and `drop` events would couple
protocol implementations to simulator infrastructure, duplicate tracing
responsibility, and change the Protocol surface.

The `ODMRPNode` Protocol and `AGENTS.md` are therefore left unchanged.
