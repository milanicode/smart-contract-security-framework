# Changelog

All notable changes to the Smart Contract Security Verification Framework are
documented here. The framework follows [Semantic Versioning](https://semver.org/):

- **MAJOR**: breaking changes to schemas, the ledger format, or status semantics.
  Requires a migration path documented in `docs/COMPATIBILITY.md`.
- **MINOR**: new checks, new adapters, new evidence types, new commands.
  Old ledgers and reports remain valid.
- **PATCH**: fixes and documentation that do not change any machine-readable contract.

Check IDs are never reused or renamed. Checks are deprecated, not deleted.

## [0.2.1] - 2026-12-15

### Fixed

- `forge_test` no longer counts skipped tests as executed. A filter whose
  matched tests are all skipped is treated exactly like an empty match.
- `forge_test` with `allow_empty: true` no longer emits test-typed evidence
  (`test_execution`, `exploit_test`, `fuzz_execution`) when nothing ran. The
  run is recorded as `command_output`, so the 32 checks that require test
  evidence stay UNVERIFIED until matching tests exist. Previously they could
  reach PASS with zero tests.
- `forge_test` treats forge's plain-text "No tests found" output as an empty
  match instead of a JSON parse failure, which had made every `allow_empty`
  step FAIL against a real toolchain.
- A step's `profile` now sets `FOUNDRY_PROFILE` for that forge process only;
  it used to leak into the parent environment and every later step.
- `uv.lock` matches the package version again, so `uv sync --locked` works.

### Changed

- `SEC-TEST-004` (exploit-regression tests) is now version 2. A project with
  no resolved exploitable findings may legitimately have zero exploit tests,
  so the check requires the analysis note instead of `exploit_test` evidence;
  failing exploit tests still fail the check. Existing PASS records for it go
  stale and must be re-verified, as for any check-definition change.
- Third-party source copies (the Cyfrin/Solodit checklist and the DeFiHackLabs
  incident index, plus files derived from them) were removed from `corpus/`.
  The sources are referenced by URL in `corpus/SOURCES.yaml` and downloaded to
  the gitignored `corpus/.cache/` during a knowledge refresh.
- Known limitations now state that agent analysis may be written by the agent
  under review and that human review is attributed, not authenticated.

### Added

- CI for the framework repository itself (`.github/workflows/ci.yml`): lint,
  hermetic tests, and integration tests against pinned Foundry and Slither.
- Hermetic tests for the `forge_test` acceptance rules
  (`tests/test_foundry_adapter.py`).

## [0.2.0] - 2026-09-14

### Added

- Knowledge-base population (~120 active checks across 19 categories) from
  OWASP SC Top 10 : 2026, Solodit, Trail of Bits BSC, Slither, and
  DeFiHackLabs incident classes.
- New categories: LOGIC, FLASH, INPUT, SIG, GOV, TOKEN, DELEG, OPS, AI.
- New feature flags in config schema + `security-init` template
  (`uses_governance`, `integrates_arbitrary_tokens`, `uses_erc4626`,
  `has_agent_integration`, `supports_eip7702_callers`, and related).
- Checklist linter: `tests/test_checklist_lint.py` (ID/category/adapter/
  evidence-producibility integrity).
- Attack-pattern exploit skeletons under
  `integrations/foundry/attack-patterns/`.
- Coverage honesty artifacts: `docs/COVERAGE.md`,
  `specification/COVERAGE-MAP.yaml`.
- Working corpus under `corpus/` + quarterly refresh procedure in
  `docs/EXTENDING.md`.

## [0.1.0] - 2026-09-14

### Added

- Initial architecture release ("infrastructure phase").
- JSON Schemas (draft 2020-12): checklist, ledger, report, threat model,
  invariants, project config.
- Fail-closed status model: `UNVERIFIED` (default), `PASS`, `FAIL`,
  `NOT_APPLICABLE`, `BLOCKED`.
- Append-only, hash-chained evidence ledger bound to git commits.
- Deterministic CLI: `security-init`, `security-status`, `security-check`
  (`--all` / `--affected`), `security-diff`, `security-report`,
  `security-check-final`.
- Adapters: Foundry (build/test/fuzz/invariant), Slither, artifact inspection,
  traceability validation.
- ~15 seed checks validating the schema (NOT a comprehensive checklist; the
  knowledge base is populated in a later phase).
- Methodology documents, project templates, Cursor rules, AGENTS.md.
- CI workflow for independent verification.
- `fixtures/flawed-vault` and an enforcement test suite proving the gate
  rejects invalid security states.
