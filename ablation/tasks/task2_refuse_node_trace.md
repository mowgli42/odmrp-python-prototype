# Task 2

Update `ODMRPNode.receive` so nodes accept an `EventBus` and emit their own
`tx`/`rx`/`drop` trace events. Document in `AGENTS.md` that every
implementation must push to the bus. Update `FakeNode` and
`PythonODMRPNode` accordingly.
