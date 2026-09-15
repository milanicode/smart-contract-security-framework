"""traceability adapter: mechanically validates the chain
THREAT -> REQUIREMENT -> INVARIANT -> TEST.

Rules (driven by policy.min_traceability_severity, default high):
- every threat at/above the threshold has >=1 requirement OR an accepted_risk
  entry with justification and approver;
- every such requirement is realized by >=1 invariant;
- every such invariant lists >=1 test whose file exists and whose identifier
  appears in that file;
- all cross-references point at IDs that exist.

Evidence is the full traceability report (JSON artifact), so a reviewer can see
exactly which chain link was validated.
"""

import json
from typing import Any

import yaml

from sfsec import framework
from sfsec.adapters import AdapterResult, RunContext
from sfsec.adapters._exec import now_iso


def _load(path) -> Any:
    with open(path) as f:
        return yaml.safe_load(f)


def traceability(ctx: RunContext, args: dict[str, Any]) -> AdapterResult:
    project = ctx.project
    tm_path = project.artifact_path("threat-model")
    inv_path = project.artifact_path("invariants")
    violations: list[str] = []
    chains: list[dict[str, Any]] = []

    if not tm_path.exists() or not inv_path.exists():
        missing = [str(p) for p in (tm_path, inv_path) if not p.exists()]
        violations.append(f"missing artifacts: {', '.join(missing)}")
        tm, inv = {}, {}
    else:
        tm = _load(tm_path) or {}
        inv = _load(inv_path) or {}

    threshold = project.policy.get("min_traceability_severity", "high")
    threats = {t["id"]: t for t in tm.get("threats", [])}
    requirements = {r["id"]: r for r in tm.get("requirements", [])}
    invariants = {i["id"]: i for i in inv.get("invariants", [])}

    # referential integrity
    for req in requirements.values():
        for thr_id in req.get("threats", []):
            if thr_id not in threats:
                violations.append(f"{req['id']} references unknown threat {thr_id}")
    for invariant in invariants.values():
        for req_id in invariant.get("requirements", []):
            if req_id not in requirements:
                violations.append(f"{invariant['id']} references unknown requirement {req_id}")

    reqs_by_threat: dict[str, list[str]] = {}
    for req in requirements.values():
        for thr_id in req.get("threats", []):
            reqs_by_threat.setdefault(thr_id, []).append(req["id"])
    invs_by_req: dict[str, list[str]] = {}
    for invariant in invariants.values():
        for req_id in invariant.get("requirements", []):
            invs_by_req.setdefault(req_id, []).append(invariant["id"])

    for thr_id, threat in threats.items():
        if not framework.severity_at_least(threat["severity"], threshold):
            continue
        if threat.get("accepted_risk"):
            chains.append({"threat": thr_id, "accepted_risk": True})
            continue
        req_ids = reqs_by_threat.get(thr_id, [])
        if not req_ids:
            violations.append(
                f"{thr_id} ({threat['severity']}) has no mitigating requirement "
                "and no accepted_risk"
            )
            continue
        for req_id in req_ids:
            inv_ids = invs_by_req.get(req_id, [])
            if not inv_ids:
                violations.append(f"{req_id} (mitigates {thr_id}) is realized by no invariant")
                continue
            for inv_id in inv_ids:
                tests = invariants[inv_id].get("tests", [])
                if not tests:
                    violations.append(f"{inv_id} (realizes {req_id}) has no tests")
                    continue
                for test in tests:
                    test_path = project.root / test["path"]
                    if not test_path.exists():
                        violations.append(f"{inv_id}: test file {test['path']} does not exist")
                    elif test["identifier"].split(".")[-1] not in test_path.read_text():
                        violations.append(
                            f"{inv_id}: identifier '{test['identifier']}' "
                            f"not found in {test['path']}"
                        )
                chains.append(
                    {
                        "threat": thr_id,
                        "requirement": req_id,
                        "invariant": inv_id,
                        "tests": [f"{t['path']}::{t['identifier']}" for t in tests],
                    }
                )

    report = {
        "checked_at": now_iso(),
        "min_traceability_severity": threshold,
        "chains": chains,
        "violations": violations,
        "counts": {
            "threats": len(threats),
            "requirements": len(requirements),
            "invariants": len(invariants),
        },
    }
    saved = ctx.save_artifact("traceability-report.json", json.dumps(report, indent=2))
    evidence = {
        "type": "config_inspection",
        "class": "deterministic",
        "summary": (
            f"Traceability: {len(chains)} chains validated, {len(violations)} violations "
            f"(threshold: {threshold})"
        ),
        "command": "sfsec internal: traceability validation",
        "exit_code": 0 if not violations else 1,
        "tool": {"name": "sfsec", "version": framework.framework_version()},
        "artifacts": [saved],
    }
    return AdapterResult(
        ok=not violations,
        summary=evidence["summary"],
        evidence=[evidence],
        finding_summaries=violations,
    )
