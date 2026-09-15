"""Slither adapter: static analysis with machine-readable JSON evidence.

- Runs slither over the project (crytic-compile drives forge build).
- Captures full JSON output as an evidence artifact.
- Acceptance: no reported finding at/above ``fail_on`` impact. Findings hidden
  via the triage database (slither.db.json) are excluded by Slither itself and
  are therefore auditable through that file, which is part of the check's
  affected_artifacts.
- ``detectors``: 'default' or a comma list passed via --detect.
"""

import json
from typing import Any

from sfsec.adapters import AdapterResult, RunContext
from sfsec.adapters._exec import run, tool_version, which

_IMPACT_RANK = {"High": 3, "Medium": 2, "Low": 1, "Informational": 0, "Optimization": 0}
_FAIL_ON_RANK = {"high": 3, "medium": 2, "low": 1, "informational": 0}


def slither_run(ctx: RunContext, args: dict[str, Any]) -> AdapterResult:
    if not which("slither"):
        return AdapterResult.blocked(
            "missing_tool",
            "slither is not installed or not on PATH; install via "
            "`uv tool install slither-analyzer`",
        )

    out_path = ctx.evidence_dir / "slither.json"
    if out_path.exists():
        out_path.unlink()
    cmd = ["slither", ".", "--json", str(out_path)]
    detectors = args.get("detectors", "default")
    if detectors and detectors != "default":
        cmd += ["--detect", str(detectors)]
    res = run(cmd, cwd=ctx.project.root)
    ctx.save_artifact("slither.stderr.log", res.stderr or "")

    problems: list[str] = []
    findings_summaries: list[str] = []
    reported: list[dict[str, Any]] = []
    if not out_path.exists():
        problems.append(f"slither produced no JSON output (exit={res.exit_code})")
    else:
        payload = json.loads(out_path.read_text())
        if not payload.get("success", False):
            problems.append(f"slither failed: {payload.get('error') or res.stderr[-500:]}")
        reported = (payload.get("results") or {}).get("detectors") or []

    threshold = _FAIL_ON_RANK[str(args.get("fail_on", "medium")).lower()]
    over = [
        f for f in reported if _IMPACT_RANK.get(f.get("impact", "Informational"), 0) >= threshold
    ]
    for f in over:
        first_line = (f.get("description") or "").strip().splitlines()[0]
        findings_summaries.append(f"[{f.get('impact')}] {f.get('check')}: {first_line}")
    if over:
        problems.append(
            f"{len(over)} untriaged finding(s) at or above fail_on={args.get('fail_on', 'medium')}"
        )

    artifacts = []
    if out_path.exists():
        from sfsec.canonical import hash_file

        artifacts.append({"path": ctx.project.relpath(out_path), "sha256": hash_file(out_path)})

    evidence = {
        "type": "static_analysis_output",
        "class": "deterministic",
        "summary": (
            f"slither: {len(reported)} finding(s) reported, {len(over)} at/above threshold, "
            f"exit={res.exit_code}"
        ),
        "command": res.command,
        "exit_code": res.exit_code,
        "tool": {"name": "slither", "version": tool_version("slither")},
        "started_at": res.started_at,
        "finished_at": res.finished_at,
        "artifacts": artifacts,
    }
    return AdapterResult(
        ok=not problems,
        summary="; ".join(problems) if problems else evidence["summary"],
        evidence=[evidence],
        finding_summaries=findings_summaries or problems,
    )
