"""project_artifact adapter: validates required project security artifacts.

YAML artifacts (threat-model, invariants) are schema-validated; markdown
artifacts (assumptions, trust-model, test-plan) must exist, be non-trivial, and
contain no unresolved template placeholders. Evidence records the file's
content hash, so later edits are detectable.
"""

import json
from typing import Any

import jsonschema
import yaml

from sfsec import framework
from sfsec.adapters import AdapterResult, RunContext
from sfsec.adapters._exec import now_iso
from sfsec.canonical import hash_file

_SCHEMA_BY_ARTIFACT = {"threat-model": "threat-model", "invariants": "invariants"}
_EVIDENCE_TYPE = {
    "threat-model": "config_inspection",
    "invariants": "invariant_definition",
    "assumptions": "config_inspection",
    "trust-model": "config_inspection",
    "test-plan": "config_inspection",
}
_PLACEHOLDER = "TODO(sfsec)"


def project_artifact(ctx: RunContext, args: dict[str, Any]) -> AdapterResult:
    artifact = args["artifact"]
    path = ctx.project.artifact_path(artifact)
    problems: list[str] = []
    validation: dict[str, Any] = {"artifact": artifact, "path": str(path), "checked_at": now_iso()}

    if not path.exists():
        problems.append(f"{path} does not exist")
    else:
        text = path.read_text()
        if _PLACEHOLDER in text:
            problems.append(f"{path.name} still contains unresolved {_PLACEHOLDER} placeholders")
        if artifact in _SCHEMA_BY_ARTIFACT:
            try:
                data = yaml.safe_load(text)
                jsonschema.validate(data, framework.load_schema(_SCHEMA_BY_ARTIFACT[artifact]))
                if artifact == "invariants" and not data.get("invariants"):
                    problems.append("invariants.yaml contains zero invariants")
            except yaml.YAMLError as e:
                problems.append(f"YAML parse error: {e}")
            except jsonschema.ValidationError as e:
                problems.append(f"schema violation at /{'/'.join(map(str, e.path))}: {e.message}")
        elif len(text.strip()) < 80:
            problems.append(f"{path.name} exists but is effectively empty")

    validation["problems"] = problems
    validation["valid"] = not problems
    saved = ctx.save_artifact(f"{artifact}-validation.json", json.dumps(validation, indent=2))

    outcome = "OK" if not problems else "; ".join(problems)
    evidence = {
        "type": _EVIDENCE_TYPE[artifact],
        "class": "deterministic",
        "summary": f"Validated {artifact} artifact: {outcome}",
        "command": f"sfsec internal: validate {artifact} against schema",
        "exit_code": 0 if not problems else 1,
        "tool": {"name": "sfsec", "version": framework.framework_version()},
        "artifacts": [saved],
    }
    if path.exists():
        evidence["source_refs"] = [
            {"path": ctx.project.relpath(path), "lines": None, "sha256": hash_file(path)}
        ]
    return AdapterResult(
        ok=not problems,
        summary=validation["problems"] and "; ".join(problems) or f"{artifact} valid",
        evidence=[evidence],
        finding_summaries=problems,
    )


def source_capture(ctx: RunContext, args: dict[str, Any]) -> AdapterResult:
    """Deterministically capture the source files an analysis speaks about, with
    their content hashes at the current commit. Produces `source_reference`
    evidence that binds a review to exact bytes — stronger than a narrative
    file:line citation, and the type several hybrid checks require. Fails if no
    file matches (you cannot reference sources that do not exist)."""
    globs = args.get("globs") or ["src/**/*.sol"]
    matches = sorted(ctx.project.files_matching(globs))
    source_refs = []
    for rel in matches:
        p = ctx.project.root / rel
        source_refs.append({"path": rel, "lines": None, "sha256": hash_file(p)})
    manifest = ctx.save_artifact(
        "source-manifest.json",
        json.dumps({"checked_at": now_iso(), "globs": globs, "files": source_refs}, indent=2),
    )
    evidence = {
        "type": "source_reference",
        "class": "deterministic",
        "summary": f"Captured {len(source_refs)} source file(s) matching {globs}",
        "command": f"sfsec internal: source capture {globs}",
        "exit_code": 0 if source_refs else 1,
        "tool": {"name": "sfsec", "version": framework.framework_version()},
        "artifacts": [manifest],
        "source_refs": source_refs,
    }
    return AdapterResult(
        ok=bool(source_refs),
        summary=evidence["summary"],
        evidence=[evidence],
        finding_summaries=[] if source_refs else [f"no source files matched {globs}"],
    )
