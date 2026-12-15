# Smart Contract Security Verification Framework

[![ci](https://github.com/milanicode/smart-contract-security-framework/actions/workflows/ci.yml/badge.svg)](https://github.com/milanicode/smart-contract-security-framework/actions/workflows/ci.yml)

A reusable, **model-independent** system for repeatable security verification of
EVM smart contracts, designed for AI coding agents, deterministic tooling,
CI/CD, and human reviewers to share one source of truth.

Its central principle: **an assertion that a check was performed is never
evidence.** Security status is fail-closed, evidence-based, reproducible,
traceable, versioned, and machine-readable. Automated evidence is re-executed
in CI rather than trusted, so an AI agent cannot talk its way to a PASS; what an
agent or reviewer *writes* is recorded and attributed, and judging it remains a
human job (see [Known limitations](docs/ARCHITECTURE.md#known-limitations)).

> **New here? Read [docs/HOW-IT-WORKS.md](docs/HOW-IT-WORKS.md)** — a
> plain-language overview for any developer, no blockchain background needed.
>
> **New in v0.2:** [docs/WHAT-IS-NEW-IN-0.2.md](docs/WHAT-IS-NEW-IN-0.2.md) —
> a structured guide to the security knowledge base: glossary of concepts,
> deliverables, and the full category reference.

> **Scope:** v0.2 includes a populated security knowledge base (122 checks
> across 19 categories) grounded in OWASP SC Top 10 : 2026, Solodit, and
> DeFiHackLabs incident classes — see
> [docs/WHAT-IS-NEW-IN-0.2.md](docs/WHAT-IS-NEW-IN-0.2.md) (guide) and
> [docs/COVERAGE.md](docs/COVERAGE.md) (matrix). Passing the gate is still
> **not** a claim that any contract is secure; it means required evidence
> exists for applicable checks at this commit.

## What you get

- **Machine-readable specification** — JSON Schemas (draft 2020-12) for checks,
  ledger, report, threat model, invariants, and config; a fail-closed status
  model; open severity/category registries.
- **Deterministic tooling** (`sfsec`) — `security-init`, `security-status`,
  `security-check` (`--all`/`--affected`), `security-diff`, `security-report`,
  and the `security-check-final` gate. Agents orchestrate; the tooling decides.
- **Append-only, hash-chained evidence ledger** bound to git commits, with
  automatic staleness after relevant source changes.
- **Adapters** for Foundry (build/test/fuzz/invariants), Slither, source
  capture, and traceability — each reports availability and BLOCKs rather than
  skipping.
- **Cursor rules + AGENTS.md** encoding the security contract for any AI model.
- **CI workflow template** (`integrations/ci/`) that independently re-verifies a project using the framework.
- **A deliberately flawed fixture** and a test suite proving the framework
  rejects invalid states (missing evidence, false PASS, stale results, broken
  ledger, missing threat model, and more).

## Quick start

```bash
# One-time framework setup
uv sync --locked
uv run pytest -q

# In your Foundry project
uv run --project /path/to/this/framework sfsec init
# edit .security/config.yaml, threat-model.yaml, invariants.yaml
uv run --project /path/to/this/framework sfsec status
```

Full setup in [docs/INSTALLATION.md](docs/INSTALLATION.md); daily commands in
[docs/USAGE.md](docs/USAGE.md).

## Repository layout

```
methodology/     Layer A — how analysis is performed
specification/   Layer B — checks, statuses, severities, categories
schemas/         Layer B — JSON Schemas (draft 2020-12)
cursor/rules/    Layer C — focused .mdc rules
AGENTS.md        Layer C — the agent security contract
src/sfsec/       Layer D — deterministic tooling (adapters, ledger, gate, report)
tooling/bin/     Layer D — security-* command wrappers
integrations/    Foundry, static-analysis, and CI integration
fixtures/        A flawed project + fixed patch for enforcement testing
tests/           Framework self-tests (hermetic + integration)
docs/            HOW-IT-WORKS, WHAT-IS-NEW-IN-0.2, ARCHITECTURE, INSTALLATION,
                 USAGE, EXTENDING, COVERAGE, COMPATIBILITY
corpus/          Bibliography of the research sources behind the checklist
```

## Guarantees

The architecture is stress-tested against 14 evasion questions (can an AI skip a
check, mark PASS without evidence, let BLOCKED/UNVERIFIED become PASS, keep stale
results, pass without a threat model, etc.) — answers and the mechanisms behind
them are in [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md#architectural-self-review).

## Documentation

| Audience | Start with |
| -------- | ---------- |
| Any developer | [docs/HOW-IT-WORKS.md](docs/HOW-IT-WORKS.md) |
| What v0.2 added | [docs/WHAT-IS-NEW-IN-0.2.md](docs/WHAT-IS-NEW-IN-0.2.md) |
| Setting up | [docs/INSTALLATION.md](docs/INSTALLATION.md) |
| Using it | [docs/USAGE.md](docs/USAGE.md) |
| Coverage honesty | [docs/COVERAGE.md](docs/COVERAGE.md) |
| Designing/auditing it | [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md) |
| Extending the checklist | [docs/EXTENDING.md](docs/EXTENDING.md) |
| Upgrades over time | [docs/COMPATIBILITY.md](docs/COMPATIBILITY.md) |
| AI agents | [AGENTS.md](AGENTS.md) |
