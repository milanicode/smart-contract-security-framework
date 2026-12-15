# Extending the Framework

This document is the bridge to the **next phase**: populating a comprehensive
security knowledge base on top of this infrastructure. The architecture was
designed so this can happen by adding data and adapters, without touching the
engine.

## Adding checks (the main extension point)

A check is a data entry in `specification/SECURITY-CHECKLIST.yaml` (or a
project-local file listed in `config.extra_checklists`) conforming to
`schemas/checklist.schema.json`. To add hundreds or thousands of checks:

1. Pick or add a category in `specification/SECURITY-CATEGORIES.yaml` (open
   registry; keys are permanent).
2. Assign the next free `SEC-<CATEGORY>-<NNN>` ID. **Never reuse or renumber.**
3. Fill the required fields. The important design choices per check:
   - `applicability`: `always`, `requires_features`, and/or `file_globs`.
     Feature keys can be new — add them to project configs as needed.
   - `verification`: `automated` (deterministic evidence suffices), `hybrid`
     (deterministic + analysis), or `manual` (analysis, optionally + tools).
   - `required_evidence`: the exact evidence types that gate PASS. Every type
     must be producible by some procedure step or input (see below).
   - `affected_artifacts`: broad globs — over-invalidation is safe,
     under-invalidation is dangerous.
   - `depends_on`: upstream checks that must not be FAIL/BLOCKED.
4. Validate: `uv run python -c "..."` schema check, or just run
   `security-status` in a project (it schema-validates on load).

Because checks are a flat ID-keyed list and all cross-cutting concerns
(categories, severities, adapters, applicability) are data-driven, check count
has no structural impact on the engine.

## Making every evidence type producible

A check can only PASS if each `required_evidence` type is produced by one of:

- an **automated procedure step** whose adapter emits that evidence type, or
- an **analysis input** (`--analysis` → `reasoning_note`, `--review-file` →
  `human_review_note`).

When you introduce a check requiring an evidence type no adapter produces, you
must also add or extend an adapter (see below). This is exactly the gap that was
found and fixed for `source_reference` during the architecture self-review — a
reminder to check producibility for every new required type.

## Adding adapters (new tools / evidence)

Adapters live in `src/sfsec/adapters/` and are registered in
`src/sfsec/adapters/__init__.py::get_adapter`. An adapter:

- takes a `RunContext` and args, returns an `AdapterResult`;
- reports `AdapterResult.blocked(...)` when its tool is unavailable (never
  silently skips);
- emits evidence items with the correct `class` (`deterministic` requires
  command/exit_code/tool; `analysis` requires author) and hashed artifacts.

Candidate future adapters: Mythril/Halmos/Echidna, `forge coverage --report
attribution` (coverage-of-security-paths checks), storage-layout diff for
upgrades, a feature-lint adapter that detects dishonest config flags, gas/DoS
bounds analysis.

## Adding methodology and rules

- New analysis phases: add a `methodology/*.md` document and, if agents should
  follow it, a focused `cursor/rules/*.mdc` rule that **references** it rather
  than duplicating it. Keep `00-security-core.mdc` short and always-on.
- Do not create one giant rule; keep rules scoped (always / glob / agent-
  requested / manual) as the existing set does.

## Evolving schemas

Schema changes follow [COMPATIBILITY.md](COMPATIBILITY.md). Additive, optional
fields are MINOR; required-field or semantic changes are MAJOR and need a
migration note. Bump `schema_version` inside the affected schema and the
framework `VERSION`.

## Knowledge sources (populated in v0.2)

Checks are authored from:

- **Tier 1:** OWASP SC Top 10 : 2026, SCWE, SCS checklists, EthTrust v3
- **Tier 2:** Solodit (`Cyfrin/audit-checklist`), Trail of Bits
  `building-secure-contracts`, Slither detectors
- **Tier 3:** DeFiHackLabs incident classes (referenced by URL; not vendored),
  industry loss reports for OPS/DELEG prioritization

Working corpus notes live in `corpus/`. Coverage honesty:
[`docs/COVERAGE.md`](COVERAGE.md) + `specification/COVERAGE-MAP.yaml`.

Each check must encode a *verifiable procedure and acceptance criteria*, not
just a vulnerability description. Run `pytest tests/test_checklist_lint.py`
after every checklist edit.

## Quarterly knowledge refresh

On a quarterly cadence (or after a novel high-impact incident class):

1. Download the sources listed in `corpus/SOURCES.yaml` (Solodit JSON,
   DeFiHackLabs README index, OWASP SCS pages, DefiLlama/Blockaid/Hacken
   summaries) into the gitignored `corpus/.cache/`, and update retrieval dates
   in `SOURCES.yaml`. Do not commit third-party copies.
2. Diff new incident vector families against `COVERAGE-MAP.yaml`.
3. For each uncovered class: add check(s) with new `SEC-<CAT>-NNN` IDs, add an
   attack-pattern skeleton if exploitable on-chain, and update the coverage map
   (or an explicit out-of-scope row).
4. Run `pytest tests/test_checklist_lint.py tests/` and bump **MINOR**
   (`VERSION`, `pyproject.toml`, `CHANGELOG.md`).
5. Never reuse check IDs; deprecate with `status: deprecated` instead.
