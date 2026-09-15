"""Check runner: executes a check's procedure and writes the ledger record.

This is the ONLY component that decides a status, and it decides fail-closed:

    BLOCKED   if any automated step's tool is unavailable
    FAIL      if any automated step's acceptance evaluation fails
    UNVERIFIED if any required evidence type or required analysis/review
              contribution is missing
    PASS      only when: every automated step ok, every required_evidence type
              present, analysis evidence present for hybrid/manual checks,
              human review present where required, and no dependency is
              FAIL/BLOCKED

Agent/human analysis enters exclusively as files passed via --analysis /
--review-file: the runner copies them into the evidence store, hashes them, and
attributes them. A bare assertion has no pathway into a record.
"""

from dataclasses import dataclass
from pathlib import Path
from typing import Any

from sfsec import framework, gitinfo
from sfsec.adapters import AdapterResult, RunContext, get_adapter
from sfsec.adapters._exec import now_iso
from sfsec.canonical import hash_file
from sfsec.checklist import (
    check_definition_hash,
    checklist_schema_version,
    explicit_na_contradicts,
    is_applicable,
)
from sfsec.ledger import Ledger
from sfsec.project import Project


class RunnerError(RuntimeError):
    pass


@dataclass
class AnalysisInput:
    path: Path
    author_type: str  # agent | human
    author_id: str


@dataclass
class ReviewInput:
    path: Path
    reviewer: str


def _base_record(project: Project, check: dict[str, Any], actor: dict[str, str],
                 seq: int, record_id: str) -> dict[str, Any]:
    return {
        "record_id": record_id,
        "sequence": seq,
        "prev_record_hash": "sha256:GENESIS",  # finalized by Ledger.append
        "framework_version": framework.framework_version(),
        "checklist_schema_version": checklist_schema_version(project),
        "check_id": check["id"],
        "check_version": check["version"],
        "check_definition_hash": check_definition_hash(check),
        "timestamp": now_iso(),
        "repo": {
            "commit": gitinfo.head_commit(project.root),
            "branch": gitinfo.branch(project.root),
            "remote": gitinfo.remote_url(project.root),
            "dirty": gitinfo.source_tree_dirty(project.root),
        },
        "actor": actor,
        "evidence": [],
        "justification": None,
        "blocked": None,
        "missing": [],
        "findings": [],
        "notes": None,
        "record_hash": "sha256:PENDING",
    }


def _analysis_evidence(ctx: RunContext, analysis: AnalysisInput, ev_type: str) -> dict[str, Any]:
    content = analysis.path.read_text()
    saved = ctx.save_artifact(f"{ev_type}-{analysis.path.name}", content)
    first_line = next((line.strip() for line in content.splitlines() if line.strip()), "")
    return {
        "type": ev_type,
        "class": "analysis",
        "summary": first_line[:300] or f"{ev_type} ({analysis.path.name})",
        "artifacts": [saved],
        "author": {"type": analysis.author_type, "id": analysis.author_id},
    }


def run_check(
    project: Project,
    check: dict[str, Any],
    actor: dict[str, str],
    analyses: list[AnalysisInput] | None = None,
    review: ReviewInput | None = None,
    not_applicable_justification: str | None = None,
    notes: str | None = None,
) -> dict[str, Any]:
    """Execute one check end-to-end and append the resulting ledger record."""
    ledger = Ledger(project)
    seq, record_id = ledger.reserve_record_id()
    ctx = RunContext(project=project, record_id=record_id)
    record = _base_record(project, check, actor, seq, record_id)
    record["notes"] = notes

    # -- explicit NOT_APPLICABLE path -----------------------------------------
    if not_applicable_justification is not None:
        contradiction = explicit_na_contradicts(check, project)
        if contradiction:
            raise RunnerError(
                f"{check['id']}: NOT_APPLICABLE rejected: {contradiction}"
            )
        record["status"] = "NOT_APPLICABLE"
        record["justification"] = not_applicable_justification
        return ledger.append(record)

    if not is_applicable(check, project):
        raise RunnerError(
            f"{check['id']} is not applicable to this project (derived from predicates); "
            "no record is needed"
        )

    # -- execute procedure steps ----------------------------------------------
    evidence: list[dict[str, Any]] = []
    finding_summaries: list[str] = []
    missing: list[str] = []
    blocked: dict[str, str] | None = None
    any_step_failed = False

    needs_analysis = any(step["type"] == "agent_analysis" for step in check["procedure"])
    needs_review = (
        any(step["type"] == "human_review" for step in check["procedure"])
        or check.get("human_review_required", False)
    )

    for step in check["procedure"]:
        if step["type"] != "automated":
            continue
        adapter = get_adapter(step["adapter"])
        result: AdapterResult = adapter(ctx, step.get("adapter_args", {}))
        evidence.extend(result.evidence)
        finding_summaries.extend(result.finding_summaries)
        if result.blocked_reason:
            blocked = {"reason_code": result.blocked_reason, "detail": result.blocked_detail or ""}
            break
        if not result.ok:
            any_step_failed = True

    # -- attach analysis / review contributions -------------------------------
    for analysis in analyses or []:
        evidence.append(_analysis_evidence(ctx, analysis, "reasoning_note"))
    if review is not None:
        evidence.append(
            _analysis_evidence(
                ctx,
                AnalysisInput(path=review.path, author_type="human", author_id=review.reviewer),
                "human_review_note",
            )
        )

    record["evidence"] = evidence

    # -- decide status (fail-closed) ------------------------------------------
    if blocked:
        record["status"] = "BLOCKED"
        record["blocked"] = blocked
        record["missing"] = ["tool availability: " + blocked["detail"]]
        return ledger.append(record)

    if any_step_failed:
        record["status"] = "FAIL"
        fid = ledger.next_finding_id()
        record["findings"] = [fid]
        record["notes"] = (notes + "\n" if notes else "") + (
            f"{fid}: " + " | ".join(finding_summaries[:20])
        )
        return ledger.append(record)

    present_types = {e["type"] for e in evidence}
    for required in check["required_evidence"]:
        if required not in present_types:
            missing.append(f"required evidence type '{required}' not provided")
    if needs_analysis and not any(e["class"] == "analysis" for e in evidence):
        missing.append("agent_analysis step requires an --analysis file with --author")
    if needs_review and not any(e["type"] == "human_review_note" for e in evidence):
        missing.append("human review required: provide --review-file and --reviewed-by")

    # dependencies must not be FAIL/BLOCKED for a PASS
    latest = ledger.latest_by_check()
    for dep in check.get("depends_on", []):
        dep_status = latest.get(dep, {}).get("status", "UNVERIFIED")
        if dep_status in ("FAIL", "BLOCKED"):
            missing.append(f"dependency {dep} is {dep_status}")

    if missing:
        record["status"] = "UNVERIFIED"
        record["missing"] = missing
        return ledger.append(record)

    record["status"] = "PASS"
    return ledger.append(record)


def validate_pass_record(
    record: dict[str, Any], check: dict[str, Any], project: Project
) -> list[str]:
    """Independent re-validation of a PASS record's evidence (used by the gate;
    intentionally does NOT trust that the runner behaved)."""
    errors: list[str] = []
    present_types = {e["type"] for e in record.get("evidence", [])}
    for required in check["required_evidence"]:
        if required not in present_types:
            errors.append(f"PASS lacks required evidence type '{required}'")

    needs_analysis = check["verification"] in ("hybrid", "manual") or any(
        s["type"] == "agent_analysis" for s in check["procedure"]
    )
    if needs_analysis and not any(
        e.get("class") == "analysis" for e in record.get("evidence", [])
    ):
        errors.append("PASS on hybrid/manual check lacks analysis-class evidence")

    needs_review = check.get("human_review_required", False) or any(
        s["type"] == "human_review" for s in check["procedure"]
    )
    if needs_review and not any(
        e.get("type") == "human_review_note" for e in record.get("evidence", [])
    ):
        errors.append("PASS lacks required human_review_note evidence")

    if check["verification"] in ("automated", "hybrid") and not any(
        e.get("class") == "deterministic" for e in record.get("evidence", [])
    ):
        errors.append("PASS on automated/hybrid check has no deterministic evidence")

    for e in record.get("evidence", []):
        if e.get("class") == "deterministic" and e.get("exit_code") not in (0,) and (
            e.get("type") != "static_analysis_output"
        ):
            # slither legitimately exits non-zero when findings exist and are triaged;
            # all other deterministic evidence must have succeeded to support PASS
            errors.append(
                f"deterministic evidence '{e.get('type')}' has exit_code="
                f"{e.get('exit_code')} but record claims PASS"
            )
        for artifact in e.get("artifacts", []):
            path = project.root / artifact["path"]
            if not path.exists():
                errors.append(f"evidence artifact missing: {artifact['path']}")
            elif hash_file(path) != artifact["sha256"]:
                errors.append(f"evidence artifact hash mismatch (tampered?): {artifact['path']}")

    if record["repo"]["dirty"] and not project.policy.get("allow_dirty_evidence", False):
        errors.append("evidence was recorded on a dirty working tree (policy forbids)")
    return errors
