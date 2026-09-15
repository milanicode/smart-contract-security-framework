"""Checklist loading, validation, applicability evaluation.

The checklist defines WHAT to verify. Checks are merged from the framework's
canonical SECURITY-CHECKLIST.yaml plus optional project-local extension files
(config: extra_checklists), all validated against checklist.schema.json.
"""

from typing import Any

import jsonschema

from sfsec.canonical import hash_obj
from sfsec.framework import framework_checklist_path, load_schema, load_yaml
from sfsec.project import Project


class ChecklistError(RuntimeError):
    pass


def load_checks(project: Project) -> dict[str, dict[str, Any]]:
    """Merged, schema-validated checks keyed by ID. Duplicate IDs are an error."""
    schema = load_schema("checklist")
    sources = [framework_checklist_path()] + [
        project.root / extra for extra in project.config.get("extra_checklists", [])
    ]
    checks: dict[str, dict[str, Any]] = {}
    for src in sources:
        data = load_yaml(src)
        try:
            jsonschema.validate(data, schema)
        except jsonschema.ValidationError as e:
            raise ChecklistError(f"{src}: checklist schema violation: {e.message}") from e
        for check in data["checks"]:
            if check["id"] in checks:
                raise ChecklistError(f"Duplicate check id {check['id']} (in {src})")
            checks[check["id"]] = check
    return checks


def checklist_schema_version(project: Project) -> str:
    return str(load_yaml(framework_checklist_path())["schema_version"])


def check_definition_hash(check: dict[str, Any]) -> str:
    """Stable hash of the check definition; stored in ledger records so results
    claimed against an outdated procedure are detectable."""
    return hash_obj(check)


def is_applicable(check: dict[str, Any], project: Project) -> bool:
    """Deterministic applicability:

    - always: true            -> applicable
    - requires_features       -> ALL flags must be true in project config
    - file_globs              -> at least one project file must match
    - neither predicate given -> applicable (conservative default)
    """
    app = check.get("applicability", {})
    if app.get("always"):
        return True
    features = app.get("requires_features", [])
    if features and not all(project.features.get(f, False) for f in features):
        return False
    globs = app.get("file_globs", [])
    return not (globs and not project.files_matching(globs))


def explicit_na_contradicts(check: dict[str, Any], project: Project) -> str | None:
    """Explicit NOT_APPLICABLE is a contradiction when the predicates
    affirmatively say the check applies. Returns the contradiction reason or
    None if an explicit N/A is admissible (glob-only applicability where a
    human judgment call is plausible)."""
    app = check.get("applicability", {})
    if app.get("always"):
        return "check declares applicability.always=true; it can never be NOT_APPLICABLE"
    features = app.get("requires_features", [])
    if features and all(project.features.get(f, False) for f in features):
        return (
            "project config declares features "
            + ", ".join(f"{f}=true" for f in features)
            + "; NOT_APPLICABLE contradicts the declared feature set"
        )
    return None
