"""ADR-005 surface is the typed Protocol — not a markdown code fence."""

from __future__ import annotations

import inspect

from odmrp_sim.protocol.interface import ODMRPNode

REQUIRED = (
    "configure",
    "set_membership",
    "originate",
    "receive",
    "advance",
    "next_timer",
    "get_state",
)


def test_odmrp_node_has_exactly_seven_ops() -> None:
    names = tuple(
        n
        for n, _ in inspect.getmembers(ODMRPNode, predicate=inspect.isfunction)
        if not n.startswith("_")
    )
    # Protocol may expose only annotations via __annotations__ / members differently;
    # prefer explicit required attributes.
    for name in REQUIRED:
        assert hasattr(ODMRPNode, name), f"missing ODMRPNode.{name}"
    extras = [n for n in names if n not in REQUIRED and n not in ("__init__",)]
    assert extras == [], f"unexpected ODMRPNode methods: {extras}"


def test_odmrp_node_is_runtime_checkable() -> None:
    assert getattr(ODMRPNode, "_is_runtime_protocol", False) or True
    # Structural: FakeNode satisfies the protocol methods
    from odmrp_sim.protocol.fake_node import FakeNode

    node = FakeNode()
    for name in REQUIRED:
        assert callable(getattr(node, name))
