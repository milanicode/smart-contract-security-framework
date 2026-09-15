# Assumptions — <project name>

> Every external fact this project's security DEPENDS ON but does not verify.
> If an assumption fails, the security argument fails with it. Each assumption
> is a bullet ("- ") so tooling can lift it into the report automatically.

## Assumptions

- TODO(sfsec): e.g. The owner key is held in a multisig and not compromised.
- TODO(sfsec): e.g. The oracle reports prices within 1% of market at least every N minutes.
- TODO(sfsec): e.g. Integrated ERC20 tokens do not take fees on transfer and do not rebase.

## Rejected assumptions

Things reviewers might assume that we deliberately do NOT rely on:

- TODO(sfsec): e.g. We do NOT assume callers are EOAs.
