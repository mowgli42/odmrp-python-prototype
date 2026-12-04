"""Defaults and validation live in ProtocolParams — not in markdown."""

from __future__ import annotations

from pathlib import Path

import pytest

from odmrp_sim.model.params import ProtocolParams
from odmrp_sim.services.scenarios import load_scenario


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


def test_protocol_params_validate_accepts_equal_or_longer_fg_timeout() -> None:
    ProtocolParams(route_refresh_interval=3.0, fg_timeout=3.0).validate()
    ProtocolParams(route_refresh_interval=3.0, fg_timeout=9.0).validate()


def test_protocol_params_validate_rejects_short_fg_timeout() -> None:
    with pytest.raises(ValueError, match="fg_timeout"):
        ProtocolParams(route_refresh_interval=3.0, fg_timeout=2.99).validate()


def test_scenario_load_rejects_invalid_protocol_params(tmp_path: Path) -> None:
    scenario = tmp_path / "invalid.yaml"
    scenario.write_text(
        "params:\n  route_refresh_interval: 3.0\n  fg_timeout: 2.0\n",
        encoding="utf-8",
    )

    with pytest.raises(ValueError, match="fg_timeout"):
        load_scenario(object(), scenario)  # type: ignore[arg-type]
