"""Multicast domains, satellite links, and gateway relay filters."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

from odmrp_sim.model.packets import NodeId


@dataclass
class RelayFilter:
    """Allow-list for data that may cross a satellite gateway.

    ``groups`` is required for any relay: an empty list denies everything.
    ``sources`` and ``kinds``, when set, further restrict the allow-list.
    ``None`` means that dimension is unrestricted.
    """

    groups: list[str] = field(default_factory=list)
    sources: list[NodeId] | None = None
    kinds: list[str] | None = None

    def allows(self, group: str, source: NodeId, kind: str | None) -> tuple[bool, str]:
        if group not in self.groups:
            return False, "group_not_allowed"
        if self.sources is not None and source not in self.sources:
            return False, "source_not_allowed"
        if self.kinds is not None and (kind or "") not in self.kinds:
            return False, "kind_not_allowed"
        return True, "allowed"

    def to_dict(self) -> dict[str, Any]:
        return {
            "groups": list(self.groups),
            "sources": None if self.sources is None else list(self.sources),
            "kinds": None if self.kinds is None else list(self.kinds),
        }

    @classmethod
    def from_dict(cls, raw: dict[str, Any] | None) -> RelayFilter:
        data = raw or {}
        sources = data.get("sources")
        kinds = data.get("kinds")
        return cls(
            groups=[str(g) for g in data.get("groups") or []],
            sources=None if sources is None else [int(s) for s in sources],
            kinds=None if kinds is None else [str(k) for k in kinds],
        )


@dataclass
class SatelliteLink:
    a: NodeId
    b: NodeId
    delay: float = 0.25

    def peer(self, node_id: NodeId) -> NodeId | None:
        if node_id == self.a:
            return self.b
        if node_id == self.b:
            return self.a
        return None

    def to_dict(self) -> dict[str, Any]:
        return {"a": self.a, "b": self.b, "delay": self.delay}

    @classmethod
    def from_dict(cls, raw: dict[str, Any]) -> SatelliteLink:
        return cls(a=int(raw["a"]), b=int(raw["b"]), delay=float(raw.get("delay", 0.25)))


@dataclass
class GatewayPolicy:
    node_id: NodeId
    ingress: RelayFilter = field(default_factory=RelayFilter)
    egress: RelayFilter = field(default_factory=RelayFilter)

    def to_dict(self) -> dict[str, Any]:
        return {
            "node_id": self.node_id,
            "ingress": self.ingress.to_dict(),
            "egress": self.egress.to_dict(),
        }

    @classmethod
    def from_dict(cls, raw: dict[str, Any]) -> GatewayPolicy:
        return cls(
            node_id=int(raw["node"]),
            ingress=RelayFilter.from_dict(raw.get("ingress")),
            egress=RelayFilter.from_dict(raw.get("egress")),
        )


@dataclass
class InterconnectConfig:
    """Scenario binding: RF domains stay separate; gateways share satellite links."""

    domains: dict[str, list[NodeId]] = field(default_factory=dict)
    links: list[SatelliteLink] = field(default_factory=list)
    gateways: dict[NodeId, GatewayPolicy] = field(default_factory=dict)

    def domain_of(self, node_id: NodeId) -> str | None:
        for name, members in self.domains.items():
            if node_id in members:
                return name
        return None

    def node_domains(self) -> dict[NodeId, str]:
        out: dict[NodeId, str] = {}
        for name, members in self.domains.items():
            for nid in members:
                out[int(nid)] = name
        return out

    def peers_of(self, node_id: NodeId) -> list[tuple[NodeId, float]]:
        peers: list[tuple[NodeId, float]] = []
        for link in self.links:
            other = link.peer(node_id)
            if other is not None:
                peers.append((other, link.delay))
        peers.sort(key=lambda item: item[0])
        return peers

    def to_dict(self) -> dict[str, Any]:
        return {
            "domains": {name: list(members) for name, members in self.domains.items()},
            "satellite_links": [link.to_dict() for link in self.links],
            "gateways": [gw.to_dict() for gw in self.gateways.values()],
        }

    @classmethod
    def from_dict(cls, raw: dict[str, Any] | None) -> InterconnectConfig:
        data = raw or {}
        domains = {
            str(name): [int(n) for n in members]
            for name, members in (data.get("domains") or {}).items()
        }
        links = [SatelliteLink.from_dict(item) for item in data.get("satellite_links") or []]
        gateways = {
            policy.node_id: policy
            for policy in (GatewayPolicy.from_dict(item) for item in data.get("gateways") or [])
        }
        return cls(domains=domains, links=links, gateways=gateways)
