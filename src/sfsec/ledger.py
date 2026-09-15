"""Append-only, hash-chained evidence ledger.

- One JSON object per line in .security/ledger/records.jsonl.
- Records are immutable; corrections are new records.
- record_hash = sha256(canonical JSON of record minus record_hash), which
  includes prev_record_hash -> tamper-evident chain.
- The chain is unsigned in v0.x; independent CI re-execution is the primary
  defense against a locally rewritten chain (see docs/ARCHITECTURE.md).
"""

import json
import uuid
from pathlib import Path
from typing import Any

import jsonschema

from sfsec.canonical import canonical_json, sha256_hex
from sfsec.framework import load_schema
from sfsec.project import Project

GENESIS = "sha256:GENESIS"


class LedgerError(RuntimeError):
    pass


def compute_record_hash(record: dict[str, Any]) -> str:
    body = {k: v for k, v in record.items() if k != "record_hash"}
    return "sha256:" + sha256_hex(canonical_json(body))


class Ledger:
    def __init__(self, project: Project):
        self.project = project
        self.path: Path = project.ledger_path

    # -- reading -------------------------------------------------------------
    def read_records(self) -> list[dict[str, Any]]:
        if not self.path.exists():
            return []
        records = []
        for lineno, line in enumerate(self.path.read_text().splitlines(), start=1):
            if not line.strip():
                continue
            try:
                records.append(json.loads(line))
            except json.JSONDecodeError as e:
                raise LedgerError(f"{self.path}:{lineno}: invalid JSON: {e}") from e
        return records

    def latest_by_check(self) -> dict[str, dict[str, Any]]:
        latest: dict[str, dict[str, Any]] = {}
        for rec in self.read_records():
            latest[rec["check_id"]] = rec  # later lines supersede earlier ones
        return latest

    def next_finding_id(self) -> str:
        max_n = 0
        for rec in self.read_records():
            for fid in rec.get("findings") or []:
                max_n = max(max_n, int(fid.split("-")[1]))
        return f"FND-{max_n + 1:03d}"

    # -- writing -------------------------------------------------------------
    def reserve_record_id(self) -> tuple[int, str]:
        seq = len(self.read_records()) + 1
        return seq, f"r-{seq:06d}-{uuid.uuid4().hex[:8]}"

    def append(self, record: dict[str, Any]) -> dict[str, Any]:
        """Finalize (chain + hash + validate) and persist a record."""
        records = self.read_records()
        expected_seq = len(records) + 1
        if record["sequence"] != expected_seq:
            raise LedgerError(
                f"sequence conflict: record says {record['sequence']}, ledger expects "
                f"{expected_seq} (concurrent write?)"
            )
        record["prev_record_hash"] = records[-1]["record_hash"] if records else GENESIS
        record["record_hash"] = compute_record_hash(record)
        jsonschema.validate(record, load_schema("ledger"))
        self.path.parent.mkdir(parents=True, exist_ok=True)
        with open(self.path, "a") as f:
            f.write(canonical_json(record) + "\n")
        return record

    # -- integrity -----------------------------------------------------------
    def verify(self) -> list[str]:
        """Full integrity validation. Returns a list of human-readable errors
        (empty = intact). Checks: JSON parse, schema validity, sequence
        monotonicity, hash chain continuity, per-record hash correctness."""
        errors: list[str] = []
        schema = load_schema("ledger")
        try:
            records = self.read_records()
        except LedgerError as e:
            return [str(e)]
        prev_hash = GENESIS
        for i, rec in enumerate(records, start=1):
            rid = rec.get("record_id", f"line {i}")
            try:
                jsonschema.validate(rec, schema)
            except jsonschema.ValidationError as e:
                errors.append(f"{rid}: schema violation: {e.message}")
                continue
            if rec["sequence"] != i:
                errors.append(f"{rid}: sequence {rec['sequence']} != position {i}")
            if rec["prev_record_hash"] != prev_hash:
                errors.append(f"{rid}: hash chain broken (prev_record_hash mismatch)")
            recomputed = compute_record_hash(rec)
            if rec["record_hash"] != recomputed:
                errors.append(f"{rid}: record_hash does not match record content")
            prev_hash = rec["record_hash"]
        return errors
