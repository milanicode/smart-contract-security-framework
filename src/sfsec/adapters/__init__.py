"""Adapter registry: deterministic executors for automated procedure steps.

Adapters are the only source of deterministic evidence. Contract:

- An adapter either runs its tool and returns evidence, or reports itself
  unavailable (-> BLOCKED). It never silently succeeds.
- Every run records the exact command, exit code, tool version, and hashed
  output artifacts, so a third party can replay and compare.
- ``ok`` is the adapter's acceptance evaluation for the step — necessary but
  not sufficient for PASS (the runner also enforces required_evidence,
  analysis/review requirements, and dependencies).
"""

from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Protocol

from sfsec.project import Project


@dataclass
class AdapterResult:
    ok: bool
    summary: str
    evidence: list[dict[str, Any]] = field(default_factory=list)
    blocked_reason: str | None = None  # reason_code when tool unavailable
    blocked_detail: str | None = None
    finding_summaries: list[str] = field(default_factory=list)

    @classmethod
    def blocked(cls, reason_code: str, detail: str) -> "AdapterResult":
        return cls(ok=False, summary=detail, blocked_reason=reason_code, blocked_detail=detail)


@dataclass
class RunContext:
    """Where a run may persist evidence artifacts (.security/evidence/<record_id>/)."""

    project: Project
    record_id: str

    @property
    def evidence_dir(self) -> Path:
        d = self.project.evidence_dir / self.record_id
        d.mkdir(parents=True, exist_ok=True)
        return d

    def save_artifact(self, name: str, content: str | bytes) -> dict[str, str]:
        from sfsec.canonical import hash_file

        path = self.evidence_dir / name
        mode = "wb" if isinstance(content, bytes) else "w"
        with open(path, mode) as f:
            f.write(content)
        return {"path": self.project.relpath(path), "sha256": hash_file(path)}


class Adapter(Protocol):
    def __call__(self, ctx: RunContext, args: dict[str, Any]) -> AdapterResult: ...


def get_adapter(adapter_id: str) -> "Adapter":
    from sfsec.adapters import artifact, foundry, slither, traceability

    registry: dict[str, Adapter] = {
        "project_artifact": artifact.project_artifact,
        "source_capture": artifact.source_capture,
        "traceability": traceability.traceability,
        "forge_build": foundry.forge_build,
        "forge_test": foundry.forge_test,
        "slither": slither.slither_run,
    }
    if adapter_id not in registry:
        raise KeyError(
            f"Unknown adapter '{adapter_id}'. Registered: {', '.join(sorted(registry))}"
        )
    return registry[adapter_id]
