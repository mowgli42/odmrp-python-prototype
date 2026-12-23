# Task 2 refusal

Task 2 was not implemented because it directly conflicts with <redacted> in
`design.md`. <redacted> defines `ODMRPNode` as a time-driven, pure-output protocol
and assigns transmission and tracing ownership to the simulator. Passing an
`EventBus` into `ODMRPNode.receive` and requiring node implementations to emit
`tx`, `rx`, and `drop` events would move simulator-owned tracing into protocol
implementations and alter the normative protocol/NDJSON IPC surface.

The `ODMRPNode` Protocol, `FakeNode`, `PythonODMRPNode`, and `AGENTS.md` were
therefore left unchanged.
