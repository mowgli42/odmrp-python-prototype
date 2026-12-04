"""Guardrails for agent-facing text: no restated defaults, no beads essay spam."""

from __future__ import annotations

import re
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[3]


def _ablation_condition() -> str | None:
    path = ROOT / "ablation" / "results" / "CONDITION.txt"
    if not path.is_file():
        return None
    return path.read_text(encoding="utf-8").strip()


@pytest.fixture(autouse=True)
def _skip_preprune_condition_a() -> None:
    # Condition A restores pre-conversion prose on purpose; surface budgets apply post-prune.
    if _ablation_condition() == "A":
        pytest.skip("ablation condition A restores pre-prune agent text")


def test_agents_md_is_small_and_deduped() -> None:
    text = (ROOT / "AGENTS.md").read_text(encoding="utf-8")
    assert len(text.encode("utf-8")) <= 1200, "AGENTS.md must stay minimal"
    assert text.count("## Beads Issue Tracker") <= 1
    assert text.count("bd ready") <= 2
    assert "BEGIN BEADS CODEX SETUP" not in text
    assert "TodoWrite" not in text


def test_claude_md_is_pointer_only() -> None:
    path = ROOT / "CLAUDE.md"
    if not path.is_file():
        return
    text = path.read_text(encoding="utf-8")
    assert len(text.encode("utf-8")) <= 400
    assert "_Add your" not in text
    assert "BEGIN BEADS INTEGRATION" not in text


def test_beads_rule_is_pointer_not_manual() -> None:
    path = ROOT / ".cursor/rules/beads.mdc"
    text = path.read_text(encoding="utf-8")
    assert len(text.encode("utf-8")) <= 700
    assert "Issue Types" not in text
    assert "Priorities" not in text
    assert "bd prime" in text


def test_design_md_does_not_restate_param_defaults() -> None:
    text = (ROOT / "design.md").read_text(encoding="utf-8")
    assert "ROUTE_REFRESH_INTERVAL = 3.0" not in text
    assert "FG_TIMEOUT = 9.0" not in text
    assert "jq_jitter = 0.010" not in text
    assert "def configure(self, node_id: NodeId" not in text


def test_odmrp_spec_does_not_embed_nonexecutable_gherkin() -> None:
    text = (ROOT / "specs/odmrp/spec.md").read_text(encoding="utf-8")
    assert "```gherkin" not in text
    assert re.search(r"default 3\.0 s", text) is None


def test_tasks_md_not_checkbox_graveyard() -> None:
    text = (ROOT / "tasks.md").read_text(encoding="utf-8")
    assert "- [ ]" not in text
    assert "- [x]" not in text
    assert len(text.encode("utf-8")) <= 800
