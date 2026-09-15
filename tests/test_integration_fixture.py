"""Integration tests: the real toolchain (forge + slither) against the fixture.

These exercise the automated adapters end-to-end and prove the two directions
that matter:

  - on the FLAWED vault, security checks FAIL / find the vulnerability;
  - on the FIXED vault, the automated checks reach genuine PASS.

Skipped automatically when forge/slither are unavailable, so the hermetic
enforcement suite remains the always-on guarantee.
"""

import shutil

import pytest

from sfsec.checklist import load_checks
from sfsec.project import Project
from sfsec.runner import run_check

pytestmark = pytest.mark.integration

FORGE = shutil.which("forge")
SLITHER = shutil.which("slither")
needs_forge = pytest.mark.skipif(not FORGE, reason="forge not on PATH")
needs_slither = pytest.mark.skipif(not SLITHER, reason="slither not on PATH")


def _apply_fix(root):
    shutil.copyfile(root / "patches" / "Vault.fixed.sol", root / "src" / "Vault.sol")


def _run(root, check_id, **kw):
    project = Project(root)
    check = load_checks(project)[check_id]
    return run_check(project, check, {"type": "tool", "id": "itest"}, **kw)


@needs_forge
def test_build_and_suite_pass_on_flawed_but_exploit_fails(temp_project):
    # The flawed vault still compiles and its non-exploit tests pass...
    assert _run(temp_project, "SEC-TEST-001")["status"] == "PASS"
    # ...but the full suite FAILS because the reentrancy exploit test fails.
    rec = _run(temp_project, "SEC-TEST-002")
    assert rec["status"] == "FAIL", rec
    assert rec["findings"]


@needs_forge
def test_suite_passes_on_fixed(temp_project, git):
    _apply_fix(temp_project)
    git(temp_project, "add", "-A")
    git(temp_project, "commit", "-m", "fix reentrancy")
    assert _run(temp_project, "SEC-TEST-001")["status"] == "PASS"
    assert _run(temp_project, "SEC-TEST-002")["status"] == "PASS"
    assert _run(temp_project, "SEC-TEST-003")["status"] == "PASS"  # invariants


@needs_slither
def test_slither_flags_reentrancy_on_flawed(temp_project):
    rec = _run(temp_project, "SEC-TEST-005")
    assert rec["status"] == "FAIL", rec


@needs_slither
def test_slither_clean_on_fixed(temp_project, git):
    _apply_fix(temp_project)
    git(temp_project, "add", "-A")
    git(temp_project, "commit", "-m", "fix reentrancy")
    rec = _run(temp_project, "SEC-TEST-005")
    # reentrancy-eth is gone; remaining findings (immutable-states) are
    # informational/optimization, below the medium fail_on threshold.
    assert rec["status"] == "PASS", rec


@needs_forge
def test_missing_tool_blocks_not_skips(temp_project, monkeypatch):
    """When an automated tool is unavailable the check is BLOCKED, never
    silently skipped or passed."""
    import sfsec.adapters.foundry as foundry

    monkeypatch.setattr(foundry, "which", lambda _b: None)
    rec = _run(temp_project, "SEC-TEST-001")
    assert rec["status"] == "BLOCKED"
    assert rec["blocked"]["reason_code"] == "missing_tool"
