"""Satellite interconnect between ODMRP multicast domains.

Each domain keeps its own Join Query / Join Reply / forwarding-group mesh.
A gateway node does not add the satellite peer to its ODMRP neighbor set.
Instead it:

* joins groups listed on its egress filter, so local multicast data reaches it;
* relays allowed payloads across the satellite link;
* applies the ingress filter before injecting a payload into the local domain.

Injection re-originates the payload as the local gateway. Remote receivers see
the gateway as the ODMRP source; the original sender stays on the relay record.
Denied payloads are dropped and traced. A payload injected from the satellite
is not relayed back out by the same gateway.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import TYPE_CHECKING, Any

from odmrp_sim.model.interconnect import GatewayPolicy, InterconnectConfig, RelayFilter
from odmrp_sim.model.packets import NodeId, Packet

if TYPE_CHECKING:
    from odmrp_sim.sim.engine import SimulationEngine


@dataclass
class RelayRecord:
    t: float
    gateway: NodeId
    direction: str
    decision: str
    reason: str
    group: str
    source: NodeId
    message_id: str
    peer: NodeId | None = None
    kind: str | None = None

    def to_dict(self) -> dict[str, Any]:
        return {
            "t": self.t,
            "gateway": self.gateway,
            "direction": self.direction,
            "decision": self.decision,
            "reason": self.reason,
            "group": self.group,
            "source": self.source,
            "message_id": self.message_id,
            "peer": self.peer,
            "kind": self.kind,
        }


@dataclass
class SatelliteFrame:
    from_gateway: NodeId
    to_gateway: NodeId
    group: str
    payload: bytes
    origin_node: NodeId
    origin_seq: int
    message_id: str
    kind: str
    origin_domain: str


@dataclass
class InterconnectService:
    engine: SimulationEngine
    config: InterconnectConfig = field(default_factory=InterconnectConfig)
    records: list[RelayRecord] = field(default_factory=list)
    _seen: set[tuple[NodeId, str]] = field(default_factory=set)
    _injected: dict[NodeId, set[str]] = field(default_factory=dict)
    _max_records: int = 200
    _sat_packet_id: int = 1_000_000

    @property
    def active(self) -> bool:
        return bool(self.config.domains or self.config.gateways or self.config.links)

    def reset(self) -> None:
        self.config = InterconnectConfig()
        self.records.clear()
        self._seen.clear()
        self._injected.clear()
        self._sat_packet_id = 1_000_000
        self.engine.topology.set_domains({})

    def bind(self, config: InterconnectConfig) -> None:
        self.config = config
        self.records.clear()
        self._seen.clear()
        self._injected = {nid: set() for nid in config.gateways}
        self.engine.topology.set_domains(config.node_domains())
        for policy in config.gateways.values():
            if policy.node_id not in self.engine.hosts:
                raise ValueError(f"gateway node {policy.node_id} is not in the scenario")
            for group in policy.egress.groups:
                self.engine.join(policy.node_id, group)
        self.engine.bus.emit(
            self.engine.scheduler.now,
            -1,
            "gateway",
            op="interconnect_bind",
            domains=sorted(config.domains),
            gateways=sorted(config.gateways),
            links=[[link.a, link.b] for link in config.links],
        )

    def replace_filter(
        self,
        node_id: NodeId,
        *,
        ingress: RelayFilter | None = None,
        egress: RelayFilter | None = None,
    ) -> GatewayPolicy:
        policy = self.config.gateways.get(node_id)
        if policy is None:
            raise KeyError(node_id)
        if ingress is not None:
            policy.ingress = ingress
        if egress is not None:
            policy.egress = egress
            for group in policy.egress.groups:
                if node_id in self.engine.hosts:
                    self.engine.join(node_id, group)
        self.engine.bus.emit(
            self.engine.scheduler.now,
            node_id,
            "gateway",
            op="filter_replace",
            ingress=policy.ingress.to_dict(),
            egress=policy.egress.to_dict(),
        )
        return policy

    def status(self) -> dict[str, Any]:
        if not self.active:
            return {"active": False, "domains": {}, "links": [], "gateways": []}
        gateways = []
        for nid, policy in sorted(self.config.gateways.items()):
            gateways.append(
                {
                    **policy.to_dict(),
                    "domain": self.config.domain_of(nid),
                    "peers": [peer for peer, _delay in self.config.peers_of(nid)],
                    "relayed_in": sum(
                        1
                        for rec in self.records
                        if rec.gateway == nid and rec.direction == "ingress" and rec.decision == "relay"
                    ),
                    "filtered": sum(
                        1
                        for rec in self.records
                        if rec.gateway == nid and rec.decision == "filter"
                    ),
                }
            )
        return {
            "active": True,
            "domains": {name: list(members) for name, members in self.config.domains.items()},
            "node_domains": {str(nid): domain for nid, domain in self.config.node_domains().items()},
            "links": [[link.a, link.b] for link in self.config.links],
            "satellite_links": [link.to_dict() for link in self.config.links],
            "gateways": gateways,
            "recent": [rec.to_dict() for rec in self.records[-20:]],
            "policy": "domains keep local ODMRP; gateways relay only filter-allowed data over satellite",
        }

    def on_local_delivery(self, node_id: NodeId, packet: Packet, message_id: str, kind: str) -> None:
        """Egress: a gateway that received local multicast data may relay it."""
        policy = self.config.gateways.get(node_id)
        if policy is None or not packet.payload:
            return
        if message_id in self._injected.get(node_id, set()):
            return
        allowed, reason = policy.egress.allows(packet.group, packet.source, kind)
        peers = self.config.peers_of(node_id)
        if not allowed:
            self._record(
                node_id,
                "egress",
                "filter",
                reason,
                packet.group,
                packet.source,
                message_id,
                kind=kind,
            )
            self.engine.bus.emit(
                self.engine.scheduler.now,
                node_id,
                "drop",
                packet_id=packet.id,
                reason="gateway_filter",
                direction="egress",
                group=packet.group,
                source=packet.source,
                message_id=message_id,
                filter_reason=reason,
            )
            return
        origin_domain = self.config.domain_of(node_id) or ""
        for peer, delay in peers:
            frame = SatelliteFrame(
                from_gateway=node_id,
                to_gateway=peer,
                group=packet.group,
                payload=packet.payload,
                origin_node=packet.source,
                origin_seq=packet.seq,
                message_id=message_id,
                kind=kind,
                origin_domain=origin_domain,
            )
            self._send(frame, delay)
            self._record(
                node_id,
                "egress",
                "relay",
                "allowed",
                packet.group,
                packet.source,
                message_id,
                peer=peer,
                kind=kind,
            )

    def on_satellite_arrival(self, frame: SatelliteFrame, now: float) -> None:
        policy = self.config.gateways.get(frame.to_gateway)
        if policy is None:
            self.engine.bus.emit(
                now,
                frame.to_gateway,
                "drop",
                reason="not_gateway",
                direction="ingress",
                message_id=frame.message_id,
            )
            return
        key = (frame.to_gateway, frame.message_id)
        if key in self._seen:
            self.engine.bus.emit(
                now,
                frame.to_gateway,
                "drop",
                reason="duplicate",
                direction="ingress",
                message_id=frame.message_id,
            )
            return
        self._seen.add(key)
        allowed, reason = policy.ingress.allows(frame.group, frame.origin_node, frame.kind)
        if not allowed:
            self._record(
                frame.to_gateway,
                "ingress",
                "filter",
                reason,
                frame.group,
                frame.origin_node,
                frame.message_id,
                peer=frame.from_gateway,
                kind=frame.kind,
            )
            self.engine.bus.emit(
                now,
                frame.to_gateway,
                "drop",
                reason="gateway_filter",
                direction="ingress",
                group=frame.group,
                source=frame.origin_node,
                message_id=frame.message_id,
                filter_reason=reason,
                **{"from": frame.from_gateway},
            )
            return
        self._injected.setdefault(frame.to_gateway, set()).add(frame.message_id)
        self.engine.join(frame.to_gateway, frame.group)
        self.engine.originate(frame.to_gateway, frame.group, frame.payload)
        self._record(
            frame.to_gateway,
            "ingress",
            "relay",
            "allowed",
            frame.group,
            frame.origin_node,
            frame.message_id,
            peer=frame.from_gateway,
            kind=frame.kind,
        )
        self.engine.bus.emit(
            now,
            frame.to_gateway,
            "gateway",
            op="inject",
            group=frame.group,
            source=frame.origin_node,
            message_id=frame.message_id,
            origin_domain=frame.origin_domain,
            **{"from": frame.from_gateway},
        )

    def _send(self, frame: SatelliteFrame, delay: float) -> None:
        now = self.engine.scheduler.now
        self._sat_packet_id += 1
        packet_id = self._sat_packet_id
        self.engine.bus.emit(
            now,
            frame.from_gateway,
            "tx",
            packet={
                "id": packet_id,
                "kind": "DATA",
                "source": frame.origin_node,
                "group": frame.group,
                "seq": frame.origin_seq,
                "payload_preview": frame.message_id,
            },
            neighbors=[frame.to_gateway],
            unicasts=[{"peer_id": frame.to_gateway, "tunnel_endpoint": "satellite"}],
            mode="satellite",
            message_id=frame.message_id,
            group=frame.group,
        )

        def _arrive(ev, held: SatelliteFrame = frame, held_id: int = packet_id) -> None:
            self.engine.bus.emit(
                ev.t,
                held.to_gateway,
                "rx",
                packet_id=held_id,
                **{
                    "from": held.from_gateway,
                    "pkind": "SAT_DATA",
                    "mode": "satellite",
                    "message_id": held.message_id,
                    "group": held.group,
                },
            )
            self.on_satellite_arrival(held, ev.t)

        self.engine.scheduler.schedule(
            now + max(0.0, delay),
            "satellite",
            node=frame.to_gateway,
            payload={"message_id": frame.message_id, "from": frame.from_gateway},
            callback=_arrive,
        )

    def _record(
        self,
        gateway: NodeId,
        direction: str,
        decision: str,
        reason: str,
        group: str,
        source: NodeId,
        message_id: str,
        *,
        peer: NodeId | None = None,
        kind: str | None = None,
    ) -> None:
        self.records.append(
            RelayRecord(
                t=self.engine.scheduler.now,
                gateway=gateway,
                direction=direction,
                decision=decision,
                reason=reason,
                group=group,
                source=source,
                message_id=message_id,
                peer=peer,
                kind=kind,
            )
        )
        if len(self.records) > self._max_records:
            self.records = self.records[-self._max_records :]
        if decision == "relay":
            self.engine.bus.emit(
                self.engine.scheduler.now,
                gateway,
                "gateway",
                op="relay",
                direction=direction,
                group=group,
                source=source,
                message_id=message_id,
                peer=peer,
            )
