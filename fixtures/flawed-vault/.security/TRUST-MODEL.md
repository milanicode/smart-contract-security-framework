# Trust Model — flawed-vault

## Roles

### Owner

- **Held by**: deployer EOA (fixture; production would require a multisig)
- **Powers**: pause and unpause the vault
- **Worst case if malicious**: indefinite freeze of deposits and withdrawals; cannot take funds
- **Mitigations**: none in fixture; documented as accepted liveness risk

## External dependencies trusted

None. The vault holds raw ETH and calls no external contracts other than
returning ETH to callers.

## Explicitly untrusted

All callers, all calldata, and all withdraw recipients — including during the
outbound ETH transfer, when the caller's code runs mid-function.
