"""The final security gate: deterministic, independent, fail-closed.

The gate re-derives everything from the checklist, the ledger, and the
repository. It does not trust the runner, an agent, or any cached state.

Error codes (stable API — CI and reports key off these):

  E001  applicable check has no ledger record
  E002  PASS record's evidence is invalid/incomplete (missing types, missing
        analysis/review, artifact missing or hash mismatch, dirty tree,
        dependency FAIL/BLOCKED)
  E003  unresolved FAIL at/above policy severity
  E004  BLOCKED where blocking is not tolerated
  E005  UNVERIFIED where verification is required
  E006  re-execution disagrees with recorded result (--exec mode)
  E007  evidence is stale (affected artifacts changed / check definition changed
        / unknown commit)
  E008  ledger integrity failure (schema, hash chain, sequence, JSON)
  E009  framework version inconsistency (config vs framework vs records)
  E010  required project artifacts missing/invalid or traceability broken
  E011  NOT_APPLICABLE without justification, or contradicting applicability

"Security verification complete" MEANS: this gate exits 0. Nothing else.
"""

from dataclasses import dataclass, field
from typing import Any

from sfsec import framework
from sfsec.adapters import RunContext, get_adapter
from sfsec.framework import severity_at_least
from sfsec.ledger import Ledger
from sfsec.project import Project
from sfsec.runner import validate_pass_record
from sfsec.state import CheckState, resolve_states


@dataclass
class GateError:
    code: str
    message: str
    check_id: str | None = None

    def to_dict(self) -> dict[str, Any]:
        return {"code": self.code, "message": self.message, "check_id": self.check_id}


@dataclass
class GateResult:
    passed: bool
    errors: list[GateError] = field(default_factory=list)
    states: dict[str, CheckState] = field(default_factory=dict)


def _version_mm(version: str) -> str:
    return ".".join(version.split(".")[:2])


def run_gate(project: Project, execute: bool = False) -> GateResult:
    errors: list[GateError] = []
    policy = project.policy
    fail_on = policy["fail_on"]

    # E008 — ledger integrity first: nothing downstream is meaningful if the
    # ledger is corrupt.
    ledger = Ledger(project)
    for problem in ledger.verify():
        errors.append(GateError("E008", problem))

    # E009 — version consistency.
    fw_version = framework.framework_version()
    cfg_version = project.config["framework_version"]
    if _version_mm(fw_version) != _version_mm(cfg_version):
        errors.append(
            GateError(
                "E009",
                f"project config pins framework {cfg_version} but installed framework is "
                f"{fw_version} (major.minor must match; see docs/COMPATIBILITY.md)",
            )
        )
    for rec in ledger.read_records():
        if rec["framework_version"].split(".")[0] != fw_version.split(".")[0]:
            errors.append(
                GateError(
                    "E009",
                    f"record {rec['record_id']} written by framework "
                    f"{rec['framework_version']}, incompatible with {fw_version}",
                    rec["check_id"],
                )
            )

    states = resolve_states(project)

    for state in states.values():
        check = state.check
        cid = state.check_id
        severity = check["severity"]
        gates_here = severity_at_least(severity, fail_on)
        if not state.applicable:
            continue

        if state.record is None:
            if gates_here:
                errors.append(
                    GateError("E001", f"{cid} ({severity}) has never been verified", cid)
                )
            continue

        recorded = state.recorded_status

        if state.stale and recorded in ("PASS", "NOT_APPLICABLE") and gates_here:
            errors.append(
                GateError(
                    "E007",
                    f"{cid}: {recorded} evidence is stale: " + "; ".join(state.stale_reasons),
                    cid,
                )
            )
            continue

        if recorded == "PASS" and not state.stale:
            for problem in validate_pass_record(state.record, check, project):
                errors.append(GateError("E002", f"{cid}: {problem}", cid))
            for dep in check.get("depends_on", []):
                dep_state = states.get(dep)
                if dep_state and dep_state.status in ("FAIL", "BLOCKED"):
                    errors.append(
                        GateError(
                            "E002",
                            f"{cid}: PASS while dependency {dep} is {dep_state.status}",
                            cid,
                        )
                    )
        elif recorded == "FAIL" and gates_here:
            errors.append(
                GateError(
                    "E003",
                    f"{cid} ({severity}) is FAIL with unresolved findings "
                    f"{state.record.get('findings')}",
                    cid,
                )
            )
        elif recorded == "BLOCKED":
            allow_below = policy.get("allow_blocked_below", "none")
            tolerated = (
                check.get("blocking_allowed", False)
                and allow_below != "none"
                and not severity_at_least(severity, allow_below)
            )
            if not tolerated and gates_here:
                reason = (state.record.get("blocked") or {}).get("detail", "?")
                errors.append(
                    GateError("E004", f"{cid} ({severity}) is BLOCKED: {reason}", cid)
                )
        elif recorded == "UNVERIFIED" and gates_here:
            missing = "; ".join(state.record.get("missing") or ["no detail recorded"])
            errors.append(GateError("E005", f"{cid} ({severity}) is UNVERIFIED: {missing}", cid))
        elif recorded == "NOT_APPLICABLE":
            if not state.record.get("justification"):
                errors.append(
                    GateError("E011", f"{cid}: NOT_APPLICABLE without justification", cid)
                )
            from sfsec.checklist import explicit_na_contradicts

            contradiction = explicit_na_contradicts(check, project)
            if contradiction:
                errors.append(GateError("E011", f"{cid}: {contradiction}", cid))

    # E010 — required artifacts + traceability, re-validated directly (not via
    # ledger records) so removing the artifact after a PASS is still caught.
    from sfsec.adapters.artifact import project_artifact
    from sfsec.adapters.traceability import traceability

    gate_ctx = RunContext(project=project, record_id="gate-scratch")
    for artifact in policy.get("required_artifacts", ["threat-model", "invariants"]):
        res = project_artifact(gate_ctx, {"artifact": artifact})
        if not res.ok:
            errors.append(GateError("E010", f"required artifact '{artifact}': {res.summary}"))
    trace = traceability(gate_ctx, {})
    if not trace.ok:
        for violation in trace.finding_summaries:
            errors.append(GateError("E010", f"traceability: {violation}"))

    # E006 — optional deep mode: re-execute automated steps of PASS checks and
    # compare with the recorded claim. This is the CI-side defense against a
    # fabricated (chain-rewritten) ledger.
    if execute:
        for state in states.values():
            if not state.applicable or state.status != "PASS":
                continue
            for step in state.check["procedure"]:
                if step["type"] != "automated":
                    continue
                adapter = get_adapter(step["adapter"])
                ctx = RunContext(project=project, record_id=f"gate-reexec-{state.check_id}")
                result = adapter(ctx, step.get("adapter_args", {}))
                if result.blocked_reason:
                    errors.append(
                        GateError(
                            "E006",
                            f"{state.check_id}: recorded PASS but adapter "
                            f"'{step['adapter']}' is now unavailable: {result.summary}",
                            state.check_id,
                        )
                    )
                elif not result.ok:
                    errors.append(
                        GateError(
                            "E006",
                            f"{state.check_id}: recorded PASS but re-execution of "
                            f"'{step['adapter']}' fails: {result.summary}",
                            state.check_id,
                        )
                    )

    return GateResult(passed=not errors, errors=errors, states=states)
