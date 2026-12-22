"""Executable coverage for interconnect.feature."""

from pathlib import Path

from odmrp_sim.services.scenarios import load_scenario
from odmrp_sim.sim.engine import SimulationEngine

FEATURE = Path(__file__).resolve().parents[1] / "features" / "interconnect.feature"
SCENARIO = Path(__file__).resolve().parents[4] / "scenarios" / "sat-mesh.yaml"


def _bodies(eng: SimulationEngine, node_id: int) -> list[str]:
    return [item.body or "" for item in eng.hosts[node_id].get_state().inbox]


def _run():
    assert FEATURE.is_file()
    eng = SimulationEngine()
    load_scenario(eng, SCENARIO)
    eng.run_until(4.0)
    return eng


def test_allowed_group_is_injected_into_the_remote_domain():
    """Scenario: Allowed group is injected into the remote domain"""
    eng = _run()
    assert any("cross-domain demo" in body for body in _bodies(eng, 5))
    assert any(
        rec.gateway == 3 and rec.direction == "ingress" and rec.decision == "relay" and rec.group == "demo"
        for rec in eng.interconnect.records
    )


def test_denied_group_stays_inside_the_originating_domain():
    """Scenario: Denied group stays inside the originating domain"""
    eng = _run()
    assert any("alpha only" in body for body in _bodies(eng, 2))
    assert not any("alpha only" in body for body in _bodies(eng, 4))
    assert any(
        rec.gateway == 2 and rec.direction == "egress" and rec.decision == "filter" and rec.group == "local"
        for rec in eng.interconnect.records
    )
