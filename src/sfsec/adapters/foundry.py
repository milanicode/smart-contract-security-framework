"""Foundry adapters: forge_build and forge_test.

forge_test args:
- match_test / match_contract / match_path: forwarded as forge filters
- require_kind: 'invariant' | 'fuzz' | None — evidence typing and sanity checks
- evidence_type: explicit override of the evidence item type
- allow_empty: if false (default), zero matched tests fails the step — an
  agent cannot satisfy a check by pointing it at tests that do not exist.
- profile: FOUNDRY_PROFILE to use

The full ``forge test --json`` output is stored as an evidence artifact so the
result can be audited and replayed later.
"""

import json
import os
from typing import Any

from sfsec.adapters import AdapterResult, RunContext
from sfsec.adapters._exec import run, tool_version, which

_DEFAULT_EVIDENCE_TYPE = {
    None: "test_execution",
    "fuzz": "fuzz_execution",
    "invariant": "invariant_execution",
    "exploit": "exploit_test",
}


def _forge_missing() -> AdapterResult:
    return AdapterResult.blocked(
        "missing_tool",
        "forge (Foundry) is not installed or not on PATH; install via foundryup",
    )


def forge_build(ctx: RunContext, args: dict[str, Any]) -> AdapterResult:
    if not which("forge"):
        return _forge_missing()
    res = run(["forge", "build"], cwd=ctx.project.root)
    log = ctx.save_artifact("forge-build.log", res.stdout + "\n--- stderr ---\n" + res.stderr)
    evidence = {
        "type": "command_output",
        "class": "deterministic",
        "summary": f"forge build exit={res.exit_code}",
        "command": res.command,
        "exit_code": res.exit_code,
        "tool": {"name": "forge", "version": tool_version("forge")},
        "started_at": res.started_at,
        "finished_at": res.finished_at,
        "artifacts": [log],
    }
    return AdapterResult(
        ok=res.exit_code == 0,
        summary=evidence["summary"],
        evidence=[evidence],
        finding_summaries=[] if res.exit_code == 0 else ["forge build failed"],
    )


def forge_test(ctx: RunContext, args: dict[str, Any]) -> AdapterResult:
    if not which("forge"):
        return _forge_missing()

    cmd = ["forge", "test", "--json"]
    for key, flag in (
        ("match_test", "--match-test"),
        ("match_contract", "--match-contract"),
        ("match_path", "--match-path"),
    ):
        if args.get(key):
            cmd += [flag, str(args[key])]

    env_profile = args.get("profile")
    if env_profile:
        os.environ["FOUNDRY_PROFILE"] = str(env_profile)
    res = run(cmd, cwd=ctx.project.root)

    total = failures = 0
    failed_names: list[str] = []
    parse_error: str | None = None
    try:
        payload = json.loads(res.stdout or "{}")
        for suite, suite_data in payload.items():
            for test_name, result in (suite_data.get("test_results") or {}).items():
                total += 1
                if result.get("status") not in ("Success", "Skipped"):
                    failures += 1
                    failed_names.append(f"{suite}::{test_name}")
    except (json.JSONDecodeError, AttributeError) as e:
        parse_error = f"could not parse forge JSON output: {e}"

    log = ctx.save_artifact("forge-test.json", res.stdout or "")
    stderr_art = ctx.save_artifact("forge-test.stderr.log", res.stderr or "")

    allow_empty = bool(args.get("allow_empty", False))
    problems: list[str] = []
    if parse_error:
        problems.append(parse_error)
    if res.exit_code != 0 and failures == 0 and not parse_error:
        problems.append(f"forge test exited {res.exit_code} without reporting test failures")
    if failures:
        problems.append(f"{failures} failing test(s): {', '.join(failed_names[:10])}")
    if total == 0 and not allow_empty:
        problems.append(
            "no tests matched the filter "
            f"({ {k: v for k, v in args.items() if k.startswith('match')} }); "
            "absent tests cannot count as evidence"
        )

    ev_type = args.get("evidence_type") or _DEFAULT_EVIDENCE_TYPE.get(
        args.get("require_kind"), "test_execution"
    )
    evidence = {
        "type": ev_type,
        "class": "deterministic",
        "summary": f"forge test: {total} executed, {failures} failed, exit={res.exit_code}",
        "command": res.command,
        "exit_code": res.exit_code,
        "tool": {"name": "forge", "version": tool_version("forge")},
        "started_at": res.started_at,
        "finished_at": res.finished_at,
        "artifacts": [log, stderr_art],
    }
    return AdapterResult(
        ok=not problems,
        summary="; ".join(problems) if problems else evidence["summary"],
        evidence=[evidence],
        finding_summaries=problems,
    )
