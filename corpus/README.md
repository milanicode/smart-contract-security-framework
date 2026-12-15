# Working corpus

The checks in `specification/SECURITY-CHECKLIST.yaml` and the coverage map in
`specification/COVERAGE-MAP.yaml` were authored from public research sources.
This folder keeps the bibliography, not the sources themselves: third-party
material (the Cyfrin/Solodit audit checklist, the DeFiHackLabs incident index)
is referenced by URL and is not redistributed here. The authored checks are
the durable artifact.

## Contents

| File | What it is |
| ---- | ---------- |
| `SOURCES.yaml` | Bibliography of every source with URL and retrieval date |
| `owasp-top10-2026.md` | Short summary of the OWASP Smart Contract Top 10 : 2026 ranking (category names only) |

## Refreshing

When you refresh the knowledge base, download the sources listed in
`SOURCES.yaml` into `corpus/.cache/`. That folder is gitignored, so working
copies never end up in the repository. The procedure is in
[`docs/EXTENDING.md`](../docs/EXTENDING.md#quarterly-knowledge-refresh).
