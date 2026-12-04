"""Guardrails for agent-facing text after ablation prune (keep condition C)."""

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
    if _ablation_condition() == "A":
        pytest.skip("ablation condition A restores pre-prune agent text")


def test_agents_md_is_minimal() -> None:
    text = (ROOT / "AGENTS.md").read_text(encoding="utf-8")
    assert len(text.encode("utf-8")) <= 250
    assert "BEGIN BEADS" not in text
    assert "TodoWrite" not in text
    assert "design.md" not in text
    assert "bd prime" not in text


def test_no_always_apply_beads_rule() -> None:
    assert not (ROOT / ".cursor/rules/beads.mdc").is_file()


def test_no_beads_skill_body() -> None:
    assert not (ROOT / ".agents/skills/beads/SKILL.md").is_file()


def test_no_claude_md() -> None:
    assert not (ROOT / "CLAUDE.md").is_file()


def test_design_md_does_not_restate_param_defaults() -> None:
    path = ROOT / "design.md"
    if not path.is_file():
        return
    text = path.read_text(encoding="utf-8")
    assert "ROUTE_REFRESH_INTERVAL = 3.0" not in text
    assert "FG_TIMEOUT = 9.0" not in text
    assert "jq_jitter = 0.010" not in text
    assert "def configure(self, node_id: NodeId" not in text


def test_odmrp_spec_does_not_embed_nonexecutable_gherkin() -> None:
    path = ROOT / "specs/odmrp/spec.md"
    if not path.is_file():
        return
    text = path.read_text(encoding="utf-8")
    assert "```gherkin" not in text
    assert re.search(r"default 3\.0 s", text) is None
