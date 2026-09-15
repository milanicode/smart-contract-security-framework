# Adversarial Analysis Methodology

The adversarial phase inverts the builder's mindset: **assume the
implementation is vulnerable and try to prove it.** Verification that only
confirms intended behavior is half a verification.

This phase is deliberately separate from testing (which asks "does it work?")
— it asks "how do I break it?". In Cursor it is invoked explicitly via the
`@50-adversarial-review` rule.

## Procedure

1. **Collect targets.** From the threat model and invariants: every security
   property is now a target to violate. Add implicit properties the code
   assumes (ordering, atomicity, caller identity).
2. **Adopt the attacker model.** Full attacker capabilities from the threat
   model: multiple accounts, attacking contracts, reentrancy, transaction
   ordering, flashloan-scale capital, precise gas control.
3. **Hunt sequence by sequence.** For each target property, construct concrete
   attack sequences: unusual orderings, reentrant paths, boundary values
   (0, 1 wei, max), first/last actor advantages, donation/inflation tricks,
   griefing via reverts in callbacks. Write the sequence down BEFORE testing
   it, with the expected profit or damage.
4. **Make attacks executable.** Every plausible sequence becomes a Foundry
   test in `test/exploits/` with an attacker contract where needed. Two
   outcomes, both valuable:
   - the attack succeeds → a finding (FND-\*) with the test as its proof;
   - the attack fails → the test stays as a regression proving that specific
     attack does not work.
5. **Record.** Attack reasoning and outcomes become analysis evidence
   (`--analysis` notes for the relevant checks, e.g. SEC-REENT-001); test
   executions become deterministic evidence via `security-check`.
6. **Feed back.** After a finding is fixed, the exploit test must flip to
   "attack fails" and is kept forever (enforced by SEC-TEST-004: resolved
   exploitable findings without a regression test fail the check).

## Exploit test conventions

- Location: `test/exploits/`, one file per attack family
  (`Reentrancy.t.sol`, `Inflation.t.sol`, ...).
- Names describe the attack and its required outcome:
  `test_reentrancy_attack_fails`, `test_first_depositor_inflation_unprofitable`.
- The test asserts the attack DOES NOT work (post-fix). While a finding is
  open, the failing form of the test is the finding's evidence.
- Attacker contracts live next to the tests; they are part of the security
  record, not scaffolding to delete.

## Honesty rules

- Not finding an exploit is NOT evidence of absence — record what was
  attempted and what was not. The analysis note must list attempted attack
  sequences, not just conclusions.
- Never weaken an attack to make it fail. The strongest version you can
  construct is the one that gets recorded.
