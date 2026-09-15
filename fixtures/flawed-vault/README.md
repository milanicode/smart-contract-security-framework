# flawed-vault — enforcement fixture

A deliberately vulnerable Foundry vault used to prove the framework detects and
rejects invalid security states. **Do not use as example code.**

## The vulnerability

`src/Vault.sol::withdraw()` performs the ETH transfer **before** zeroing the
caller's balance (a checks-effects-interactions violation). A contract caller
reenters from its `receive()` hook and drains the vault. `patches/Vault.fixed.sol`
is the corrected version (state updated before the external call).

## What the fixture demonstrates

Run against the flawed source, the framework produces a rejecting state:

- `test/exploits/Reentrancy.t.sol::test_reentrancy_attack_fails` **fails** — the
  drain succeeds — so `SEC-TEST-002` (suite) and `SEC-REENT-001` are FAIL.
- Slither reports `reentrancy-eth`, so `SEC-TEST-005` / `SEC-EXT-001` are FAIL.

Apply `patches/Vault.fixed.sol` over `src/Vault.sol` and the automated checks
reach genuine PASS.

## Enforcement scenarios (tests/)

`tests/test_enforcement.py` seeds real ledger records and then corrupts state to
prove the gate rejects each invalid condition, mapping to the stable error codes:

| Scenario | Error |
| -------- | ----- |
| Applicable check never verified (skipped) | E001 |
| False/tampered PASS (missing or altered evidence artifact) | E002 |
| Hand-edited PASS with no evidence | E002 |
| Unresolved FAIL | E003 |
| BLOCKED where prohibited | E004 |
| UNVERIFIED where required | E005 |
| Stale PASS after source change | E007 |
| Broken hash chain / deleted ledger line | E008 |
| Framework-version mismatch | E009 |
| Missing threat model / invariants / broken traceability | E010 |
| NOT_APPLICABLE contradicting applicability | E011 |

`tests/test_integration_fixture.py` runs the real Foundry/Slither toolchain to
prove the FAIL-on-flawed / PASS-on-fixed directions and that a missing tool
yields BLOCKED (not a silent skip).

## Run it

```bash
# from the framework root
uv run pytest -q                        # hermetic enforcement + unit tests
uv run pytest -m integration -q         # requires forge + slither on PATH
```
