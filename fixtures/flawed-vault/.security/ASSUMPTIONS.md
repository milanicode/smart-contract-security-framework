# Assumptions — flawed-vault

Every external fact this project's security depends on but does not verify.

## Assumptions

- The owner key is held securely; a compromised owner can freeze the vault (pause) but cannot access funds.
- Callers may be arbitrary contracts; no assumption of EOA callers is made anywhere.
- The chain provides standard EVM semantics; no L2-specific reordering guarantees are relied upon.

## Rejected assumptions

- We do NOT assume withdraw recipients behave benignly during the ETH transfer.
