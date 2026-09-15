# How It Works (plain-language overview)

This document explains the framework for **any developer**, with no assumed
background in smart-contract security or auditing. Read this first; the deeper
technical documents are linked at the end.

## The problem it solves

When an AI assistant (or a person) says *"I checked the contract, it's safe,"*
you have no way to know whether that is true. They might have looked carefully,
or glanced for two seconds, or hallucinated the whole thing.

This framework's core idea is simple: **claims don't count, evidence does.**
Nobody's word — human or AI — is accepted. What's accepted is proof you can
inspect and re-run yourself: test results, tool output, and files bound to an
exact version of the code. It works like accounting. You don't trust "I paid
that invoice"; you trust the receipt.

## The building blocks

**Foundry** is the standard toolkit for building and testing Solidity (the
language of Ethereum smart contracts). The framework uses three kinds of tests
it can run, from gentlest to most aggressive:

- *Unit tests* — "does this function do the right thing in this specific case?"
- *Fuzz tests* — Foundry throws thousands of random inputs at a function trying
  to make it misbehave, catching edge cases people don't think of.
- *Invariant tests* — you declare rules that must *always* be true (for example,
  "the vault always holds enough money to cover everyone's deposits"), and
  Foundry calls the contract in thousands of random sequences trying to break
  them. This catches bugs that only appear after an odd chain of actions.

**Slither** (from Trail of Bits, a leading security firm) reads the code without
running it and flags around a hundred known bug patterns — like a spellchecker
for security mistakes.

**Exploit tests** are the attacker's phase written down as code: real attempts
to steal funds or break the rules. If an attack works, that's a finding; once
it's fixed, the attack stays forever as a test so the bug can't come back.

**The evidence ledger** is an append-only logbook. Every check that runs writes
a record: what was checked, when, against which exact version of the code (its
git commit), with which command, which tool version, and what the output was.
Records are never edited or deleted — like a bank statement.

**The final gate** is a plain program (not an AI) that reads the ledger and the
code and answers one yes/no question: *is every required check verifiably done?*
If any evidence is missing, any check failed, or the code changed after it was
checked, the gate says no — and your CI blocks the change. No amount of
confident talk gets past it.

## The order of work, and why

The steps build on each other, so the order matters:

1. **Set up** the project (`security-init`).
2. **Threat model** — write down what's valuable, who can attack it, and what
   could go wrong. You can't defend against dangers you never named.
3. **Invariants** — turn each danger into a rule that must always hold, and give
   each rule an ID. You can't write meaningful tests without knowing the rules.
4. **Test and analyze** — run the unit/fuzz/invariant tests and Slither, through
   the framework so results become evidence rather than disappearing scrollback.
5. **Attack** — deliberately try to break it, turning successful attacks into
   permanent tests.
6. **Check impact of changes** — after editing code, the framework shows which
   past results are now out of date (*stale*) and re-verifies them. Editing one
   line automatically re-opens every check that line could affect.
7. **Final gate** — the one and only definition of "done."
8. **Report** — a generated summary of exactly what was and wasn't verified.

## The five states a check can be in

Every check starts as **UNVERIFIED** and can only move once there's evidence:

- **PASS** — proven done, with all required evidence, on clean code.
- **FAIL** — a problem was demonstrated (this is the system working).
- **NOT_APPLICABLE** — genuinely doesn't apply (with a written reason).
- **BLOCKED** — couldn't run for a stated reason, e.g. a tool is missing.
- **UNVERIFIED** — nothing trustworthy is known yet.

The iron rule: anything that isn't a proven PASS is treated as not-done. Tests
passing is *not* the same as a security PASS; it's one piece of evidence for
specific checks.

## A single check's life (worked example)

Take *"withdrawals can't be drained by reentrancy"* (a classic attack where a
malicious contract calls back in mid-withdrawal to take money twice):

1. It starts **UNVERIFIED**.
2. You run `security-check SEC-REENT-001`. The framework runs Slither's
   reentrancy detectors, runs your exploit test that actually attempts the
   drain, and takes your written analysis of each place the code makes an
   external call.
3. If the exploit succeeds or evidence is missing, the check becomes **FAIL** or
   stays **UNVERIFIED** — never PASS.
4. Once the code is fixed, the exploit fails, Slither is clean, and your
   analysis is attached, it becomes **PASS** — with all of that recorded.
5. Later, someone edits the withdrawal code. The framework marks the check
   **stale**, and the gate refuses to pass until it's re-verified.

## Where the AI fits

The AI does the work — writing threat models, tests, and exploits, and running
the tools. But it is never the judge: only the framework's tooling can mark a
check passed, and only with evidence attached. A different AI model, or a human,
can open the same repository and see the exact same security state, because all
of it lives in files and git rather than in any one assistant's memory.

## Going deeper

- [WHAT-IS-NEW-IN-0.2.md](WHAT-IS-NEW-IN-0.2.md) — plain-language tour of the
  knowledge base, categories, and feature flags
- [ARCHITECTURE.md](ARCHITECTURE.md) — design decisions, guarantees, self-review
- [USAGE.md](USAGE.md) — day-to-day commands
- [INSTALLATION.md](INSTALLATION.md) — setup
- [methodology/](../methodology/) — how each analysis phase is performed
- [specification/STATUS-MODEL.yaml](../specification/STATUS-MODEL.yaml) — exact status rules
- [schemas/](../schemas/) — the machine-readable contracts
