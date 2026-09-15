# Review Methodology

How code review and evidence discipline work under this framework — for AI
agents and humans alike.

## Review is claims plus citations

A review that produces "looks good" produces nothing. A review produces:

- an **inventory** of what was examined (functions, call sites, storage
  writes), each with `file:line` citations;
- a **judgment** per item against a named acceptance criterion;
- **gaps**: what was not examined and why.

This is what analysis-class evidence means. Analysis notes passed to
`security-check --analysis` must contain the inventory, not just conclusions.
A note that says "reviewed all functions, no issues" without the enumeration
is unusable and reviewers should reject it.

## Deterministic before narrative

Wherever a claim CAN be checked by a tool, it MUST be: the tool's output is
the evidence and narrative merely interprets it. Analysis evidence is reserved
for what tools cannot decide — intent, economic sense, trust judgments,
completeness of an inventory.

## Change review (change-impact discipline)

Every code change triggers:

1. `security-diff` — which checks did this invalidate?
2. Threat-model delta — does the change add assets, actors, boundaries, or
   capabilities? If yes, the threat model changes first, then code review.
3. `security-check --affected` — re-verify what went stale.

A PR is reviewable only when `security-status` shows no stale results the PR
itself does not explain.

## Human review

Checks with `human_review_required: true` (economic security, assumption
sign-off) need a named human reviewer via `--review-file` + `--reviewed-by`.
The reviewer's note follows the same rules: claims with citations. The
framework records WHO reviewed; accountability is the point.

## Final review (release discipline)

Before declaring any milestone done:

1. `security-status` — zero stale, zero unexplained non-PASS.
2. `security-report` — read the "Not verified" section; it must be consciously
   acceptable, not surprising.
3. `security-check-final --exec` — the only authority on completeness.

An agent or developer who reports a milestone as "security-verified" without a
green gate is making an unsupported claim — the exact failure mode this
framework exists to prevent.
