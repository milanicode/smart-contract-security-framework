# Foundry Integration

How the framework uses Foundry, and the conventions target projects follow so
their tests can serve as evidence.

## What the adapters run

| Adapter | Command | Evidence type |
| ------- | ------- | ------------- |
| `forge_build` | `forge build` | `command_output` |
| `forge_test` | `forge test --json` (+ `--match-test/--match-contract/--match-path` filters) | `test_execution`, `fuzz_execution`, `invariant_execution`, or `exploit_test` (per `evidence_type` arg) |

The full JSON output is stored as a hashed artifact under
`.security/evidence/<record_id>/`, so any later reader can inspect exactly
which tests ran and what they reported. `allow_empty: false` (the default)
means zero matched tests FAILS the step — a check can never be satisfied by
tests that do not exist.

## Test naming conventions (what checks match on)

| Kind | Convention | Used by |
| ---- | ---------- | ------- |
| Unit | `test_*`, revert paths `test_RevertWhen_*` | SEC-TEST-002, SEC-ACCESS-001 |
| Fuzz | `testFuzz_*` | SEC-MATH-001 |
| Invariant | `invariant_*` in `test/Invariants.t.sol` | SEC-TEST-003 |
| Exploit regression | `test/exploits/*.t.sol` | SEC-TEST-004, SEC-REENT-001, other `*exploit*` checks |

## Attack-pattern skeletons

Reusable exploit-test skeletons (not DeFiHackLabs source) live in
[`attack-patterns/`](attack-patterns/). Copy into a project’s
`test/exploits/` during adversarial review. See that directory’s README for
family → check ID mapping.

## Invariant handler pattern

Stateful campaigns need a handler that constrains the fuzzer to valid but
adversarial sequences and tracks ghost totals:

```solidity
contract VaultHandler is Test {
    Vault public vault;
    uint256 public ghost_totalDeposited;
    uint256 public ghost_totalWithdrawn;

    // Multiple simulated actors, including a contract that can reenter.
    address[] public actors;

    function deposit(uint256 actorSeed, uint256 amount) external {
        address actor = actors[bound(actorSeed, 0, actors.length - 1)];
        amount = bound(amount, 0, 100 ether);
        vm.deal(actor, amount);
        vm.prank(actor);
        vault.deposit{value: amount}();
        ghost_totalDeposited += amount;
    }
    // withdraw(...), etc.
}

contract Invariants is Test {
    function invariant_solvency() external view {
        assertGe(address(vault).balance,
                 handler.ghost_totalDeposited() - handler.ghost_totalWithdrawn());
    }
}
```

Rules: do not constrain amounts/actors so tightly that attacks become
unreachable; include a contract actor capable of reentering; document campaign
size in `foundry.toml` — it is part of the evidence.

## Campaign configuration

```toml
# foundry.toml
[invariant]
runs = 256          # sequences per invariant
depth = 64          # calls per sequence
fail_on_revert = false

[fuzz]
runs = 1024
```

CI may use a heavier profile (`[profile.ci.invariant]`) — the evidence records
which profile ran. Counterexamples that Foundry persists in the failure
directory should be frozen as `exploit_regression` tests, not merely replayed.
