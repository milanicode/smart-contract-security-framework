# Static Analysis Integration (Slither)

## Install

```bash
uv tool install slither-analyzer   # Trail of Bits' recommended method
```

The adapter reports BLOCKED (`missing_tool`) when `slither` is absent — never a
silent skip.

## How the adapter runs it

```bash
slither . --json .security/evidence/<record_id>/slither.json [--detect <list>]
```

- Compilation is delegated to crytic-compile, which drives `forge build` for
  Foundry projects. Ensure Foundry's `forge` is first on PATH.
- The full JSON output is a hashed evidence artifact.
- Acceptance: zero findings at/above the check's `fail_on` impact. Exit codes
  are recorded but findings are judged from the parsed JSON (slither exits
  non-zero whenever it reports anything).

## Triage discipline

False positives are suppressed via Slither's triage database
(`slither.db.json`), inline `// slither-disable-next-line <detector>` comments,
or `slither.config.json` filters — all of which are versioned files reviewed
like code. `slither.db.json` and `slither.config.json` are listed in the
`affected_artifacts` of static-analysis checks: changing triage decisions
invalidates prior evidence, so quietly hiding a finding re-opens the check.

A recommended starting `slither.config.json` for Foundry projects:

```json
{
  "filter_paths": "lib/",
  "exclude_informational": false,
  "exclude_optimization": true,
  "compile_force_framework": "foundry"
}
```

## Checks using this adapter (seed set)

- SEC-TEST-005 — full run, medium+ must be fixed or triaged
- SEC-REENT-001 — reentrancy detectors (one evidence source of three)
- SEC-EXT-001 — unchecked call detectors
- SEC-DOS-001 — loop detectors
