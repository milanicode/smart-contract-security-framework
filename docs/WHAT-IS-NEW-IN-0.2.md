# What’s New in v0.2 (plain-language)

Phase 1 built the **machinery**: ledger, gate, commands, schemas, and a small
seed checklist to prove the system works. Phase 2 (v0.2) fills that machinery
with a real **security checklist** — the questions the framework can force you
to answer with evidence.

Read this if you want to know what shipped and what the jargon means. For how
the system works day to day, stay with [HOW-IT-WORKS.md](HOW-IT-WORKS.md).

## In one sentence

v0.2 turns “we should think about reentrancy / oracles / governance…” into
**~120 named checks** the gate can refuse to pass until each one has proof —
but only the ones that apply to *your* project.

## What you actually got

| Piece | Plain meaning |
| ----- | ------------- |
| **Security checklist** (`specification/SECURITY-CHECKLIST.yaml`) | The list of checks (IDs like `SEC-REENT-001`). Each one says what to prove, how, and what evidence counts. |
| **Categories** (19 of them) | Folders for related checks — access control, oracles, math, ops, etc. |
| **Feature flags** (in `.security/config.yaml`) | Switches that say what your project *is* (uses oracles? upgradeable? governance?). They turn whole groups of checks on or off. |
| **Coverage map** ([COVERAGE.md](COVERAGE.md)) | An honesty sheet: which real-world attack classes we claim to cover, and which we admit we don’t. |
| **Attack-pattern skeletons** (`integrations/foundry/attack-patterns/`) | Starter exploit tests you copy into your project when playing attacker — not finished exploits for a specific protocol. |
| **Corpus** (`corpus/`) | Research notes and source indexes used to *write* the checklist. You don’t run this in a normal project. |
| **Linter** (`tests/test_checklist_lint.py`) | Automatic tests that every check is runnable (no “check that requires magic evidence nobody can produce”). |
| **Flawed-vault fixture updates** | Our demo vault’s config was updated so we can test that new check groups turn on/off correctly. |

Passing the gate still means only: *required evidence exists for applicable
checks at this commit.* It is **not** a certificate that the contract is safe.

## Feature flags (the important day-to-day idea)

When you run `sfsec init`, you get a `.security/config.yaml` with a `features:`
block. Those booleans are **feature flags**.

Think of them as answering: *“What kind of protocol is this?”*

Examples:

- `uses_oracle: true` → oracle checks apply (price feeds, staleness, manipulation).
- `is_upgradeable: true` → upgrade/proxy/initializer checks apply.
- `uses_governance: true` → voting / timelock / proposal checks apply.
- `supports_eip7702_callers: true` → checks for delegated-EOA / EIP-7702 style callers.
- `has_agent_integration: true` → checks for AI-agent wallets (spending caps, session keys).

If a flag is `false`, those checks become **NOT_APPLICABLE** automatically.
That’s good — a simple vault shouldn’t need governance checks.

**Honesty rule:** don’t set a flag `false` just to skip work. If the code uses
oracles, say so. Dishonest flags are themselves a process finding
(`SEC-PROC-006`).

### “Fixture flags”?

The **fixture** is `fixtures/flawed-vault/` — a tiny deliberately-buggy vault
we use to test the framework itself (not your product).

“Fixture flags” just means: we turned on a few Phase 2 feature flags in that
demo vault’s `config.yaml` (business logic, token quirks, ERC-4626, EIP-7702)
so our tests can prove those new check groups correctly show up as applicable
or not. You only care about **your** project’s `config.yaml`.

## Categories (what each bucket is about)

Every check ID looks like `SEC-<CATEGORY>-<number>`. Here’s what the buckets
mean in normal language:

### Always / process

| Code | Name | In plain words |
| ---- | ---- | -------------- |
| **PROC** | Process & artifacts | Did you actually write a threat model, invariants, assumptions? The gate can fail you for skipping homework. |
| **TEST** | Testing quality | Does it compile? Do tests pass? Are there invariant/fuzz/exploit regressions? Did Slither run? |

### Classic smart-contract risk (OWASP Top 10–aligned)

| Code | Name | In plain words |
| ---- | ---- | -------------- |
| **ACCESS** | Access control | Who is allowed to call dangerous functions? Can a random wallet become admin? |
| **LOGIC** | Business logic | Even if low-level code looks fine, does the *product* do the wrong economic thing? |
| **ORACLE** | Oracles / prices | Can someone fake or stale a price feed and drain the protocol? |
| **FLASH** | Flash loans | Same-transaction borrowed capital: are callbacks authenticated and repay enforced? |
| **INPUT** | Input validation | Bad parameters, open “call this address with this data” helpers, missing bounds. |
| **EXT** | External calls | Ignoring call failures, dangerous `delegatecall`, spoofable callbacks. |
| **MATH** | Arithmetic & accounting | Rounding tricks, overflow, share-price inflation, precision cycling. |
| **REENT** | Reentrancy | Attacker contract calls back mid-function and steals / desyncs state. |
| **UPGRADE** | Proxies & upgrades | Who can upgrade? Can someone re-initialize and seize the contract? |

### Specialist surfaces (only if your features say so)

| Code | Name | In plain words |
| ---- | ---- | -------------- |
| **SIG** | Signatures & permits | Replayable signatures, broken EIP-712 domains, permit nonce griefing. |
| **GOV** | Governance | Flashloan votes, malicious proposals, timelock bypasses. |
| **TOKEN** | Weird tokens | Fee-on-transfer, rebasing, ERC-4626 donation attacks, ERC-777/1155 hooks. |
| **DELEG** | EIP-7702 / delegation | Code that assumes “EOA = safe human” when the account can temporarily run attacker code. |
| **ECON** | Economic / MEV | Incentive and market attacks that aren’t a single missing `require`. |
| **DOS** | Denial of service | Unbounded loops, push-payments that let one user brick everyone else. |

### Ops and AI (honest about real-world losses)

| Code | Name | In plain words |
| ---- | ---- | -------------- |
| **OPS** | Operations & keys | Multisig custody, deploy records, monitoring, incident contacts. Mostly **human-reviewed docs**, because stolen keys aren’t fixed by a Solidity tweak. |
| **AI** | AI-agent on-chain surface | If an AI agent can spend from a wallet/contract: caps, session-key scope, no admin escalation. **Prompt-injection defense of the AI itself is out of scope** (we say so in the coverage map). |

Rough counts today: about **122 checks** total, spread across those 19
categories (ACCESS/LOGIC/TOKEN are among the largest).

## What is the “corpus”?

**Corpus = the homework pile used to write the checklist**, not something you
install into your dapp.

Inside `corpus/` you’ll find things like:

- a copy/index of Solodit’s audit questions,
- notes from OWASP Smart Contract Top 10 : 2026,
- a parsed list of DeFiHackLabs incident titles,

…so future maintainers can refresh the knowledge base without starting from
zero. Day-to-day developers and agents use the **checklist**, **coverage map**,
and **attack-pattern skeletons** — not the corpus folder.

## Attack-pattern library (practical)

When the workflow says “be the attacker,” don’t invent a blank test from
scratch every time. Copy a skeleton from
`integrations/foundry/attack-patterns/` into your project’s `test/exploits/`,
wire it to *your* contracts, and try the strongest attack you can.

If the attack succeeds → finding.  
If it fails after a fix → keep it forever as a regression test.

## Coverage honesty

We map famous risk lists (OWASP SC Top 10 : 2026, DeFiHackLabs-style vector
families) to check IDs in [COVERAGE.md](COVERAGE.md).

We also list what we **don’t** fully cover in code — for example private-key
phishing (OPS docs only) or AI prompt injection (declared out of scope).
Hiding gaps would violate the same honesty rule as the gate.

## What changed for *you* as a developer

1. After `sfsec init`, fill **feature flags** honestly in `.security/config.yaml`.
2. Run `sfsec status` — you’ll see far more checks than in v0.1; many will be
   `NOT_APPLICABLE` if flags are off.
3. For applicable checks, produce evidence the same way as Phase 1
   (`sfsec check …`, tests, Slither, analysis notes, human review where required).
4. Use attack-pattern skeletons during adversarial review.
5. Ignore `corpus/` unless you’re extending the framework’s knowledge base
   ([EXTENDING.md](EXTENDING.md)).

## Going deeper

- [HOW-IT-WORKS.md](HOW-IT-WORKS.md) — how the whole system works
- [COVERAGE.md](COVERAGE.md) — Top 10 / incident coverage matrix
- [EXTENDING.md](EXTENDING.md) — how to add checks; quarterly refresh
- [USAGE.md](USAGE.md) — commands
- `specification/SECURITY-CATEGORIES.yaml` — full category registry
- `specification/SECURITY-CHECKLIST.yaml` — every check definition
