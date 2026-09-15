"""Git interrogation. Evidence is bound to commits; this module is the only
place the framework talks to git, always via subprocess against the project
root (never a global state)."""

import subprocess
from pathlib import Path


class GitError(RuntimeError):
    pass


def _git(root: Path, *args: str) -> str:
    proc = subprocess.run(
        ["git", "-C", str(root), *args],
        capture_output=True,
        text=True,
    )
    if proc.returncode != 0:
        raise GitError(f"git {' '.join(args)} failed: {proc.stderr.strip()}")
    return proc.stdout


def head_commit(root: Path) -> str:
    return _git(root, "rev-parse", "HEAD").strip()


def branch(root: Path) -> str | None:
    out = _git(root, "rev-parse", "--abbrev-ref", "HEAD").strip()
    return None if out == "HEAD" else out


def remote_url(root: Path) -> str | None:
    try:
        return _git(root, "remote", "get-url", "origin").strip()
    except GitError:
        return None


# Paths that are framework- or tool-generated: they change as a NORMAL part of
# running verification (ledger, evidence) or building (forge out/cache), so they
# must never make the source tree count as "dirty" nor drive staleness.
GENERATED_PREFIXES = (
    ".security/ledger/",
    ".security/evidence/",
    "out/",
    "cache/",
    "broadcast/",
    ".sfsec-framework/",
)


def is_generated(path: str) -> bool:
    return any(path.startswith(p) for p in GENERATED_PREFIXES)


def is_dirty(root: Path) -> bool:
    """Raw working-tree dirtiness (used for informational display)."""
    return bool(_git(root, "status", "--porcelain").strip())


def source_tree_dirty(root: Path) -> bool:
    """Dirtiness that matters for evidence: excludes framework/build outputs.
    Evidence must be recorded against a clean SOURCE tree, but the act of
    recording evidence necessarily writes the ledger — which does not count."""
    return any(not is_generated(p) for p in working_tree_changes(root))


def commit_exists(root: Path, sha: str) -> bool:
    try:
        _git(root, "cat-file", "-e", f"{sha}^{{commit}}")
        return True
    except GitError:
        return False


def working_tree_changes(root: Path) -> set[str]:
    """Files modified/added/deleted/untracked in the working tree vs HEAD."""
    changed: set[str] = set()
    for line in _git(root, "status", "--porcelain").splitlines():
        if not line.strip():
            continue
        path = line[3:].strip()
        if " -> " in path:  # renames
            old, new = path.split(" -> ", 1)
            changed.add(old.strip('"'))
            changed.add(new.strip('"'))
        else:
            changed.add(path.strip('"'))
    return changed


def changed_files_since(root: Path, since_commit: str) -> set[str]:
    """All paths that differ between `since_commit` and the CURRENT WORKING TREE.

    Committed changes (diff since_commit..HEAD) plus uncommitted/untracked
    changes. This is what staleness is computed from: evidence recorded at
    `since_commit` cannot vouch for any of these paths.
    """
    changed: set[str] = set()
    diff = _git(root, "diff", "--name-only", since_commit, "HEAD")
    changed.update(p.strip() for p in diff.splitlines() if p.strip())
    changed.update(working_tree_changes(root))
    return changed
