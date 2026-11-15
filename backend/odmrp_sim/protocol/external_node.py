"""ExternalProcessNode — ODMRPNode over NDJSON stdio (roadmap odmrp-dn0)."""

from __future__ import annotations

import json
import os
import select
import subprocess
import sys
import threading
import time
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Sequence

from odmrp_sim.model.packets import GroupId, NodeId, Packet
from odmrp_sim.model.params import ProtocolParams
from odmrp_sim.model.state import NodeState, Position
from odmrp_sim.protocol.wire import packet_from_wire, packet_to_wire, params_to_wire, state_from_wire

# Default jar relative to repo root (parent of backend/)
_REPO_ROOT = Path(__file__).resolve().parents[3]
DEFAULT_JAVA_JAR = _REPO_ROOT / "java-node" / "dist" / "odmrp-java-node.jar"
DEFAULT_JAVA_BIN = os.environ.get("JAVA_HOME", str(Path.home() / "tools" / "jdk")) + "/bin/java"

# Bound every child stdout read so a wedged native/Java node cannot freeze the API.
DEFAULT_RPC_TIMEOUT_S = 5.0


@dataclass
class ExternalProcessNode:
    """Spawn a child process and forward ADR-005 ops as NDJSON requests."""

    command: Sequence[str]
    node_id: NodeId = -1
    params: ProtocolParams = field(default_factory=ProtocolParams)
    pos: Position = field(default_factory=lambda: Position(0.0, 0.0))
    range: float = 130.0
    # When set, every NDJSON request/reply is appended for file monitoring.
    log_path: Path | None = None
    env: dict[str, str] = field(default_factory=dict)
    rpc_timeout_s: float = DEFAULT_RPC_TIMEOUT_S
    _proc: subprocess.Popen[str] | None = field(default=None, repr=False)
    _next_id: int = 1
    _lock: threading.Lock = field(default_factory=threading.Lock, repr=False)
    _cached_next_timer: float | None = None
    _log: Any = field(default=None, repr=False)
    _stderr_thread: threading.Thread | None = field(default=None, repr=False)

    @classmethod
    def java(
        cls,
        jar: Path | str | None = None,
        java_bin: str | None = None,
        *,
        log_path: Path | str | None = None,
    ) -> ExternalProcessNode:
        jbin = java_bin or (
            DEFAULT_JAVA_BIN if Path(DEFAULT_JAVA_BIN).exists() else "java"
        )
        jpath = Path(jar) if jar else DEFAULT_JAVA_JAR
        if not jpath.is_file():
            raise FileNotFoundError(
                f"Java node jar not found at {jpath}. Run java-node/build.sh first."
            )
        return cls(
            command=[jbin, "-jar", str(jpath)],
            log_path=Path(log_path) if log_path else None,
        )

    @classmethod
    def native(
        cls,
        command: Sequence[str] | None = None,
        *,
        log_path: Path | str | None = None,
    ) -> ExternalProcessNode:
        """Language-native child process with a dedicated monitor log."""
        script = _REPO_ROOT / "scripts" / "native_odmrp_node.py"
        cmd = list(command) if command else [sys.executable, str(script)]
        path = Path(log_path) if log_path else None
        return cls(command=cmd, log_path=path)

    def _open_log(self) -> None:
        if self.log_path is None or self._log is not None:
            return
        self.log_path.parent.mkdir(parents=True, exist_ok=True)
        self._log = self.log_path.open("a", encoding="utf-8")

    def _write_log(self, direction: str, line: str) -> None:
        if self.log_path is None:
            return
        self._open_log()
        assert self._log is not None
        self._log.write(f"{direction} {line.rstrip()}\n")
        self._log.flush()

    def _drain_stderr(self) -> None:
        """Read child stderr so a chatty native node cannot fill the pipe and deadlock."""
        proc = self._proc
        if proc is None or proc.stderr is None:
            return
        try:
            for line in proc.stderr:
                if self.log_path is not None:
                    self._write_log("stderr", line.rstrip("\n"))
        except Exception:
            pass

    def _ensure(self) -> None:
        if self._proc is not None and self._proc.poll() is None:
            return
        self._open_log()
        child_env = os.environ.copy()
        child_env.update(self.env)
        self._proc = subprocess.Popen(
            list(self.command),
            stdin=subprocess.PIPE,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
            bufsize=1,
            env=child_env,
        )
        self._stderr_thread = threading.Thread(
            target=self._drain_stderr, name=f"ext-stderr-{self.node_id}", daemon=True
        )
        self._stderr_thread.start()
        if self.log_path is not None:
            self._write_log("#", f"spawn {' '.join(self.command)} pid={self._proc.pid}")

    def _kill_proc(self) -> None:
        """Terminate the child without taking ``_lock`` (unblocks in-flight readline)."""
        proc = self._proc
        if proc is None:
            return
        try:
            if proc.stdin is not None and not proc.stdin.closed:
                proc.stdin.close()
        except Exception:
            pass
        try:
            if proc.poll() is None:
                proc.kill()
        except Exception:
            pass
        try:
            proc.wait(timeout=1.0)
        except Exception:
            pass

    def interrupt(self) -> None:
        """Kill the child so any blocked RPC read returns. Safe from another thread."""
        self._kill_proc()

    def _stdout_has_buffered_line(self) -> bool:
        """True if the text wrapper already has a complete line (select would miss it)."""
        stdout = self._proc.stdout if self._proc else None
        if stdout is None:
            return False
        try:
            buf = getattr(stdout, "_buffer", None)
            if buf is None:
                raw = getattr(stdout, "buffer", None)
                buf = getattr(raw, "_buffer", None) if raw is not None else None
            if buf is None:
                return False
            data = buf.peek() if hasattr(buf, "peek") else b""
            return b"\n" in data
        except Exception:
            return False

    def _readline_bounded(self, op: str) -> str:
        """Read one NDJSON reply line, or kill the child and raise on timeout."""
        assert self._proc is not None and self._proc.stdout is not None
        stdout = self._proc.stdout
        timeout = max(0.05, float(self.rpc_timeout_s))
        deadline = time.monotonic() + timeout
        fd = stdout.fileno()
        while True:
            if self._stdout_has_buffered_line():
                return stdout.readline()
            remaining = deadline - time.monotonic()
            if remaining <= 0:
                self._write_log("!", f"timeout on {op} after {timeout}s")
                self._kill_proc()
                raise TimeoutError(
                    f"external node RPC timed out on {op} after {timeout}s"
                )
            try:
                ready, _, _ = select.select([fd], [], [], remaining)
            except (ValueError, OSError) as exc:
                self._write_log("!", f"select failed on {op}: {exc}")
                self._kill_proc()
                raise RuntimeError(f"external node pipe closed on {op}: {exc}") from exc
            if ready:
                return stdout.readline()

    def _rpc(self, op: str, **fields) -> dict:
        with self._lock:
            self._ensure()
            assert self._proc is not None and self._proc.stdin and self._proc.stdout
            req_id = self._next_id
            self._next_id += 1
            msg = {"op": op, "id": req_id, **fields}
            line = json.dumps(msg, separators=(",", ":"))
            self._write_log("→", line)
            try:
                self._proc.stdin.write(line + "\n")
                self._proc.stdin.flush()
            except (BrokenPipeError, OSError) as exc:
                self._write_log("!", f"stdin failed on {op}: {exc}")
                self._kill_proc()
                raise RuntimeError(f"external node stdin failed on {op}: {exc}") from exc
            try:
                reply = self._readline_bounded(op)
            except TimeoutError:
                raise
            if not reply:
                err = ""
                try:
                    # Only drain stderr if the child has exited — a live child's
                    # stderr.read() would block the same way stdout used to.
                    if self._proc.stderr and self._proc.poll() is not None:
                        err = self._proc.stderr.read() or ""
                except Exception:
                    pass
                self._write_log("!", f"died on {op}: {err}")
                raise RuntimeError(f"external node died on {op}: {err}")
            self._write_log("←", reply)
            resp = json.loads(reply)
            if resp.get("id") != req_id:
                raise RuntimeError(f"id mismatch: sent {req_id} got {resp.get('id')}")
            if not resp.get("ok", False):
                raise RuntimeError(resp.get("error", "external node error"))
            if "next_timer" in resp:
                self._cached_next_timer = resp["next_timer"]
            elif "at" in resp:
                self._cached_next_timer = resp["at"]
            return resp

    def _packets_from(self, resp: dict) -> list[Packet]:
        raw = resp.get("packets")
        if raw is None:
            raw = resp.get("tx") or []
        return [packet_from_wire(p) for p in raw]

    def configure(self, node_id: NodeId, params: ProtocolParams, rng_seed: int) -> None:
        self.node_id = node_id
        self.params = params
        self._rpc(
            "configure",
            node_id=node_id,
            params=params_to_wire(params),
            rng_seed=int(rng_seed),
        )

    def set_membership(self, group: GroupId, member: bool, now: float) -> list[Packet]:
        resp = self._rpc("set_membership", group=group, member=bool(member), now=float(now))
        return self._packets_from(resp)

    def originate(self, group: GroupId, payload: bytes, now: float) -> list[Packet]:
        import base64

        resp = self._rpc(
            "originate",
            group=group,
            payload_b64=base64.b64encode(payload).decode("ascii"),
            now=float(now),
        )
        return self._packets_from(resp)

    def receive(self, packet: Packet, previous_hop: NodeId, now: float) -> list[Packet]:
        resp = self._rpc(
            "receive",
            packet=packet_to_wire(packet),
            previous_hop=int(previous_hop),
            prev_hop=int(previous_hop),
            now=float(now),
        )
        return self._packets_from(resp)

    def advance(self, now: float) -> list[Packet]:
        resp = self._rpc("advance", now=float(now))
        return self._packets_from(resp)

    def next_timer(self) -> float | None:
        resp = self._rpc("next_timer")
        at = resp.get("at", resp.get("next_timer"))
        return float(at) if at is not None else None

    def get_state(self) -> NodeState:
        resp = self._rpc("get_state")
        st = state_from_wire(resp["state"])
        st.pos = self.pos
        st.range = self.range
        return st

    def close(self) -> None:
        """Tear down the child. Never blocks on a wedged RPC (kill, don't shutdown-RPC)."""
        # Kill first without taking _lock so an in-flight readline unblocks and
        # releases _lock; then take the lock to clear bookkeeping.
        self._kill_proc()
        with self._lock:
            self._proc = None
            if self._log is not None:
                try:
                    self._log.close()
                except Exception:
                    pass
                self._log = None

    def __del__(self) -> None:
        try:
            self.close()
        except Exception:
            pass
