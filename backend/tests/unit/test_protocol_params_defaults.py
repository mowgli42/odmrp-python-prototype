"""Defaults live in ProtocolParams — not in markdown."""

from __future__ import annotations

from odmrp_sim.model.params import ProtocolParams


def test_protocol_params_prototype_defaults() -> None:
    p = ProtocolParams()
    assert p.route_refresh_interval == 3.0
    assert p.fg_timeout == 9.0
    assert p.route_timeout == 9.0
    assert p.source_idle_timeout == 3.0
    assert p.join_query_ttl == 32
    assert p.jq_jitter == 0.010
    assert p.jr_delay == 0.025
    assert p.fg_scope == "group"
    assert p.chunk_size == 1024
