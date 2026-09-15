# Threat Modeling Methodology

Threat modeling is the first verification phase because everything downstream —
requirements, invariants, tests, adversarial analysis — tests against the
dangers named here. You cannot verify defenses against threats you never wrote
down.

Output: `.security/threat-model.yaml` (machine-readable, schema-validated) and
`.security/THREAT-MODEL.md` (narrative). Checked by SEC-PROC-001/003.

## The derivation chain

Work strictly in this order; each step interrogates the previous one:

1. **Architecture** — components, value flows, external dependencies, entry
   points. If you cannot draw it, you do not understand it yet.
2. **Assets (AST-\*)** — what is worth stealing, freezing, or corrupting:
   balances held, collateral, governance power, price authority, upgrade keys.
3. **Actors (ACT-\*)** — everyone who can interact: users, keepers, admins,
   arbitrary contracts, MEV searchers. Untrusted by default; each
   `trusted: true` needs written defense in TRUST-MODEL.md.
4. **Trust boundaries (TB-\*)** — every point where calls or data cross from
   less-trusted to more-trusted context. Each boundary is attack surface.
5. **Attacker capabilities** — the standard EVM attacker: multiple accounts,
   contract callers (reentrancy), transaction ordering (MEV), flashloan-scale
   intra-transaction capital, and full knowledge of the code. Weakening this
   model requires explicit justification.
6. **Threats (THR-\*)** — for each asset × capable actor × boundary: how could
   this asset be extracted, frozen, or corrupted? Write the attack narrative.
   Severity per `specification/SEVERITY.yaml`, judged by impact.
7. **Requirements (REQ-\*)** — for each threat, the testable property that
   neutralizes it. "The vault must be safe" is not testable; "withdraw never
   transfers more than the caller's recorded balance" is.

## Quality bar

- Every threat at/above the policy's traceability severity ends in
  requirements → invariants → tests, or carries an explicit `accepted_risk`
  with a named approver. SEC-PROC-003 enforces this mechanically.
- Threats are written as narratives an attacker could follow, not categories
  ("reentrancy" is a category; "attacker's fallback reenters withdraw before
  balance update, draining the vault" is a threat).
- The model is LIVING: any change to architecture, roles, or dependencies
  makes threat-model checks stale (their `affected_artifacts` include
  `src/**`), forcing a revisit.

## Anti-patterns

- Copying a generic threat list without tying it to this system's assets.
- Modeling only the happy attacker (single EOA, no capital, no ordering).
- Marking admin-compromise "out of scope" without an accepted_risk entry.
- Severities assigned by likelihood instead of impact.
