# Security Report — reference structure

> Reports are GENERATED (`sfsec report --format md`) from the evidence ledger;
> they are never hand-written. This template documents the structure so humans
> know what to expect and reviewers can spot a non-generated imitation.

A generated report always contains, in order:

1. **Header** — project, generation time, framework version, exact commit
   (with a dirty-tree warning if applicable), and the gate verdict.
2. **The no-universal-claims disclaimer** — the report states what was
   verified, never "the contract is secure".
3. **Summary** — counts per status (PASS / FAIL / N/A / BLOCKED / UNVERIFIED /
   stale) and the evidence-class breakdown: how many PASSes rest on automated
   evidence only, automated + reasoning, or reasoning only.
4. **Gate errors** — if the gate fails, every error with its stable E-code.
5. **Checks table** — per check: ID, title, severity, status (with staleness),
   evidence types, and whether a human reviewed it.
6. **Findings** — open and resolved findings with their originating checks.
7. **Not verified** — the honesty section: every applicable check without
   current evidence, and why.
8. **Assumptions** — lifted from `.security/ASSUMPTIONS.md`.
9. **Limitations** — standing limitations, always including that the checklist
   covers only what it covers, at one commit, under one framework version.

Machine-readable form: `sfsec report --format json`, validated against
`schemas/report.schema.json`.
