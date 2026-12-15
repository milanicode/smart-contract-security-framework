# Architecture

This document records the architectural decisions, the assumptions they rest on,
the known limitations, and a critical self-review. For a gentle introduction see
[HOW-IT-WORKS.md](HOW-IT-WORKS.md).

## Scope of this phase

This is the **infrastructure phase**. The deliverable is a stable architecture
into which a comprehensive security knowledge base can later be inserted. The
seed checklist (~17 checks) exists only to validate the machinery across every
dimension; it is deliberately **not** a comprehensive vulnerability catalogue.
See [EXTENDING.md](EXTENDING.md) for how the knowledge base is added.

## The seven layers

| Layer | Purpose | Where |
| ----- | ------- | ----- |
| A — Methodology | How analysis is performed | `methodology/` |
| B — Specification | Machine-readable checks, statuses, severities | `specification/`, `schemas/` |
| C — Agent instructions | Cursor rules + agent contract | `cursor/rules/`, `AGENTS.md` |
| D — Deterministic tooling | Executors of objective checks | `src/sfsec/`, `tooling/bin/` |
| E — Evidence ledger | Immutable record of what was verified | `.security/ledger/` (in target project) |
| F — Reporting | Human/machine reports from the ledger | `src/sfsec/report.py` |
| G — CI enforcement | Independent verification | `integrations/ci/` |

## Key decisions and rationale

### 1. Files + git are the only state; the tooling is the authority

All security state lives in version-controlled files (the checklist, the
threat model, the invariants, the ledger). No database, no service, no model
memory. This is what makes the framework **model-independent**: any AI or human
enters through `AGENTS.md` → `security-status` and sees identical state.

### 2. Two evidence classes, never conflated

Evidence is either `deterministic` (produced by executing a command: it carries
the command, exit code, tool version, and hashed output artifacts, and can be
replayed) or `analysis` (attributed reasoning by an agent or human). The runner
and gate enforce that automated and hybrid checks cannot reach PASS on analysis
alone. This is the mechanical form of "an AI's assertion is not evidence."

### 3. Fail-closed by construction

Every applicable check is UNVERIFIED until a record proves otherwise. Status is
only ever produced by the runner writing a ledger record; the gate independently
re-derives state and never trusts a status label at face value. See
`specification/STATUS-MODEL.yaml` (normative).

### 4. Evidence is bound to a commit; staleness is mechanical

Each record stores the commit it ran against. A check goes stale when any file
matching its `affected_artifacts` globs changed since that commit (computed from
git), or when its definition changed. Stale PASS decays to UNVERIFIED and fails
the gate. Framework/build outputs (`.security/ledger/`, `.security/evidence/`,
`out/`, `cache/`) are excluded from both dirtiness and staleness, so honest runs
don't self-invalidate.

### 5. Append-only, hash-chained ledger

Records are one-per-line JSONL; each carries `record_hash = sha256(canonical
record)` and `prev_record_hash`, forming a tamper-evident chain. Local hand
edits break the chain (E008). Because a determined local attacker could
recompute the whole chain, **CI re-execution (`final --exec`) is the primary
defense**: it re-runs automated evidence and rejects any divergence (E006). The
record shape borrows from in-toto/ITE-6 (subject digests + typed predicate);
DSSE signing is a documented future extension, not present in v0.x.

### 6. Stable IDs and versioning everywhere

Checks (`SEC-CAT-NNN`), threats, requirements, invariants, and findings have
permanent IDs. Checks are deprecated, never deleted or renumbered. Every record
embeds `framework_version`, `checklist_schema_version`, `check_version`, and a
`check_definition_hash`, so historical reports remain interpretable and results
claimed against an outdated procedure are detectable. See
[COMPATIBILITY.md](COMPATIBILITY.md).

### 7. Adapters report availability; missing tools BLOCK

Each deterministic executor is an adapter that either runs its tool or reports
itself unavailable, yielding BLOCKED — never a silent skip. This keeps the
framework honest on machines with a partial toolchain while CI runs the full set.

## Data-flow: threat to report

```mermaid
flowchart TD
    A[Architecture] --> Assets
    Assets --> Actors
    Actors --> TB[Trust boundaries]
    TB --> Cap[Attacker capabilities]
    Cap --> THR[Threats THR]
    THR --> REQ[Requirements REQ]
    REQ --> INV[Invariants INV]
    INV --> TEST[Foundry tests / exploits]
    TEST --> EV[Evidence records]
    EV --> LEDGER[(Append-only ledger)]
    LEDGER --> GATE[security-check-final]
    LEDGER --> REPORT[security-report]
    GATE --> CI[CI independent verification]
```

The `traceability` adapter validates the THR→REQ→INV→TEST portion mechanically;
the runner produces EV; the gate and report consume the ledger.

## Assumptions

1. **Git is the version-control system** and is available to the tooling.
   Staleness and commit-binding depend on it.
2. **The project uses Foundry** for building and testing. Adapters target
   `forge`; other frameworks would need new adapters (the architecture allows
   it; the seed adapters do not implement it).
3. **The ledger is committed alongside code.** Evidence artifacts under
   `.security/` are part of the repository, reviewed like code.
4. **CI runs in an environment the code being verified cannot influence.** SLSA
   L3-style build isolation is assumed for CI to be a trustworthy re-executor;
   the framework does not itself provide isolation.
5. **Tool versions used in CI are pinned** so deterministic evidence is
   reproducible.
6. **JSON Schema draft 2020-12** semantics (via `jsonschema` ≥ 4).

## Known limitations

- **Unsigned ledger in v0.x.** Integrity rests on the hash chain plus CI
  re-execution, not cryptographic signatures. A local actor with write access
  can fabricate a self-consistent ledger; only CI re-execution catches it for
  automated checks. Analysis-only checks cannot be re-executed and rely on
  review. DSSE signing is the planned mitigation.
- **Analysis evidence is only as good as the reviewer.** The framework enforces
  that analysis is present, attributed, and structured; it cannot verify the
  reasoning is correct. This is inherent and is stated in every report.
- **Agent analysis can be written by the same agent doing the work.** A hybrid
  check needs an analysis file in addition to its deterministic evidence; the
  framework hashes and attributes that file but does not judge it. The
  deterministic half (tests, static analysis) is what CI can re-execute; the
  analysis half is what a human reviewer must read.
- **Human review is attributed, not authenticated.** `--reviewed-by` records a
  name; nothing proves that person wrote the review. Until signed records
  (DSSE) exist, require human-review records to arrive through a pull request
  reviewed by that person, so the git host provides the authentication.
- **Coverage is bounded by the checklist.** In this phase the checklist is a
  seed set. Absence of a FAIL means "the listed checks passed," never "no
  vulnerabilities exist." Reports say exactly this.
- **Foundry-only** in the seed adapters (see assumptions).
- **Traceability is structural.** It verifies that links exist and referenced
  tests exist by identifier; it does not verify a test meaningfully exercises
  its invariant (that is what the invariant campaign and review are for).
- **Applicability predicates trust the config's feature flags.** A dishonest
  flag can hide a check. This is mitigated (feature-lint is a natural future
  check, flags are reviewed, and flag files are in `affected_artifacts`) but not
  eliminated in v0.x.

## Architectural self-review

Each question the design was stress-tested against, and the answer:

1. **Can an AI silently skip a check?** No. Applicable checks with no record are
   UNVERIFIED and fail the gate (E001); an attempted-but-impossible check must be
   recorded BLOCKED with a reason.
2. **Can an AI mark PASS without evidence?** No. The runner refuses PASS without
   the required evidence types; the gate independently re-validates PASS records
   (E002), including that automated/hybrid checks have deterministic evidence.
3. **Can BLOCKED become PASS?** Only by supplying the full PASS evidence set; the
   block reason disappearing is not itself evidence (STATUS-MODEL transitions).
4. **Can UNVERIFIED become PASS?** Only via a new record meeting all PASS
   requirements. UNVERIFIED never gates as PASS (E005).
5. **Can old results survive relevant source changes?** No. Commit-bound
   evidence + `affected_artifacts` staleness decays stale PASS to UNVERIFIED
   (E007). Demonstrated in the fixture and tests.
6. **Can a project pass without a threat model?** No. SEC-PROC-001 is
   always-applicable and critical; missing/invalid threat model fails (E010), and
   required_artifacts is re-validated directly by the gate (not via a possibly
   removed record).
7. **Can a project pass without required invariants?** No. SEC-PROC-002 +
   traceability (SEC-PROC-003 / E010).
8. **Can CI independently reject an invalid state?** Yes. CI re-runs
   `final --exec`, re-executing automated evidence and validating ledger
   integrity, trusting nothing the agent produced (E006, E008).
9. **Can another AI model use the framework?** Yes. All state is in files/git;
   entry is via `AGENTS.md` and the CLI. No model-specific dependency exists.
10. **Can the framework evolve without destroying historical reports?** Yes.
    Semver + stable IDs + self-describing records + `COMPATIBILITY.md` migration
    rules. Records carry the versions and definition hash they were made under.
11. **Can thousands of checks be added without redesign?** Yes. Checks are a
    flat, ID-keyed list; categories/severities/adapters are open registries;
    applicability is data-driven. Nothing in the engine scales with check count
    structurally.
12. **Can automated and reasoning evidence be distinguished?** Yes, by
    construction: the `class` field, enforced required fields per class, and the
    report's evidence-class breakdown.
13. **Can findings become permanent regression tests?** Yes. SEC-TEST-004
    requires an exploit-regression test for every resolved exploitable finding;
    the adversarial methodology mandates freezing counterexamples first.
14. **Can the framework identify incomplete coverage?** Yes. The report's "Not
    verified" section enumerates every UNVERIFIED/BLOCKED/stale applicable check
    and declared-but-untested links; the gate refuses to pass while any remain at
    or above policy severity.

### Weaknesses found during review and how they were resolved

- **`source_reference` was unsatisfiable.** Several hybrid checks required
  `source_reference` evidence, but no adapter or input produced it, making PASS
  impossible. Resolved by adding the deterministic `source_capture` adapter
  (hashes the cited sources at HEAD) and wiring it into those checks.
- **Framework outputs self-invalidated evidence.** Writing the ledger/evidence
  dirtied the tree (rejected as dirty-tree evidence) and, for one check listing
  the ledger in `affected_artifacts`, made it perpetually stale. Resolved by
  excluding framework/build outputs from both dirtiness and staleness, and
  removing the ledger from that check's affected artifacts. Covered by tests
  `test_generated_paths_do_not_dirty_source_tree` and
  `test_ledger_changes_do_not_cause_staleness`.
