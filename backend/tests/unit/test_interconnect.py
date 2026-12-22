"""Satellite domain interconnect and gateway relay filtering."""

from pathlib import Path

from odmrp_sim.model.app_payload import AppPayload
from odmrp_sim.model.interconnect import RelayFilter
from odmrp_sim.services.scenarios import list_scenarios, load_scenario
from odmrp_sim.sim.engine import SimulationEngine

ROOT = Path(__file__).resolve().parents[3]
SCENARIO = ROOT / "scenarios" / "sat-mesh.yaml"
SCENARIOS = ROOT / "scenarios"


def _inbox_bodies(engine: SimulationEngine, node_id: int) -> list[str]:
    return [item.body or "" for item in engine.hosts[node_id].get_state().inbox]


def test_relay_filter_defaults_to_deny():
    filt = RelayFilter()
    allowed, reason = filt.allows("demo", 0, "text")
    assert allowed is False
    assert reason == "group_not_allowed"
    filt = RelayFilter(groups=["demo"], sources=[0], kinds=["text"])
    assert filt.allows("demo", 0, "text") == (True, "allowed")
    assert filt.allows("demo", 1, "text")[1] == "source_not_allowed"
    assert filt.allows("demo", 0, "chunk")[1] == "kind_not_allowed"


def test_domains_do_not_form_radio_links_across_the_gap():
    eng = SimulationEngine()
    load_scenario(eng, SCENARIO)
    # Gateways sit closer than radio range would allow if domains were ignored.
    eng.topology.move(2, 250, 200)
    eng.topology.move(3, 300, 200)
    assert 3 not in eng.topology.neighbors_of(2)
    assert 1 in eng.topology.neighbors_of(0) or 2 in eng.topology.neighbors_of(0)
    links = {tuple(pair) for pair in eng.topology.links()}
    assert (2, 3) not in links


def test_allowed_group_crosses_satellite_and_denied_group_does_not():
    eng = SimulationEngine()
    load_scenario(eng, SCENARIO)
    eng.run_until(4.0)

    assert any("cross-domain demo" in body for body in _inbox_bodies(eng, 5))
    assert any("cross-domain demo" in body for body in _inbox_bodies(eng, 2))
    assert not any("alpha only" in body for body in _inbox_bodies(eng, 4))
    assert any("alpha only" in body for body in _inbox_bodies(eng, 2))

    filters = [
        rec
        for rec in eng.interconnect.records
        if rec.decision == "filter" and rec.group == "local"
    ]
    assert filters
    assert all(rec.reason == "group_not_allowed" for rec in filters)
    relays = [
        rec
        for rec in eng.interconnect.records
        if rec.decision == "relay" and rec.group == "demo" and rec.direction == "ingress"
    ]
    assert any(rec.gateway == 3 for rec in relays)

    # Injected demo traffic is not echoed back to the originating gateway.
    echoes = [
        e
        for e in eng.bus.ring
        if e.kind == "tx"
        and e.node == 3
        and e.payload.get("mode") == "satellite"
        and e.payload.get("group") == "demo"
    ]
    assert echoes == []


def test_ingress_filter_can_deny_a_group_the_peer_relayed():
    eng = SimulationEngine()
    load_scenario(eng, SCENARIO)
    eng.interconnect.replace_filter(3, ingress=RelayFilter(groups=[]))
    eng.run_until(4.0)
    assert not any("cross-domain demo" in body for body in _inbox_bodies(eng, 5))
    denied = [
        rec
        for rec in eng.interconnect.records
        if rec.gateway == 3 and rec.direction == "ingress" and rec.decision == "filter"
    ]
    assert denied


def test_list_scenarios_marks_sat_mesh():
    listed = {item["name"]: item for item in list_scenarios(SCENARIOS)}
    assert listed["sat-mesh"]["has_interconnect"] is True
    assert listed["basic-mesh"]["has_interconnect"] is False


def test_payload_kind_filter():
    filt = RelayFilter(groups=["demo"], kinds=["text"])
    payload = AppPayload(kind="text", message_id="m1", body="hi").encode()
    assert payload
    assert filt.allows("demo", 4, "text")[0] is True
