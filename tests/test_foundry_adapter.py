"""Hermetic tests for the forge_test adapter's acceptance rules.

`forge` is replaced by a fake that returns canned `forge test --json` output,
so these run without Foundry. They pin down three rules:

1. Skipped tests are never counted as executed tests.
2. A run that executed nothing (empty match or all skipped) never produces
   test-typed evidence, even with allow_empty=true, so a check that requires
   test evidence stays UNVERIFIED.
3. A per-step FOUNDRY_PROFILE does not leak into the parent environment.
"""

import json
import os
from pathlib import Path

import pytest

from sfsec.adapters import RunContext, foundry
from sfsec.adapters._exec import ExecResult
from sfsec.checklist import load_checks
from sfsec.project import Project
from sfsec.runner import AnalysisInput, run_check


def _forge_json(*statuses: str) -> str:
    results = {f"test_case_{i}": {"status": s} for i, s in enumerate(statuses)}
    return json.dumps({"test/Fake.t.sol:FakeTest": {"test_results": results}})


@pytest.fixture
def fake_forge(monkeypatch):
    """Install a fake forge; returns a dict to set stdout and inspect calls."""
    state = {"stdout": _forge_json(), "exit_code": 0, "calls": []}

    def fake_run(cmd, cwd, timeout=1800, env_overrides=None):
        state["calls"].append({"cmd": cmd, "env_overrides": env_overrides})
        return ExecResult(
            command=" ".join(cmd),
            exit_code=state["exit_code"],
            stdout=state["stdout"],
            stderr="",
            started_at="2026-01-01T00:00:00Z",
            finished_at="2026-01-01T00:00:01Z",
        )

    monkeypatch.setattr(foundry, "which", lambda _b: "/usr/bin/forge")
    monkeypatch.setattr(foundry, "run", fake_run)
    monkeypatch.setattr(foundry, "tool_version", lambda _b: "forge 0.0.0-fake")
    return state


def _ctx(project_root: Path) -> RunContext:
    return RunContext(project=Project(project_root), record_id="rec-test")


def test_passing_tests_produce_test_evidence(temp_project, fake_forge):
    fake_forge["stdout"] = _forge_json("Success", "Success")
    result = foundry.forge_test(_ctx(temp_project), {"match_test": "test_"})
    assert result.ok
    assert result.evidence[0]["type"] == "test_execution"
    assert "2 executed" in result.summary


def test_all_skipped_is_not_evidence(temp_project, fake_forge):
    """vm.skip on every matched test must not satisfy a check."""
    fake_forge["stdout"] = _forge_json("Skipped", "Skipped")
    result = foundry.forge_test(_ctx(temp_project), {"match_test": "test_"})
    assert not result.ok
    assert result.evidence[0]["type"] == "command_output"
    assert "0 executed" in result.evidence[0]["summary"]


def test_skipped_tests_are_reported_but_not_counted(temp_project, fake_forge):
    fake_forge["stdout"] = _forge_json("Success", "Skipped")
    result = foundry.forge_test(_ctx(temp_project), {"match_test": "test_"})
    assert result.ok
    summary = result.evidence[0]["summary"]
    assert "1 executed" in summary and "1 skipped" in summary


def test_allow_empty_never_yields_test_typed_evidence(temp_project, fake_forge):
    fake_forge["stdout"] = _forge_json()
    result = foundry.forge_test(
        _ctx(temp_project),
        {"match_path": "test/exploits/*", "allow_empty": True, "evidence_type": "exploit_test"},
    )
    assert result.ok  # the step itself does not fail...
    assert result.evidence[0]["type"] == "command_output"  # ...but it is not test evidence


def test_empty_match_without_allow_empty_fails(temp_project, fake_forge):
    fake_forge["stdout"] = _forge_json()
    result = foundry.forge_test(_ctx(temp_project), {"match_test": "test_Nope"})
    assert not result.ok
    assert "no tests executed" in result.summary


def test_check_requiring_tests_stays_unverified_with_zero_tests(temp_project, fake_forge, tmp_path):
    """End to end: SEC-TEST-008 requires test_execution and uses allow_empty.
    With zero matching tests and an analysis file present, the record must be
    UNVERIFIED (missing test evidence), never PASS."""
    fake_forge["stdout"] = _forge_json()
    project = Project(temp_project)
    check = load_checks(project)["SEC-TEST-008"]
    analysis = tmp_path / "analysis.md"
    analysis.write_text("Negative tests reviewed.\n")
    record = run_check(
        project,
        check,
        {"type": "agent", "id": "test"},
        analyses=[AnalysisInput(path=analysis, author_type="agent", author_id="test")],
    )
    assert record["status"] == "UNVERIFIED", record
    assert any("test_execution" in m for m in record["missing"]), record["missing"]


def test_profile_does_not_leak_into_parent_env(temp_project, fake_forge, monkeypatch):
    monkeypatch.delenv("FOUNDRY_PROFILE", raising=False)
    fake_forge["stdout"] = _forge_json("Success")
    foundry.forge_test(_ctx(temp_project), {"match_test": "test_", "profile": "ci"})
    assert fake_forge["calls"][0]["env_overrides"] == {"FOUNDRY_PROFILE": "ci"}
    assert "FOUNDRY_PROFILE" not in os.environ


def test_forge_no_tests_message_counts_as_empty_match(temp_project, fake_forge):
    """Real forge prints plain text (not JSON) and exits 0 when a filter
    matches nothing. That is an empty match, not a parse failure."""
    fake_forge["stdout"] = (
        "No tests found in project! Forge looks for functions that start with `test`\n"
    )
    result = foundry.forge_test(
        _ctx(temp_project), {"match_path": "test/exploits/*Nope*", "allow_empty": True}
    )
    assert result.ok, result.summary
    assert result.evidence[0]["type"] == "command_output"
