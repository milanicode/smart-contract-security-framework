# Changelog

All notable changes to the Smart Contract Security Verification Framework are
documented here. The framework follows [Semantic Versioning](https://semver.org/):

- **MAJOR**: breaking changes to schemas, the ledger format, or status semantics.
  Requires a migration path documented in `docs/COMPATIBILITY.md`.
- **MINOR**: new checks, new adapters, new evidence types, new commands.
  Old ledgers and reports remain valid.
- **PATCH**: fixes and documentation that do not change any machine-readable contract.

Check IDs are never reused or renamed. Checks are deprecated, not deleted.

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
