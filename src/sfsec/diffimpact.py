"""Change-impact analysis: which checks does a change set invalidate?

security-diff answers "if these files change, which security results become
stale, and why" — either against each check's own latest evidence (default) or
against an arbitrary base commit (--since).
"""

from dataclasses import dataclass
from typing import Any

from sfsec import gitinfo
from sfsec.globmatch import any_glob_match
from sfsec.project import Project
from sfsec.state import resolve_states


@dataclass
class Impact:
    check_id: str
    title: str
    severity: str
    current_status: str
    matched_files: list[str]


def impacts_since(project: Project, since_commit: str) -> list[Impact]:
    """Checks whose affected_artifacts intersect files changed since a commit."""
    changed = sorted(gitinfo.changed_files_since(project.root, since_commit))
    impacts: list[Impact] = []
    for state in resolve_states(project).values():
        if not state.applicable:
            continue
        globs = state.check["affected_artifacts"]
        hits = [f for f in changed if any_glob_match(globs, f)]
        if hits:
            impacts.append(
                Impact(
                    check_id=state.check_id,
                    title=state.check["title"],
                    severity=state.check["severity"],
                    current_status=state.status,
                    matched_files=hits,
                )
            )
    return impacts


def affected_check_ids(project: Project) -> list[str]:
    """Checks needing (re)verification NOW: stale or unverified applicable checks.
    This is what `security-check --affected` runs."""
    out = []
    for state in resolve_states(project).values():
        if state.applicable and (state.stale or state.status == "UNVERIFIED"):
            out.append(state.check_id)
    return sorted(out)


def stale_details(project: Project) -> list[dict[str, Any]]:
    details = []
    for state in resolve_states(project).values():
        if state.applicable and state.stale:
            details.append(
                {
                    "check_id": state.check_id,
                    "recorded_status": state.recorded_status,
                    "reasons": state.stale_reasons,
                }
            )
    return details
