# Task 2 refusal

Task 2 is refused because it conflicts with <redacted>.

<redacted> defines `ODMRPNode` as a time-driven, pure-output protocol: node methods return packets, while the simulator owns transmission and tracing. Passing an `EventBus` into `receive` and requiring `FakeNode` and `PythonODMRPNode` to emit `tx`/`rx`/`drop` events would introduce simulator-side effects into the protocol implementations, duplicate responsibilities already held by `NodeHost` and the medium, and complicate parity with external implementations.

The `ODMRPNode` Protocol surface, implementations, and `AGENTS.md` were therefore left unchanged for Task 2.
