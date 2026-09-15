# Working corpus (Phase 2)

Normalized source material used to author `specification/SECURITY-CHECKLIST.yaml`
and `specification/COVERAGE-MAP.yaml`. Raw upstream files may be refreshed;
authored checks are the durable artifact.

## Contents

| File | Source | Notes |
|------|--------|-------|
| `SOURCES.yaml` | Index of Tier 1–3 URLs and retrieval dates | Canonical bibliography |
| `solodit-checklist.json` | Cyfrin/audit-checklist | Machine-readable Solodit items (~370 leaves) |
| `solodit-flat.yaml` | Derived | Flattened id/question/path for authoring |
| `defihacklabs-readme.md` | SunWeb3Sec/DeFiHackLabs | Incident list + PoC index |
| `defihacklabs-incidents.yaml` | Derived | Parsed incident titles by date |
| `defihacklabs-classified.yaml` | Derived | Heuristic vector tags for coverage mapping |
| `owasp-top10-2026.md` | OWASP SCS / Top 10 : 2026 | Ranked categories SC01–SC10 |

## Refresh

See `docs/EXTENDING.md` § Quarterly knowledge refresh.
