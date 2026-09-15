# Invariants — <project name>

> Invariants live machine-readably in `.security/invariants.yaml`. This
> document is the human rationale: WHY each property must hold and what
> breaking it would mean. Method: `methodology/INVARIANT-METHODOLOGY.md`.

## INV-001 — TODO(sfsec): short name

- **Property**: TODO(sfsec): precise statement, e.g. "vault balance covers all deposits"
- **Realizes**: REQ-001
- **Why it must hold**: TODO(sfsec): what an attacker gains if it breaks
- **Boundary conditions**: TODO(sfsec): zero amounts, first depositor, empty vault, max values
- **Tested by**: `test/Invariants.t.sol::invariant_solvency` (stateful campaign),
  `test/exploits/...` (adversarial regression)
