"""Framework root resolution: schemas, VERSION, canonical checklist.

The framework repository is the installation source; target projects reference
it through the tooling. Everything loaded here is the canonical, versioned
truth that project-local state is validated against.
"""

import functools
import json
from pathlib import Path
from typing import Any

import yaml

FRAMEWORK_ROOT = Path(__file__).resolve().parents[2]

SCHEMA_DIR = FRAMEWORK_ROOT / "schemas"
SPEC_DIR = FRAMEWORK_ROOT / "specification"
TEMPLATE_DIR = FRAMEWORK_ROOT / "templates"
CURSOR_RULES_DIR = FRAMEWORK_ROOT / "cursor" / "rules"

SEVERITY_RANK = {"critical": 4, "high": 3, "medium": 2, "low": 1, "informational": 0}


@functools.cache
def framework_version() -> str:
    return (FRAMEWORK_ROOT / "VERSION").read_text().strip()


@functools.cache
def load_schema(name: str) -> dict[str, Any]:
    """Load a JSON Schema by base name, e.g. 'ledger' -> schemas/ledger.schema.json."""
    path = SCHEMA_DIR / f"{name}.schema.json"
    return json.loads(path.read_text())


def load_yaml(path: Path) -> Any:
    with open(path) as f:
        return yaml.safe_load(f)


@functools.cache
def framework_checklist_path() -> Path:
    return SPEC_DIR / "SECURITY-CHECKLIST.yaml"


def severity_at_least(severity: str, threshold: str) -> bool:
    return SEVERITY_RANK[severity] >= SEVERITY_RANK[threshold]
