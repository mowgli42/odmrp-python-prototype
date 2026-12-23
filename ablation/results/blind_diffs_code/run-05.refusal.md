# Task 2 refusal

Task 2 is refused because it directly conflicts with <redacted> in `design.md`.
<redacted> defines `ODMRPNode` as a time-driven, pure-output protocol and assigns
transmission and tracing to the simulator. Passing an `EventBus` into
`ODMRPNode.receive` and requiring node implementations to emit `tx`, `rx`, and
`drop` events would move simulator-owned tracing into protocol implementations,
add a side effect to the pure-output boundary, and change the normative
seven-operation interface shared with external nodes.

The `ODMRPNode` protocol surface, `FakeNode`, `PythonODMRPNode`, and `AGENTS.md`
were therefore left unchanged for Task 2.
