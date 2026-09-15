# Security Test Plan — <project name>

> How the security requirements and invariants of this project are exercised.
> Every invariant in `.security/invariants.yaml` must appear here with its
> concrete tests. Method: `methodology/REVIEW-METHODOLOGY.md` §Testing.

## Test layers

| Layer | Location | Purpose |
| ----- | -------- | ------- |
| Unit tests | `test/*.t.sol` | Specific scenarios, including revert paths (`test_RevertWhen_*`) |
| Fuzz tests | `test/*.t.sol` (`testFuzz_*`) | Randomized inputs against single functions |
| Invariant tests | `test/Invariants.t.sol` (`invariant_*`) | Random call sequences against always-true properties |
| Exploit regressions | `test/exploits/*.t.sol` | Real attack attempts that must fail forever |

## Coverage intent

TODO(sfsec): For each contract, which functions are security-critical and which
test layers cover them. Note deliberate gaps and why they are acceptable.

## Fuzz/invariant campaign settings

TODO(sfsec): runs/depth in foundry.toml (and the CI profile if different).
Record the rationale — larger campaigns for higher-value targets.

## What is intentionally NOT tested

TODO(sfsec): honesty section. Anything untested here must also appear in
ASSUMPTIONS.md or the report's unverified areas.
