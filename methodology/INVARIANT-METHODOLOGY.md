# Invariant Methodology

An invariant is a property of the system that must hold at all times, across
every reachable state — not just in scenarios someone thought to test.
Invariants are the strongest security tool this framework has, because Foundry
can hammer them with thousands of randomized call sequences.

Output: `.security/invariants.yaml` (schema-validated, checked by SEC-PROC-002)
with each invariant linked backward to requirements and forward to tests
(traceability checked by SEC-PROC-003, campaign execution by SEC-TEST-003).

## Deriving invariants from requirements

For each requirement (REQ-\*), ask: *what quantity or relationship would an
attacker have to distort to violate this?* That relationship is the invariant.

Standard families to consider for every protocol:

- **Solvency**: assets held ≥ obligations recorded
  (`address(vault).balance >= totalDeposits`).
- **Conservation**: value in − value out = value recorded; nothing minted from
  nowhere, nothing vanishes.
- **Monotonicity**: quantities that must only grow (or shrink) except through
  named operations.
- **Authorization**: state that only a named role's actions may change.
- **Bounds**: shares/price/fee values stay within provable ranges; rounding
  errors bounded and directed against the caller.
- **Liveness**: a user can always exit (withdraw path never permanently
  blocked) — often testable as "withdraw of recorded balance never reverts
  for solvent vault".

## Writing the tests

Each invariant lists its tests in `invariants.yaml` with `kind`:

- `invariant` — a stateful Foundry campaign (`invariant_*` function). Use a
  handler contract to constrain the fuzzer to *valid but adversarial* call
  sequences; ghost variables track totals the invariant compares against. See
  `integrations/foundry/README.md` for conventions and a handler skeleton.
- `fuzz` — randomized single-function properties (`testFuzz_*`), e.g.
  round-trip non-profitability.
- `unit` — pinned boundary scenarios (first depositor, zero amount, max value).
- `exploit_regression` — an attack that once worked (or was hypothesized) and
  must fail forever (`test/exploits/`).

Declared-but-untested invariants are mechanically detected: SEC-PROC-003 fails
when an invariant's `tests` list is empty or references identifiers that do not
exist in the test files.

## Quality bar

- The invariant statement must be precise enough that two people cannot
  interpret it differently; prefer adding a formal `expression`.
- Campaign parameters (runs, depth) are part of the evidence: they are captured
  in the `forge test --json` artifact recorded by SEC-TEST-003.
- When an invariant is violated by fuzzing, the counterexample sequence becomes
  an `exploit_regression` test BEFORE the fix is written, so the fix is proven
  against the actual attack.
