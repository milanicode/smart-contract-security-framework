# Security Test Plan — flawed-vault

## Test layers

| Layer | Location | Covers |
| ----- | -------- | ------ |
| Unit | `test/Vault.t.sol` | deposit/withdraw scenarios, unauthorized pause/unpause reverts (REQ-002) |
| Fuzz | `test/Vault.t.sol::testFuzz_roundTrip_no_profit` | round-trip conservation across random amounts |
| Invariant | `test/Invariants.t.sol` | INV-001 solvency, accounting consistency, via handler campaign |
| Exploit regression | `test/exploits/Reentrancy.t.sol` | THR-001 reentrancy drain must be unprofitable |

## Coverage intent

`withdraw(uint256)` is the security-critical path (external call + accounting)
and is covered by all four layers. `pause()/unpause()` are covered by
unauthorized-caller unit tests.

## Campaign settings

`foundry.toml`: invariant runs=64 depth=32 (fixture-sized; a real project
would run larger campaigns in CI), fuzz runs=256.

## What is intentionally NOT tested

Owner-key compromise (documented in TRUST-MODEL.md as accepted liveness risk).
