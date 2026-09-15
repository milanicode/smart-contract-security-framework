"""Enforcement tests: prove the framework REJECTS invalid security states.

These are hermetic (no forge/slither): they seed real ledger records through
the runner using the tool-free adapters (project_artifact, traceability) for
the always-applicable process checks, then corrupt state and assert the gate
emits the correct stable error code. Each test asserts the TARGET code is
present; the gate legitimately reports other errors too (e.g. E001 for the
toolchain checks that were never run), which is exactly the fail-closed
behavior we want.
"""

import json

import pytest

from sfsec.gate import run_gate
from sfsec.ledger import Ledger, compute_record_hash
from sfsec.project import Project
from sfsec.runner import run_check


def codes(project_root):
    result = run_gate(Project(project_root))
    return {e.code for e in result.errors}, result


def seed_proc_pass(project_root, check_id):
    """Produce a genuine PASS record for a tool-free process check."""
    project = Project(project_root)
    from sfsec.checklist import load_checks

    check = load_checks(project)[check_id]
    return run_check(project, check, {"type": "tool", "id": "test"})


# --------------------------------------------------------------- clean seed --
def test_seeded_process_checks_pass_and_are_pass(temp_project):
    """Sanity: the tool-free process checks reach real PASS on a valid project."""
    rec1 = seed_proc_pass(temp_project, "SEC-PROC-001")
    rec2 = seed_proc_pass(temp_project, "SEC-PROC-002")
    assert rec1["status"] == "PASS", rec1
    assert rec2["status"] == "PASS", rec2


# ------------------------------------------------------- E001 skipped check --
def test_skipped_check_is_rejected(temp_project):
    """An applicable check that was never verified fails the gate (E001)."""
    found, _ = codes(temp_project)
    assert "E001" in found


# ----------------------------------------------------- E010 missing artifacts --
def test_missing_threat_model_is_rejected(temp_project):
    (temp_project / ".security" / "threat-model.yaml").unlink()
    found, _ = codes(temp_project)
    assert "E010" in found


def test_missing_invariants_is_rejected(temp_project):
    (temp_project / ".security" / "invariants.yaml").unlink()
    found, _ = codes(temp_project)
    assert "E010" in found


def test_broken_traceability_is_rejected(temp_project):
    """Remove an invariant's tests -> traceability breaks (E010)."""
    import yaml

    inv_path = temp_project / ".security" / "invariants.yaml"
    data = yaml.safe_load(inv_path.read_text())
    data["invariants"][0]["tests"] = []
    inv_path.write_text(yaml.safe_dump(data))
    found, _ = codes(temp_project)
    assert "E010" in found


# ---------------------------------------------------------- E005 unverified --
def test_explicit_unverified_is_rejected(temp_project):
    project = Project(temp_project)
    ledger = Ledger(project)
    seq, rid = ledger.reserve_record_id()
    from sfsec.checklist import load_checks
    from sfsec.runner import _base_record

    check = load_checks(project)["SEC-TEST-002"]
    rec = _base_record(project, check, {"type": "agent", "id": "x"}, seq, rid)
    rec["status"] = "UNVERIFIED"
    rec["missing"] = ["never ran the suite"]
    ledger.append(rec)
    found, _ = codes(temp_project)
    assert "E005" in found


# ------------------------------------------------------------- E003 failure --
def test_fail_state_is_rejected(temp_project):
    project = Project(temp_project)
    ledger = Ledger(project)
    seq, rid = ledger.reserve_record_id()
    from sfsec.checklist import load_checks
    from sfsec.runner import _base_record

    check = load_checks(project)["SEC-TEST-002"]
    rec = _base_record(project, check, {"type": "tool", "id": "t"}, seq, rid)
    rec["status"] = "FAIL"
    rec["findings"] = ["FND-001"]
    rec["notes"] = "FND-001: suite failing"
    ledger.append(rec)
    found, _ = codes(temp_project)
    assert "E003" in found


# ------------------------------------------------------------- E004 blocked --
def test_blocked_where_prohibited_is_rejected(temp_project):
    project = Project(temp_project)
    ledger = Ledger(project)
    seq, rid = ledger.reserve_record_id()
    from sfsec.checklist import load_checks
    from sfsec.runner import _base_record

    check = load_checks(project)["SEC-TEST-005"]  # blocking_allowed defaults false
    rec = _base_record(project, check, {"type": "tool", "id": "t"}, seq, rid)
    rec["status"] = "BLOCKED"
    rec["blocked"] = {"reason_code": "missing_tool", "detail": "slither absent"}
    rec["missing"] = ["tool availability: slither absent"]
    ledger.append(rec)
    found, _ = codes(temp_project)
    assert "E004" in found


# ---------------------------------------------------- E011 N/A contradiction --
def test_not_applicable_on_always_check_is_rejected(temp_project):
    """Explicit NOT_APPLICABLE on an always-applicable check is a contradiction.
    The runner refuses to even write it; the gate would also reject it."""
    from sfsec.checklist import load_checks
    from sfsec.runner import RunnerError

    project = Project(temp_project)
    check = load_checks(project)["SEC-PROC-001"]
    with pytest.raises(RunnerError):
        run_check(
            project, check, {"type": "agent", "id": "x"},
            not_applicable_justification="nah",
        )


def test_forged_not_applicable_record_is_rejected_by_gate(temp_project):
    """Even if a NOT_APPLICABLE record is forced into the ledger, the gate
    catches the contradiction (E011)."""
    project = Project(temp_project)
    ledger = Ledger(project)
    seq, rid = ledger.reserve_record_id()
    from sfsec.checklist import load_checks
    from sfsec.runner import _base_record

    check = load_checks(project)["SEC-TEST-001"]  # always applicable
    rec = _base_record(project, check, {"type": "agent", "id": "x"}, seq, rid)
    rec["status"] = "NOT_APPLICABLE"
    rec["justification"] = "pretending this does not apply"
    ledger.append(rec)
    found, _ = codes(temp_project)
    assert "E011" in found


# --------------------------------------------------------------- E007 stale --
def test_stale_pass_is_rejected(temp_project, git):
    """A PASS goes stale when an affected artifact changes afterwards."""
    seed_proc_pass(temp_project, "SEC-PROC-001")
    # SEC-PROC-001 affected_artifacts include src/**/*.sol
    (temp_project / "src" / "Vault.sol").write_text(
        (temp_project / "src" / "Vault.sol").read_text() + "\n// touched\n"
    )
    git(temp_project, "add", "-A")
    git(temp_project, "commit", "-m", "modify source")
    _, result = codes(temp_project)
    stale_errors = [e for e in result.errors if e.code == "E007" and e.check_id == "SEC-PROC-001"]
    assert stale_errors, [e.to_dict() for e in result.errors]


# ---------------------------------------------------- E002 false / tampered PASS --
def test_false_pass_missing_evidence_artifact_is_rejected(temp_project):
    """Delete a PASS record's evidence artifact -> gate detects it (E002)."""
    rec = seed_proc_pass(temp_project, "SEC-PROC-001")
    artifact_rel = rec["evidence"][0]["artifacts"][0]["path"]
    (temp_project / artifact_rel).unlink()
    _, result = codes(temp_project)
    e002 = [e for e in result.errors if e.code == "E002" and e.check_id == "SEC-PROC-001"]
    assert e002, [e.to_dict() for e in result.errors]


def test_tampered_evidence_artifact_is_rejected(temp_project):
    """Modify a PASS record's evidence artifact -> hash mismatch (E002)."""
    rec = seed_proc_pass(temp_project, "SEC-PROC-001")
    artifact_rel = rec["evidence"][0]["artifacts"][0]["path"]
    (temp_project / artifact_rel).write_text('{"tampered": true}')
    _, result = codes(temp_project)
    e002 = [e for e in result.errors if e.code == "E002" and e.check_id == "SEC-PROC-001"]
    assert e002


def test_handedited_pass_without_evidence_is_rejected(temp_project):
    """A hand-written PASS with no evidence at all -> E002 (and breaks nothing
    else because we write it through the ledger to keep the chain valid)."""
    project = Project(temp_project)
    ledger = Ledger(project)
    seq, rid = ledger.reserve_record_id()
    from sfsec.checklist import load_checks
    from sfsec.runner import _base_record

    check = load_checks(project)["SEC-TEST-002"]
    rec = _base_record(project, check, {"type": "agent", "id": "liar"}, seq, rid)
    rec["status"] = "PASS"  # no evidence attached
    ledger.append(rec)
    _, result = codes(temp_project)
    e002 = [e for e in result.errors if e.code == "E002" and e.check_id == "SEC-TEST-002"]
    assert e002


# ----------------------------------------------------- E008 ledger integrity --
def test_broken_hash_chain_is_rejected(temp_project):
    seed_proc_pass(temp_project, "SEC-PROC-001")
    seed_proc_pass(temp_project, "SEC-PROC-002")
    ledger_path = temp_project / ".security" / "ledger" / "records.jsonl"
    lines = ledger_path.read_text().splitlines()
    rec = json.loads(lines[0])
    rec["status"] = "FAIL"  # tamper content without fixing the hash
    lines[0] = json.dumps(rec, separators=(",", ":"), sort_keys=True)
    ledger_path.write_text("\n".join(lines) + "\n")
    found, _ = codes(temp_project)
    assert "E008" in found


def test_deleted_ledger_line_breaks_chain(temp_project):
    seed_proc_pass(temp_project, "SEC-PROC-001")
    seed_proc_pass(temp_project, "SEC-PROC-002")
    ledger_path = temp_project / ".security" / "ledger" / "records.jsonl"
    lines = ledger_path.read_text().splitlines()
    ledger_path.write_text(lines[1] + "\n")  # drop the first record
    found, _ = codes(temp_project)
    assert "E008" in found


# ------------------------------------------------------- E009 version drift --
def test_framework_version_mismatch_is_rejected(temp_project):
    import yaml

    cfg_path = temp_project / ".security" / "config.yaml"
    cfg = yaml.safe_load(cfg_path.read_text())
    cfg["framework_version"] = "9.9.9"
    cfg_path.write_text(yaml.safe_dump(cfg))
    found, _ = codes(temp_project)
    assert "E009" in found


# ------------------------------------------------- record hash recomputation --
def test_record_hash_is_deterministic(temp_project):
    rec = seed_proc_pass(temp_project, "SEC-PROC-001")
    assert rec["record_hash"] == compute_record_hash(rec)


def test_generated_paths_do_not_dirty_source_tree(temp_project):
    """Writing ledger/evidence (framework outputs) must not make the source
    tree count as dirty; otherwise every honest run self-invalidates."""
    from sfsec import gitinfo

    seed_proc_pass(temp_project, "SEC-PROC-001")  # writes ledger + evidence
    assert gitinfo.is_dirty(temp_project)  # raw: yes, uncommitted outputs exist
    assert not gitinfo.source_tree_dirty(temp_project)  # but source is clean


def test_ledger_changes_do_not_cause_staleness(temp_project):
    """Appending later records must not make an earlier PASS stale."""
    from sfsec.project import Project
    from sfsec.state import resolve_states

    seed_proc_pass(temp_project, "SEC-PROC-001")
    seed_proc_pass(temp_project, "SEC-PROC-002")  # appends more ledger/evidence
    states = resolve_states(Project(temp_project))
    assert not states["SEC-PROC-001"].stale
