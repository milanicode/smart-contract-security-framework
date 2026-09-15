# Compatibility and Versioning

## Versioned things

| Artifact | Version field | Meaning |
| -------- | ------------- | ------- |
| Framework | `VERSION` (semver) | The whole system |
| Each schema | `schema_version` inside the file | That schema's contract |
| Checklist | `schema_version` in `SECURITY-CHECKLIST.yaml` | Checklist structure |
| Each check | `version` per check | That check's procedure/criteria |
| Project | `framework_version` in `.security/config.yaml` | Framework the project targets |
| Each record | `framework_version`, `checklist_schema_version`, `check_version`, `check_definition_hash` | The exact context the evidence was produced in |

## Semantic versioning policy

- **MAJOR**: breaking changes to any schema, the ledger format, status
  semantics, or gate error codes. Requires a migration section below.
- **MINOR**: new checks, categories, adapters, evidence types, commands, or
  optional schema fields. Existing ledgers and reports stay valid.
- **PATCH**: fixes and docs with no machine-readable contract change.

## Stability guarantees

- **Check IDs are permanent.** Never reused, never renumbered. A retired check
  becomes `status: deprecated` (optionally `deprecated_by`) and remains in the
  file so historical records stay interpretable.
- **Gate error codes (E001–E0NN) are a stable API.** CI and reports key off
  them; codes are added, not repurposed.
- **Records are self-describing.** Because each record embeds the versions and
  the `check_definition_hash` it was produced under, an old report can always be
  interpreted against the framework state of its time, even after the check
  definition evolves.

## How version drift is enforced

The gate fails (E009) when:

- the project's `config.framework_version` major.minor differs from the
  installed framework, or
- any ledger record was written by an incompatible (different major) framework.

This prevents silently mixing evidence produced under incompatible rules.

## Migration procedure (for MAJOR bumps)

1. Document the change in `CHANGELOG.md` and add a subsection here describing
   what breaks and the required action.
2. Provide, where feasible, a migration command or script that rewrites project
   `.security/config.yaml` and validates existing ledgers against the new
   schema (existing records are never mutated; a migration note record may be
   appended).
3. Because a check-definition change bumps `check_version` and thus
   `check_definition_hash`, prior PASS records for changed checks are treated as
   stale and must be re-verified — this is intended.

## Migrations

_None yet (0.1.0 is the initial release)._
