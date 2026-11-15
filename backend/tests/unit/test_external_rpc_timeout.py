"""ExternalProcessNode RPC reads are bounded; kill unblocks wedged children."""

from __future__ import annotations

import asyncio
import sys
import time
from pathlib import Path

import pytest

from odmrp_sim.api.session import Session
from odmrp_sim.protocol.external_node import ExternalProcessNode
from odmrp_sim.sim.engine import SimMode

@pytest.fixture(scope="module")
def hang_script(tmp_path_factory) -> Path:
    """Child that never replies — reproduces the wedged-readline hang."""
    path = tmp_path_factory.mktemp("hang") / "hang_stdio_node.py"
    path.write_text(
        "#!/usr/bin/env python3\n"
        "import sys\n"
        "import time\n"
        "sys.stdin.readline()  # consume one request\n"
        "time.sleep(3600)      # never write a reply\n",
        encoding="utf-8",
    )
    return path


def test_rpc_timeout_kills_wedged_child(hang_script: Path):
    node = ExternalProcessNode(
        command=[sys.executable, str(hang_script)],
        rpc_timeout_s=0.3,
    )
    t0 = time.monotonic()
    with pytest.raises(TimeoutError, match="timed out"):
        node.configure(1, node.params, 0)
    elapsed = time.monotonic() - t0
    assert elapsed < 2.0, f"timeout took too long: {elapsed:.2f}s"
    assert node._proc is None or node._proc.poll() is not None
    node.close()


def test_interrupt_unblocks_in_flight_rpc(hang_script: Path):
    node = ExternalProcessNode(
        command=[sys.executable, str(hang_script)],
        rpc_timeout_s=30.0,
    )
    errors: list[BaseException] = []

    def _call() -> None:
        try:
            node.configure(1, node.params, 0)
        except BaseException as exc:  # noqa: BLE001 — capture for assertion
            errors.append(exc)

    import threading

    t = threading.Thread(target=_call, daemon=True)
    t.start()
    time.sleep(0.15)  # let readline block
    node.interrupt()
    t.join(timeout=2.0)
    assert not t.is_alive()
    assert errors, "expected RPC to fail after interrupt"
    node.close()


def test_session_pause_returns_while_native_would_block(hang_script: Path):
    """Pause must return even if a step is blocked on a wedged external RPC."""

    async def _run() -> None:
        sess = Session()
        # Inject a host that will hang on the first advance/get_state path:
        # replace engine step with a direct wedged RPC under the run loop.
        hung = ExternalProcessNode(
            command=[sys.executable, str(hang_script)],
            rpc_timeout_s=5.0,
        )

        def _blocking_step(_dt: float) -> int:
            hung.configure(99, hung.params, 0)
            return 0

        sess.engine.step = _blocking_step  # type: ignore[method-assign]
        await sess.run()
        await asyncio.sleep(0.05)  # let run loop enter to_thread(step)
        t0 = time.monotonic()
        await sess.pause()
        elapsed = time.monotonic() - t0
        # pause join timeout ~ rpc_timeout+1 then kill; must not hang forever
        assert elapsed < 10.0, f"pause blocked for {elapsed:.2f}s"
        assert sess.engine.mode == SimMode.PAUSED
        hung.close()

    asyncio.run(_run())
