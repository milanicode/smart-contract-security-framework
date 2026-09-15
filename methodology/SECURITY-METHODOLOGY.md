# Security Methodology

This is the root methodology document: how security analysis is performed under
this framework. Companion documents detail each phase:

- [THREAT-MODELING.md](THREAT-MODELING.md) — deriving threats and requirements
- [INVARIANT-METHODOLOGY.md](INVARIANT-METHODOLOGY.md) — deriving and testing invariants
- [ADVERSARIAL-ANALYSIS.md](ADVERSARIAL-ANALYSIS.md) — the attacker phase
- [REVIEW-METHODOLOGY.md](REVIEW-METHODOLOGY.md) — code review and evidence discipline

## Principles

1. **Evidence-based.** A security claim exists only if evidence for it exists.
   An assertion — by a human or an AI — is not evidence. The framework
   distinguishes *deterministic evidence* (command executions with captured
   output, exit codes, tool versions, hashed artifacts) from *analysis
   evidence* (attributed reasoning). Both are recorded; they are never
   interchangeable.
2. **Fail-closed.** Every check starts UNVERIFIED. Nothing becomes PASS by
   default, by omission, or by narrative. See
   `specification/STATUS-MODEL.yaml` for the exact semantics.
3. **Reproducible.** Every deterministic evidence item records the exact
   command, tool version, and commit, so a third party can re-execute it and
   compare. The final gate's `--exec` mode does exactly that.
4. **Traceable.** The chain THREAT → REQUIREMENT → INVARIANT → TEST → EVIDENCE
   is machine-validated (check SEC-PROC-003). A test that traces to no threat
   is decoration; a threat that traces to no test is an open risk.
5. **Versioned.** Results are bound to a framework version, a checklist schema
   version, a check definition hash, and a commit. Old reports stay
   interpretable as the framework evolves.
6. **Model-independent.** All state lives in files and git. Any AI model, any
   tool, any human enters through the same artifacts and commands and sees the
   same security state.

## The verification workflow

Order matters — each phase produces the inputs of the next:

1. **Initialize** — `security-init` scaffolds `.security/` and installs rules.
2. **Threat model** — architecture, assets, actors, boundaries, attacker
   capabilities, threats, requirements (`.security/threat-model.yaml`).
3. **Invariants** — requirements become always-true properties
   (`.security/invariants.yaml`), each linked to concrete tests.
4. **Build & test** — unit, fuzz, and invariant tests in Foundry; static
   analysis with Slither. Run through `security-check` so results become
   ledger evidence, not terminal scrollback.
5. **Adversarial phase** — assume the code is vulnerable and try to prove it
   (see ADVERSARIAL-ANALYSIS.md). Successful exploits become findings and then
   permanent regression tests.
6. **Change impact** — after any code change, `security-diff` shows which
   results went stale; `security-check --affected` re-verifies them.
7. **Final gate** — `security-check-final` (CI: with `--exec`). Exit 0 is the
   *only* definition of "security verification complete".
8. **Report** — `security-report` renders the ledger for humans and machines.

## Roles

- **The tooling** is the authority: it writes records, computes staleness,
  and decides the gate.
- **AI agents** are orchestrators and analysts: they run commands, write
  threat models, tests, exploits, and analysis notes — which enter the record
  only as attributed evidence files.
- **Humans** review where judgment is required (`human_review_required`
  checks) and own accepted risks.

## Evidence requirements by claim type

| To claim | Minimum evidence |
| -------- | ---------------- |
| "tests pass" | `forge test --json` output as hashed artifact, exit code, tool version |
| "no reentrancy" | static-analysis output + per-call-site analysis note + failing exploit test |
| "only owner can X" | inventory of privileged functions + unauthorized-caller revert tests |
| "property P always holds" | invariant declared (INV-*) + stateful campaign execution artifact |
| "check does not apply" | justification consistent with applicability predicates |
| "risk accepted" | `accepted_risk` entry with justification and named approver |

What is **never** sufficient: "Checked.", "Looks safe.", "I reviewed it.",
"No vulnerabilities found." — with no artifacts attached.
