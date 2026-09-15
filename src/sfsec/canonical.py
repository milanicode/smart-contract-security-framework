"""Canonical JSON serialization and hashing.

Every hash in the framework (record hashes, check-definition hashes, artifact
hashes) is sha256. Structured data is hashed over its canonical JSON form:
sorted keys, compact separators, UTF-8. This makes hashes reproducible across
implementations and languages.
"""

import hashlib
import json
from pathlib import Path
from typing import Any


def canonical_json(obj: Any) -> str:
    return json.dumps(obj, sort_keys=True, separators=(",", ":"), ensure_ascii=False)


def sha256_hex(data: bytes | str) -> str:
    if isinstance(data, str):
        data = data.encode("utf-8")
    return hashlib.sha256(data).hexdigest()


def hash_obj(obj: Any) -> str:
    """sha256 over canonical JSON, prefixed for self-description."""
    return "sha256:" + sha256_hex(canonical_json(obj))


def hash_file(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()
