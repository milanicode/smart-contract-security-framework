# Changelog

All notable changes to the Smart Contract Security Verification Framework are
documented here. The framework follows [Semantic Versioning](https://semver.org/):

- **MAJOR**: breaking changes to schemas, the ledger format, or status semantics.
  Requires a migration path documented in `docs/COMPATIBILITY.md`.
- **MINOR**: new checks, new adapters, new evidence types, new commands.
  Old ledgers and reports remain valid.
- **PATCH**: fixes and documentation that do not change any machine-readable contract.

Check IDs are never reused or renamed. Checks are deprecated, not deleted.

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
