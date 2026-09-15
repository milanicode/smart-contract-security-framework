"""Target-project handle: locates .security/, loads and validates config."""

from pathlib import Path
from typing import Any

import jsonschema

from sfsec.framework import load_schema, load_yaml


class ProjectError(RuntimeError):
    pass


DEFAULT_PATHS = {
    "ledger": ".security/ledger/records.jsonl",
    "evidence_dir": ".security/evidence",
    "threat_model": ".security/threat-model.yaml",
    "invariants": ".security/invariants.yaml",
}

ARTIFACT_PATHS = {
    "threat-model": "threat_model",
    "invariants": "invariants",
    "assumptions": ".security/ASSUMPTIONS.md",
    "trust-model": ".security/TRUST-MODEL.md",
    "test-plan": ".security/TEST-PLAN.md",
}


class Project:
    def __init__(self, root: Path):
        self.root = root.resolve()
        self.config_path = self.root / ".security" / "config.yaml"
        if not self.config_path.exists():
            raise ProjectError(
                f"No .security/config.yaml under {self.root}. Run security-init first."
            )
        self.config: dict[str, Any] = load_yaml(self.config_path)
        jsonschema.validate(self.config, load_schema("config"))

    @classmethod
    def find(cls, start: Path | None = None) -> "Project":
        cur = (start or Path.cwd()).resolve()
        for candidate in [cur, *cur.parents]:
            if (candidate / ".security" / "config.yaml").exists():
                return cls(candidate)
        raise ProjectError(
            f"No .security/config.yaml found from {cur} upward. Run security-init first."
        )

    # -- accessors -----------------------------------------------------------
    @property
    def features(self) -> dict[str, bool]:
        return self.config.get("features", {})

    @property
    def policy(self) -> dict[str, Any]:
        return self.config["policy"]

    def path(self, key: str) -> Path:
        rel = self.config.get("paths", {}).get(key, DEFAULT_PATHS[key])
        return self.root / rel

    def artifact_path(self, artifact: str) -> Path:
        mapping = ARTIFACT_PATHS[artifact]
        if mapping in DEFAULT_PATHS:
            return self.path(mapping)
        return self.root / mapping

    @property
    def ledger_path(self) -> Path:
        return self.path("ledger")

    @property
    def evidence_dir(self) -> Path:
        return self.path("evidence_dir")

    def relpath(self, path: Path) -> str:
        return str(path.resolve().relative_to(self.root))

    def files_matching(self, patterns: list[str]) -> list[str]:
        """Tracked-tree files (by walking, excluding .git and .security/evidence)
        that match any pattern."""
        from sfsec.globmatch import any_glob_match

        matches: list[str] = []
        for p in self.root.rglob("*"):
            if not p.is_file():
                continue
            rel = str(p.relative_to(self.root))
            if rel.startswith(".git/") or rel.startswith(".security/evidence/"):
                continue
            if any_glob_match(patterns, rel):
                matches.append(rel)
        return matches
