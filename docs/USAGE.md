# Usage

All commands are available as `sfsec <cmd>` (or the `security-*` wrappers in
`tooling/bin/`). Examples below use the wrappers.

## Command reference

| Command | What it does | Exit code |
| ------- | ------------ | --------- |
| `security-init` | Install framework into a project | 0 |
| `security-status [--json]` | Derived state of every check | 0 if the gate would pass, else 1 |
| `security-check <ID>` | Run one check, record evidence | 0 if PASS/NA else 1 |
| `security-check --all` | Run every applicable check | 0 if all pass |
| `security-check --affected` | Run stale/unverified checks | 0 if all pass |
| `security-diff [--since <commit>]` | Which checks a change set invalidates | 0 if none impacted |
| `security-report [--format md\|json] [-o file]` | Report from the ledger | 0 |
| `security-check-final [--exec]` | The final gate | 0 = verification complete |

## Daily workflow

```bash
security-status                     # where do we stand?
# ... write threat model / invariants / tests ...
security-check SEC-TEST-002         # record the test-suite result
security-check SEC-REENT-001 \
  --analysis reentrancy-review.md --author agent:cursor   # hybrid check
security-check --affected           # after code changes
security-check-final                # the verdict
security-report -o SECURITY-REPORT.md
```

## Recording different kinds of evidence

**Automated checks** need no extra input:

```bash
security-check SEC-TEST-001         # forge build
security-check SEC-TEST-005         # slither
```

**Hybrid checks** need the automated part plus an attributed analysis note:

```bash
security-check SEC-ACCESS-001 \
  --analysis privileged-functions.md --author agent:cursor
```

The note must contain the inventory/reasoning with `file:line` citations, not
just a conclusion (see `methodology/REVIEW-METHODOLOGY.md`).

**Manual checks and human review** need a named human:

```bash
security-check SEC-ECON-001 \
  --analysis economic-analysis.md --author agent:cursor \
  --review-file human-signoff.md --reviewed-by "alice@team"
```

**Not applicable** (only where predicates permit it) needs a justification:

```bash
security-check SEC-DOS-001 --not-applicable --justify "no loops in codebase"
```

The runner refuses NOT_APPLICABLE that contradicts the config's feature flags.

## Change impact

```bash
security-diff                       # checks stale vs their own evidence commit
security-diff --since HEAD~3        # checks a range of commits would invalidate
security-check --affected           # re-verify what went stale
```

Keep the working tree clean when recording evidence: commit or `.gitignore`
scratch files first. Evidence recorded on a dirty source tree is rejected by
the gate (framework/build outputs like `.security/ledger/`, `out/`, `cache/` are
excluded from this check).

## Reading the gate

`security-check-final` fails with stable error codes (`E001`–`E011`, documented
in `src/sfsec/gate.py`). Use `--json` for machine-readable output. CI should
always use `--exec`, which additionally re-executes automated checks and rejects
any divergence from the recorded result.

"Security verification complete" means exactly one thing: this gate exits 0.
