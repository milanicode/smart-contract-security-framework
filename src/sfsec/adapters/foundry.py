"""Foundry adapters: forge_build and forge_test.

forge_test args:
- match_test / match_contract / match_path: forwarded as forge filters
- require_kind: 'invariant' | 'fuzz' | None — evidence typing and sanity checks
- evidence_type: explicit override of the evidence item type
- allow_empty: if false (default), zero executed tests fails the step. If
  true, the step does not fail, but the run is recorded as plain
  ``command_output`` ("0 tests executed"), never as test-typed evidence. A
  check that requires ``test_execution``/``exploit_test``/``fuzz_execution``
  therefore stays UNVERIFIED until real tests exist: absent tests can never
  count as test evidence.
- profile: FOUNDRY_PROFILE for this run only (the parent environment is not
  modified).

Skipped tests (e.g. ``vm.skip``) are reported but never counted as executed:
a suite whose matched tests are all skipped is treated exactly like an empty
match.

The full ``forge test --json`` output is stored as an evidence artifact so the
result can be audited and replayed later.
"""

import json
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
    env_overrides = {"FOUNDRY_PROFILE": str(env_profile)} if env_profile else None
    res = run(cmd, cwd=ctx.project.root, env_overrides=env_overrides)

    total = failures = skipped = 0
    failed_names: list[str] = []
    skipped_names: list[str] = []
    parse_error: str | None = None
    stdout = res.stdout or ""
    # forge prints plain text, not JSON, when a filter matches nothing
    # (e.g. "No tests found in project!" / "No tests match the provided pattern").
    if res.exit_code == 0 and stdout.lstrip().startswith("No tests"):
        stdout = "{}"
    try:
        payload = json.loads(stdout or "{}")
        for suite, suite_data in payload.items():
            for test_name, result in (suite_data.get("test_results") or {}).items():
                total += 1
                status = result.get("status")
                if status == "Skipped":
                    skipped += 1
                    skipped_names.append(f"{suite}::{test_name}")
                elif status != "Success":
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
    executed = total - skipped
    filters = {k: v for k, v in args.items() if k.startswith("match")}
    if executed == 0 and not allow_empty:
        problems.append(
            f"no tests executed for filter {filters} "
            f"({total} matched, {skipped} skipped); "
            "absent or skipped tests cannot count as evidence"
        )

    if executed == 0:
        # Record that the run happened, but never as test evidence.
        ev_type = "command_output"
    else:
        ev_type = args.get("evidence_type") or _DEFAULT_EVIDENCE_TYPE.get(
            args.get("require_kind"), "test_execution"
        )
    summary = f"forge test: {executed} executed, {failures} failed, {skipped} skipped"
    if executed == 0:
        summary += " (no test evidence: nothing executed)"
    summary += f", exit={res.exit_code}"
    if skipped_names:
        summary += f"; skipped: {', '.join(skipped_names[:10])}"
    evidence = {
        "type": ev_type,
        "class": "deterministic",
        "summary": summary,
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
