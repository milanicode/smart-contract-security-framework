"""Glob matching for affected_artifacts / applicability patterns.

Python 3.12's PurePath.match does not implement `**` correctly, so patterns are
translated to regexes with the conventional semantics:

- ``**`` matches any number of path segments (including none, including ``/``)
- ``*``  matches within a single segment (no ``/``)
- ``?``  matches a single non-``/`` character

Patterns are matched against paths relative to the project root, using ``/``
separators, anchored at both ends.
"""

import re
from functools import lru_cache


@lru_cache(maxsize=4096)
def _compile(pattern: str) -> re.Pattern[str]:
    out: list[str] = []
    i = 0
    while i < len(pattern):
        c = pattern[i]
        if c == "*":
            if pattern[i : i + 3] == "**/":
                out.append("(?:[^/]+/)*")
                i += 3
                continue
            if pattern[i : i + 2] == "**":
                out.append(".*")
                i += 2
                continue
            out.append("[^/]*")
            i += 1
        elif c == "?":
            out.append("[^/]")
            i += 1
        else:
            out.append(re.escape(c))
            i += 1
    return re.compile("^" + "".join(out) + "$")


def glob_match(pattern: str, relpath: str) -> bool:
    return bool(_compile(pattern).match(relpath))


def any_glob_match(patterns: list[str], relpath: str) -> bool:
    return any(glob_match(p, relpath) for p in patterns)
