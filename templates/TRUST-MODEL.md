# Trust Model — <project name>

> Who can hurt whom. For every privileged role: what it can do, what damage a
> malicious/compromised holder could cause, and what limits that damage.
> Complements the `actors` section of `.security/threat-model.yaml`.

## Roles

### TODO(sfsec): e.g. Owner

- **Held by**: TODO(sfsec): multisig address / EOA / governance
- **Powers**: TODO(sfsec): pause, set fees, upgrade...
- **Worst case if malicious**: TODO(sfsec): can it steal funds? freeze them? for how long?
- **Mitigations**: TODO(sfsec): timelock, caps, revocation

## External dependencies trusted

| Dependency | Trusted for | Failure impact |
| ---------- | ----------- | -------------- |
| TODO(sfsec): e.g. Chainlink ETH/USD | fresh, accurate price | TODO(sfsec) |

## Explicitly untrusted

Everything not listed above — especially all callers, all calldata, all
external contracts not named here.
