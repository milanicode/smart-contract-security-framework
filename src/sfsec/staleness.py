"""Staleness: a security result must not remain valid after relevant changes.

Evidence is bound to the commit it was produced at. A record is STALE when any
file matching the check's affected_artifacts globs differs between that commit
and the current working tree (committed or not). Stale PASS gates as UNVERIFIED.

Additional staleness sources:
- the evidence commit is unknown to the repository (rebased away / fabricated)
- the check definition changed since verification (procedure no longer the one
  that was executed)
"""

from typing import Any

from sfsec import gitinfo
from sfsec.checklist import check_definition_hash
from sfsec.globmatch import any_glob_match
from sfsec.project import Project


def staleness_reasons(
    record: dict[str, Any], check: dict[str, Any], project: Project
) -> list[str]:
    reasons: list[str] = []
    commit = record["repo"]["commit"]
    if not gitinfo.commit_exists(project.root, commit):
        return [f"evidence commit {commit[:12]} is unknown to this repository"]
    changed = {
        f for f in gitinfo.changed_files_since(project.root, commit)
        if not gitinfo.is_generated(f)
    }
    globs = check["affected_artifacts"]
    hits = sorted(f for f in changed if any_glob_match(globs, f))
    if hits:
        shown = ", ".join(hits[:5]) + (" …" if len(hits) > 5 else "")
        reasons.append(f"affected artifacts changed since {commit[:12]}: {shown}")
    if record["check_definition_hash"] != check_definition_hash(check):
        reasons.append(
            "check definition changed since verification "
            f"(recorded version {record['check_version']}, current {check['version']})"
        )
    return reasons


def is_stale(record: dict[str, Any], check: dict[str, Any], project: Project) -> bool:
    return bool(staleness_reasons(record, check, project))
