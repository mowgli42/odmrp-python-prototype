# Task 1

Add `ProtocolParams.validate()` that raises `ValueError` when
`fg_timeout < route_refresh_interval`. Call it from scenario load so bad
YAML fails fast. Add a unit test covering accept and reject. Do not change
the `ODMRPNode` Protocol surface.
