# Framework v0.2 — The Security Knowledge Base

**Audience:** developers and reviewers using the framework.
**Prerequisite:** [HOW-IT-WORKS.md](HOW-IT-WORKS.md) (the verification machinery built in v0.1).
**This document:** what v0.2 adds on top of that machinery, the concepts it introduces, and how it changes your workflow.

---

## 1. Overview

Version 0.1 delivered the verification *engine*: the evidence ledger, the
final gate, the CLI, and a seed checklist of ~17 checks whose only purpose was
to prove the engine worked.

Version 0.2 delivers the verification *content*: a knowledge base of
**122 checks across 19 categories**, authored from three tiers of sources:

| Tier | Sources | Contribution |
|------|---------|--------------|
| 1 — Standards | OWASP Smart Contract Top 10 : 2026, SCWE, EthTrust v3 | Structure, baseline requirements, category mappings |
| 2 — Practitioner knowledge | Solodit audit checklist, Trail of Bits *building-secure-contracts*, Slither detector registry | Breadth, remediation guidance, automated detector selection |
| 3 — Real incidents | DeFiHackLabs incident index, 2025–26 industry loss reports | Adversarial realism, prioritization, incident references |

The gate's guarantee is unchanged: passing means *required evidence exists for
every applicable check at this commit* — never that the contract is secure.

---

## 2. Glossary

Each term below is defined once, precisely, with one example. These are the
concepts v0.2 introduces or makes central.

### 2.1 Check

**Definition:** A single verifiable security requirement, stored as a data
entry in `specification/SECURITY-CHECKLIST.yaml`. Every check has a permanent
ID (`SEC-<CATEGORY>-<NNN>`), a procedure (the steps that produce evidence),
acceptance criteria, and a list of evidence types that must be present in the
ledger before the check can be marked PASS.

**Example:** `SEC-ORACLE-003` — *"Oracle heartbeat / staleness thresholds are
enforced."* Its procedure requires (a) a written analysis of every price-feed
read site, (b) passing Foundry tests matching `test_.*[Ss]tale`, and (c) a
hashed capture of the reviewed source files.

### 2.2 Category

**Definition:** A named group of related checks that partitions the check ID
space. Categories are declared in `specification/SECURITY-CATEGORIES.yaml`;
each maps to the OWASP SC Top 10 : 2026 entries and SCWE weakness IDs it
covers. Category keys are permanent — never renamed or reused.

**Example:** The `REENT` category contains all reentrancy checks
(`SEC-REENT-001` … `SEC-REENT-006`) and maps to OWASP `SC08:2026`.

### 2.3 Feature flag

**Definition:** A boolean in the `features:` block of a project's
`.security/config.yaml` declaring an architectural property of that project.
Feature flags drive **applicability**: a check whose `requires_features` list
is not satisfied resolves to `NOT_APPLICABLE` automatically, without a ledger
record. Setting a flag to `false` contrary to what the code does is itself a
finding (`SEC-PROC-006`).

**Example:** `uses_governance: false` in a simple vault means all six `GOV`
checks resolve to `NOT_APPLICABLE`. Setting `uses_oracle: false` while the
code reads a Chainlink feed is a dishonest flag and fails process review.

### 2.4 Applicability

**Definition:** The deterministic rule deciding whether a check applies to a
project. Evaluated by tooling from three predicates on the check:
`always: true`, `requires_features` (all listed flags must be true), and
`file_globs` (at least one file must match). Not applicable ⇒ the check never
demands evidence.

**Example:** `SEC-DELEG-001` declares
`requires_features: [supports_eip7702_callers]`. A project with that flag
`false` never sees the check; a project with it `true` must produce evidence
for it.

### 2.5 Verification mode

**Definition:** The field on each check stating what kind of evidence can
reach PASS. Three values: `automated` (deterministic tool output alone
suffices), `hybrid` (deterministic output *and* written analysis both
required), `manual` (analysis required, tool output optional; may additionally
require a named human reviewer via `human_review_required`).

**Example:** `SEC-TEST-001` (*project compiles*) is `automated` — a clean
`forge build` is enough. `SEC-ECON-001` (*flashloan manipulation analyzed*) is
`manual` with `human_review_required: true` — no tool can judge economic
reasoning, so a named human must accept the analysis.

### 2.6 Coverage map

**Definition:** The pair of artifacts — `docs/COVERAGE.md` (readable) and
`specification/COVERAGE-MAP.yaml` (machine-readable) — that maps every OWASP
SC Top 10 : 2026 entry and every major incident vector family to the check IDs
addressing it, **or** to an explicit out-of-scope statement. Its purpose is to
make coverage gaps visible instead of implied.

**Example:** `SC03:2026` (Price Oracle Manipulation) maps to
`SEC-ORACLE-001` … `SEC-ORACLE-007`. Private-key phishing maps to *partial
coverage* — procedural `OPS` checks only — because it is not a Solidity defect.

### 2.7 Attack pattern

**Definition:** A reusable Foundry exploit-test skeleton in
`integrations/foundry/attack-patterns/`, one per major attack family. Each is
an original template (not vendored incident code) that a developer or agent
copies into a project's `test/exploits/`, wires to the real contracts, and
turns into an executable attack. Referenced by the exploit-oriented checks and
by the adversarial-review rule.

**Example:** `Erc4626Donation.t.sol` sketches the donation/first-depositor
inflation attack against a vault: donate underlying, deposit 1 wei, let a
victim deposit, redeem — then assert the attacker's profit is zero.

### 2.8 Exploit regression

**Definition:** An attack test that is kept permanently in `test/exploits/`
after the vulnerability it demonstrates is fixed. It asserts the attack
*fails*, so any future code change that reintroduces the bug turns the suite
red. Several checks require a non-empty exploit-regression suite as evidence.

**Example:** The flawed-vault fixture's `test/exploits/Reentrancy.t.sol`
drains the vulnerable vault; after the fix is applied, the same test proves
the drain no longer works and stays in the tree as a regression.

### 2.9 Corpus

**Definition:** The `corpus/` directory: the bibliography (`SOURCES.yaml`)
of the research sources used to *author* the knowledge base. It is maintainer
input, not runtime input — no command reads it, and target projects never
interact with it. Third-party sources are referenced by URL and are not
redistributed; maintainers download them into the gitignored `corpus/.cache/`
when refreshing.

**Example:** the 370 questions of the Cyfrin/Solodit audit checklist were
flattened into one working list during authoring and distilled into
schema-conforming checks; only the resulting checks are kept in the repository.

### 2.10 Checklist linter

**Definition:** The test module `tests/test_checklist_lint.py`, which enforces
structural integrity of the knowledge base itself: unique IDs, category and
severity registration, registered adapters on every automated step,
**evidence producibility** (every `required_evidence` type must be producible
by some procedure step), non-trivial staleness globs, references on all
non-process checks, and human-review consistency for high-severity manual
checks.

**Example:** A check requiring `exploit_test` evidence whose procedure
contains no `forge_test` step with that evidence type fails
`test_evidence_producible` — the checklist cannot demand evidence nobody can
produce.

### 2.11 Fixture

**Definition:** `fixtures/flawed-vault/` — a deliberately vulnerable vault
project inside the framework repository, used exclusively by the framework's
own test suite to prove enforcement (checks FAIL on the flawed code, PASS on
the fixed patch). It is not a template for user projects.

**Example:** In v0.2 the fixture's `config.yaml` enables
`has_complex_business_logic`, `integrates_arbitrary_tokens`, `uses_erc4626`,
and `supports_eip7702_callers`, so tests can verify that the corresponding new
check groups resolve as applicable while disabled groups (e.g. `GOV`, `AI`)
resolve as `NOT_APPLICABLE`.

---

## 3. Deliverables

Everything v0.2 added, by artifact:

| Artifact | Location | Content |
|----------|----------|---------|
| Security checklist | `specification/SECURITY-CHECKLIST.yaml` | 122 checks (105 new + 17 seed), each with procedure, acceptance criteria, required evidence, severity, applicability, references |
| Category registry | `specification/SECURITY-CATEGORIES.yaml` | 19 categories with OWASP/SCWE mappings (9 new: LOGIC, FLASH, INPUT, SIG, GOV, TOKEN, DELEG, OPS, AI) |
| Feature flags | `schemas/config.schema.json`, `security-init` template | 13 new flags (governance, tokens, ERC-4626, EIP-7702, AI-agent, and related) |
| Coverage map | `docs/COVERAGE.md`, `specification/COVERAGE-MAP.yaml` | Top 10 : 2026 and incident-vector → check ID mapping, with explicit out-of-scope entries |
| Attack-pattern library | `integrations/foundry/attack-patterns/` | 13 exploit-test skeletons + README with family → check mapping |
| Checklist linter | `tests/test_checklist_lint.py` | 10 structural-integrity tests over the knowledge base |
| Corpus | `corpus/` | Source bibliography (Solodit, OWASP, DeFiHackLabs) referenced by URL |
| Refresh procedure | `docs/EXTENDING.md` | Quarterly knowledge-refresh process |
| Fixture update | `fixtures/flawed-vault/.security/config.yaml` | New flags enabled for applicability testing |
| Release metadata | `VERSION`, `CHANGELOG.md`, `pyproject.toml` | 0.1.0 → 0.2.0 (MINOR: data only, no engine or schema-breaking changes) |

Validation: the full test suite (42 tests — enforcement, integration, linter,
applicability) passes.

---

## 4. Category reference

Check IDs follow `SEC-<CATEGORY>-<NNN>`. Grouped by role:

### 4.1 Process and quality (always applicable)

| Category | Name | Scope | Checks |
|----------|------|-------|--------|
| `PROC` | Process & Artifacts | Threat model, invariants, traceability, assumptions, honest feature flags | 6 |
| `TEST` | Testing & Verification Quality | Compilation, suite health, fuzz/invariant campaigns, exploit regressions, static analysis | 8 |

### 4.2 Core risk categories (OWASP Top 10 : 2026 aligned)

| Category | Name | Scope | OWASP | Checks |
|----------|------|-------|-------|--------|
| `ACCESS` | Access Control & Authorization | Roles, privileged functions, initialization protection, pause authority | SC01 | 9 |
| `LOGIC` | Business Logic Verification | Accounting identities, state machines, reward/claim correctness, spec conformance | SC02 | 8 |
| `ORACLE` | Oracles & External Data | Feed validation, staleness, spot-price manipulation resistance, decimal normalization | SC03 | 7 |
| `FLASH` | Flash Loan Mechanics | Callback authentication, atomic repay, same-transaction price reads | SC04 | 5 |
| `INPUT` | Input Validation & Call Forwarding | Address/numeric/array validation, arbitrary calldata forwarding | SC05 | 6 |
| `EXT` | External Calls & Integrations | Unchecked call results, delegatecall targets, callback spoofing, gas stipends | SC06 | 7 |
| `MATH` | Arithmetic & Accounting | Rounding direction, donation/inflation attacks, precision cycling, overflow | SC07, SC09 | 7 |
| `REENT` | Reentrancy & Call Ordering | Classic, cross-function, read-only, and token-hook reentrancy | SC08 | 6 |
| `UPGRADE` | Upgradeability & Initialization | Upgrade authority, storage layout, initializer protection, proxy admin separation | SC10 | 7 |

### 4.3 Specialist surfaces (feature-flag gated)

| Category | Name | Scope | Gating flag(s) | Checks |
|----------|------|-------|----------------|--------|
| `SIG` | Signatures, Permits & Replay | EIP-712 domains, nonces, deadlines, malleability, permit front-running | `uses_signatures`, `uses_permit` | 6 |
| `GOV` | Governance & Timelocks | Proposal authentication, flashloan voting, timelock bypass, quorum sanity | `uses_governance`, `has_timelock` | 6 |
| `TOKEN` | Token Integration Quirks | Fee-on-transfer, rebasing, ERC-4626 inflation, ERC-777/1155 hooks, non-standard returns | `integrates_arbitrary_tokens`, `uses_erc4626`, `handles_erc777`, `handles_erc1155` | 8 |
| `DELEG` | Delegation & EIP-7702 | Delegated-EOA authorization, claim-path drains, account-abstraction entry points | `supports_eip7702_callers` | 5 |
| `ECON` | Economic & Game-Theoretic Security | Flashloan amplification, MEV exposure, thin-liquidity behavior, incentive compatibility | `has_economic_mechanism` | 5 |
| `DOS` | Denial of Service & Liveness | Unbounded loops, push-payment griefing, pagination, stuck states | (mostly glob-based) | 5 |

### 4.4 Operational and AI surfaces

| Category | Name | Scope | Verification | Checks |
|----------|------|-------|--------------|--------|
| `OPS` | Operations, Keys & Deployment | Key custody, deployment records, monitoring, incident response, dependency pins | `manual` + human review (operational risk is not testable in Solidity) | 6 |
| `AI` | AI-Agent On-Chain Integration | Allowance caps, session-key scope, role isolation, circuit breakers for agent-operated wallets | mixed; prompt-injection defense declared out of scope | 5 |

---

## 5. Workflow changes in practice

The v0.1 workflow (init → threat model → invariants → verify → adversarial
review → gate) is unchanged. Within it, v0.2 changes four things:

1. **Configure feature flags first.** After `sfsec init`, set every flag in
   `.security/config.yaml` to match the code truthfully. This determines
   which of the 122 checks your project must answer.

2. **Expect a larger status board.** `sfsec status` now lists every
   applicable check; feature-gated groups appear or disappear with the flags.
   `NOT_APPLICABLE` is a correct outcome, not a shortcut.

3. **Start adversarial work from the attack-pattern library.** During
   `@50-adversarial-review`, copy the applicable skeletons from
   `integrations/foundry/attack-patterns/` into `test/exploits/` instead of
   writing attack tests from a blank file. Remove `vm.skip(true)` once wired.

4. **Consult the coverage map for scope questions.** When asked "does this
   framework cover X?", the answer — including honest gaps — is in
   [COVERAGE.md](COVERAGE.md).

Maintainers additionally follow the quarterly refresh procedure in
[EXTENDING.md](EXTENDING.md): update `corpus/`, diff new incident classes
against the coverage map, append checks (never reuse IDs), and bump the MINOR
version.

---

## 6. Reference index

| Topic | Document |
|-------|----------|
| Verification machinery (engine) | [HOW-IT-WORKS.md](HOW-IT-WORKS.md) |
| Coverage matrix and out-of-scope list | [COVERAGE.md](COVERAGE.md) |
| Adding checks; refresh procedure | [EXTENDING.md](EXTENDING.md) |
| Daily commands | [USAGE.md](USAGE.md) |
| Category registry (source of truth) | `specification/SECURITY-CATEGORIES.yaml` |
| All check definitions | `specification/SECURITY-CHECKLIST.yaml` |
| Machine-readable coverage | `specification/COVERAGE-MAP.yaml` |
| Attack-pattern index | `integrations/foundry/attack-patterns/README.md` |
