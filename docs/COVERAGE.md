# Security Knowledge Coverage

Machine-readable companion: [`specification/COVERAGE-MAP.yaml`](../specification/COVERAGE-MAP.yaml).

This map applies the framework’s honesty principle to the knowledge base:
every OWASP SC Top 10 : 2026 entry and every major DeFiHackLabs vector family
maps to check IDs **or** an explicit out-of-scope / partial-coverage note.

## OWASP Smart Contract Top 10 : 2026

| ID | Theme | Primary categories |
|----|-------|--------------------|
| SC01:2026 | Access Control | ACCESS, GOV (auth), AI (agent roles) |
| SC02:2026 | Business Logic | LOGIC, GOV |
| SC03:2026 | Price Oracle Manipulation | ORACLE |
| SC04:2026 | Flash Loan–Facilitated Attacks | FLASH, ECON |
| SC05:2026 | Lack of Input Validation | INPUT, TOKEN (integration), SIG (permit) |
| SC06:2026 | Unchecked External Calls | EXT |
| SC07:2026 | Arithmetic Errors | MATH, TOKEN (4626 math) |
| SC08:2026 | Reentrancy | REENT |
| SC09:2026 | Integer Overflow/Underflow | MATH |
| SC10:2026 | Proxy & Upgradeability | UPGRADE |

Exact check ID lists live in `COVERAGE-MAP.yaml`.

## DeFiHackLabs vector families

Mapped families: reentrancy, oracle, flashloan, access_control, governance,
precision (donation/inflation), callback, arbitrary_call, signature, eip7702,
proxy, logic. See YAML for check IDs. Incidents are referenced by URL only;
PoC code is **not** vendored.

## Explicit gaps / out of scope

| Class | Coverage | Notes |
|-------|----------|-------|
| Private-key theft / phishing | Partial (OPS) | Documented via SEC-OPS-*; not a code PASS |
| AI prompt-injection | Out of scope | Declared via SEC-AI-004; on-chain caps still in AI checks |
| CEX / custodial breach | Out of scope | OWASP Alternate Top 15 |
| Cross-chain MEV bridge leakage | Partial | Honourable mention; extend when bridge features appear |

## Attack-pattern library

Executable skeletons: `integrations/foundry/attack-patterns/`. Used by
adversarial review (`cursor/rules/50-adversarial-review.mdc`) and referenced
from exploit-oriented checks.

## Refresh

Quarterly process: `docs/EXTENDING.md` § Quarterly knowledge refresh.
