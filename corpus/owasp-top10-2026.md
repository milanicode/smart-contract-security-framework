# OWASP Smart Contract Top 10 : 2026 (summary for authoring)

Source: https://scs.owasp.org/sctop10/ (retrieved 2026-09-14)

## Ranking

1. **SC01:2026** — Access Control Vulnerabilities
2. **SC02:2026** — Business Logic Vulnerabilities
3. **SC03:2026** — Price Oracle Manipulation
4. **SC04:2026** — Flash Loan–Facilitated Attacks
5. **SC05:2026** — Lack of Input Validation
6. **SC06:2026** — Unchecked External Calls
7. **SC07:2026** — Arithmetic Errors
8. **SC08:2026** — Reentrancy Attacks
9. **SC09:2026** — Integer Overflow and Underflow
10. **SC10:2026** — Proxy & Upgradeability Vulnerabilities

## Empirical basis (2025 smart-contract incidents)

- ~122 deduplicated smart-contract incidents
- ≈ $905.4M analysed losses
- Companion: SCWE (https://scs.owasp.org/SCWE/), SCS checklists

## Honourable mentions (not Top 10 but in-scope for this framework)

- Permit front-running & nonce DoS → SIG
- Front-running & MEV → ECON
- DoS & griefing → DOS
- Governance-specific → GOV
- Cryptographic & signature schemes → SIG
- Ops / key / phishing (Alternate Top 15) → OPS (procedural) + out-of-scope notes in COVERAGE-MAP
