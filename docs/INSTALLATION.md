# Installation

## Prerequisites

The framework tooling manages its own Python environment with
[uv](https://docs.astral.sh/uv/); you do not need a system Python.

| Tool | Purpose | Install |
| ---- | ------- | ------- |
| uv | Python env + framework tooling | `curl -LsSf https://astral.sh/uv/install.sh \| sh` |
| Foundry | build / test / fuzz / invariants | `curl -L https://foundry.paradigm.xyz \| bash && foundryup` |
| Slither | static analysis | `uv tool install slither-analyzer` |
| git | version control (required) | your OS package manager |

Ensure Foundry's `forge` is first on `PATH` (Slither shells out to it):

```bash
export PATH="$HOME/.foundry/bin:$HOME/.local/bin:$PATH"
```

## Set up the framework

```bash
git clone <framework-repo> smart-contract-security-framework
cd smart-contract-security-framework
uv sync --locked          # install exact, reproducible tooling versions
uv run sfsec --version    # smoke test
uv run pytest -q          # run the framework's own test suite
```

`uv sync --locked` installs from the committed `uv.lock`, guaranteeing identical
versions on every machine and in CI.

## Install the framework into a target project

From inside your Foundry project:

```bash
uv run --project /path/to/smart-contract-security-framework sfsec init
```

This creates `.security/` (config, threat-model and invariants skeletons,
ledger and evidence directories), installs the Cursor rules into
`.cursor/rules/`, and copies `AGENTS.md`. It never overwrites existing files.

For convenience, add the wrappers in `tooling/bin/` to your `PATH`, which let you
run `security-init`, `security-status`, `security-check`, `security-diff`,
`security-report`, and `security-check-final` from anywhere:

```bash
export PATH="/path/to/smart-contract-security-framework/tooling/bin:$PATH"
```

## Next steps

1. Edit `.security/config.yaml`: set the feature flags honestly (they decide
   which checks apply) and the enforcement policy.
2. Complete `.security/threat-model.yaml` and `.security/invariants.yaml`
   (remove all `TODO(sfsec)` markers).
3. Commit `.security/`, then run `security-status`.

See [USAGE.md](USAGE.md) for the day-to-day workflow.
