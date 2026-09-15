"""Report generation — exclusively from the ledger and repository state.

The report never claims "the contract is secure". It states: what was verified,
against which framework version, at which commit, with what evidence — and,
just as prominently, what was NOT verified.
"""

from datetime import UTC, datetime
from typing import Any

import jsonschema

from sfsec import framework, gitinfo
from sfsec.gate import GateResult, run_gate
from sfsec.project import Project

STANDING_LIMITATIONS = [
    "This report covers only the checks listed, at the stated commit, with the "
    "stated evidence. It is not a claim that the system is secure.",
    "Analysis-class evidence (agent/human reasoning) is attributed judgment, not "
    "mechanical proof; it can be wrong.",
    "Automated tools detect only the classes of issues they implement detectors for.",
    "The security checklist in framework 0.x is a seed set validating the "
    "architecture; it is NOT a comprehensive vulnerability catalogue.",
]


def build_report(project: Project, gate_result: GateResult | None = None) -> dict[str, Any]:
    gate_result = gate_result or run_gate(project)
    states = gate_result.states

    counts = {"PASS": 0, "FAIL": 0, "NOT_APPLICABLE": 0, "BLOCKED": 0, "UNVERIFIED": 0, "STALE": 0}
    ev_classes = {"automated_only": 0, "hybrid": 0, "analysis_only": 0}
    checks_out: list[dict[str, Any]] = []
    unverified_areas: list[str] = []
    findings: list[dict[str, Any]] = []

    for state in sorted(states.values(), key=lambda s: s.check_id):
        counts[state.status] += 1
        if state.stale:
            counts["STALE"] += 1
        record = state.record
        evidence = record.get("evidence", []) if record else []
        classes = {e.get("class") for e in evidence}
        if state.status == "PASS":
            if classes == {"deterministic"}:
                ev_classes["automated_only"] += 1
            elif "deterministic" in classes:
                ev_classes["hybrid"] += 1
            else:
                ev_classes["analysis_only"] += 1
        if state.applicable and state.status in ("UNVERIFIED", "BLOCKED"):
            why = "stale evidence" if state.stale else state.status.lower()
            unverified_areas.append(f"{state.check_id}: {state.check['title']} ({why})")
        if record:
            for fid in record.get("findings") or []:
                resolved = state.status == "PASS"
                findings.append(
                    {
                        "id": fid,
                        "check_id": state.check_id,
                        "status": "resolved" if resolved else "open",
                        "summary": (record.get("notes") or "")[:300],
                    }
                )
        checks_out.append(
            {
                "check_id": state.check_id,
                "title": state.check["title"],
                "severity": state.check["severity"],
                "status": state.status,
                "stale": state.stale,
                "verification": state.check["verification"],
                "record_id": record["record_id"] if record else None,
                "verified_at": record["timestamp"] if record else None,
                "verified_commit": record["repo"]["commit"] if record else None,
                "evidence_types": sorted({e["type"] for e in evidence}),
                "human_reviewed": any(e["type"] == "human_review_note" for e in evidence),
                "justification": record.get("justification") if record else None,
                "blocked_reason": (record.get("blocked") or {}).get("detail")
                if record
                else None,
                "missing": (record.get("missing") or []) if record else [],
                "findings": (record.get("findings") or []) if record else [],
            }
        )

    assumptions: list[str] = []
    assumptions_path = project.artifact_path("assumptions")
    if assumptions_path.exists():
        for line in assumptions_path.read_text().splitlines():
            if line.strip().startswith("- "):
                assumptions.append(line.strip()[2:])

    report = {
        "report_version": "1.0",
        "generated_at": datetime.now(UTC).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "framework_version": framework.framework_version(),
        "project": project.config["project"]["name"],
        "repo": {
            "commit": gitinfo.head_commit(project.root),
            "branch": gitinfo.branch(project.root),
            "dirty": gitinfo.source_tree_dirty(project.root),
        },
        "gate": {
            "passed": gate_result.passed,
            "errors": [e.to_dict() for e in gate_result.errors],
        },
        "summary": {"counts": counts, "evidence_classes": ev_classes},
        "checks": checks_out,
        "findings": findings,
        "unverified_areas": unverified_areas,
        "assumptions": assumptions,
        "limitations": list(STANDING_LIMITATIONS),
    }
    jsonschema.validate(report, framework.load_schema("report"))
    return report


def render_markdown(report: dict[str, Any]) -> str:
    lines: list[str] = []
    gate = report["gate"]
    counts = report["summary"]["counts"]
    lines.append(f"# Security Verification Report — {report['project']}")
    lines.append("")
    lines.append(f"- Generated: {report['generated_at']}")
    lines.append(f"- Framework version: {report['framework_version']}")
    commit = report["repo"]["commit"]
    dirty = " (DIRTY WORKING TREE)" if report["repo"]["dirty"] else ""
    lines.append(f"- Commit: `{commit}`{dirty}")
    lines.append(f"- Gate: {'PASSED' if gate['passed'] else 'FAILED'}")
    lines.append("")
    lines.append(
        "> This report states what was verified, against which framework version, "
        "at which commit, with what evidence. It makes no universal safety claim."
    )
    lines.append("")
    lines.append("## Summary")
    lines.append("")
    lines.append("| PASS | FAIL | N/A | BLOCKED | UNVERIFIED | stale |")
    lines.append("| ---- | ---- | --- | ------- | ---------- | ----- |")
    lines.append(
        f"| {counts['PASS']} | {counts['FAIL']} | {counts['NOT_APPLICABLE']} | "
        f"{counts['BLOCKED']} | {counts['UNVERIFIED']} | {counts['STALE']} |"
    )
    ev = report["summary"]["evidence_classes"]
    lines.append("")
    lines.append(
        f"Evidence basis of PASSes — automated only: {ev['automated_only']}, "
        f"automated + reasoning: {ev['hybrid']}, reasoning only: {ev['analysis_only']}."
    )
    if not gate["passed"]:
        lines.append("")
        lines.append("## Gate errors")
        lines.append("")
        for err in gate["errors"]:
            lines.append(f"- **{err['code']}** {err['message']}")
    lines.append("")
    lines.append("## Checks")
    lines.append("")
    lines.append("| ID | Title | Severity | Status | Evidence | Human review |")
    lines.append("| -- | ----- | -------- | ------ | -------- | ------------ |")
    for check in report["checks"]:
        status = check["status"] + (" (stale)" if check["stale"] else "")
        evidence = ", ".join(check["evidence_types"]) or "—"
        human = "yes" if check["human_reviewed"] else "no"
        lines.append(
            f"| {check['check_id']} | {check['title']} | {check['severity']} | "
            f"{status} | {evidence} | {human} |"
        )
    if report["findings"]:
        lines.append("")
        lines.append("## Findings")
        lines.append("")
        for finding in report["findings"]:
            lines.append(
                f"- **{finding['id']}** ({finding['status']}, {finding['check_id']}): "
                f"{finding.get('summary', '')}"
            )
    lines.append("")
    lines.append("## Not verified")
    lines.append("")
    if report["unverified_areas"]:
        for area in report["unverified_areas"]:
            lines.append(f"- {area}")
    else:
        lines.append("- All applicable checks have current evidence.")
    if report["assumptions"]:
        lines.append("")
        lines.append("## Assumptions")
        lines.append("")
        for assumption in report["assumptions"]:
            lines.append(f"- {assumption}")
    lines.append("")
    lines.append("## Limitations")
    lines.append("")
    for limitation in report["limitations"]:
        lines.append(f"- {limitation}")
    lines.append("")
    return "\n".join(lines)
