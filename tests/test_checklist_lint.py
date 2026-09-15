"""Checklist integrity linter — every check must be enforceable.

Guarantees (Phase 2):
- unique IDs; ID category segment matches `category`
- category exists in SECURITY-CATEGORIES.yaml
- severity exists in SEVERITY.yaml
- every automated step names a registered adapter
- every required_evidence type is producible by procedure steps / analysis inputs
- affected_artifacts is non-trivial (not empty, not only '.')
- non-PROC checks have at least one reference
- manual/critical consistency with human_review_required where demanded
- depends_on IDs exist
"""

from __future__ import annotations

import re
from collections import Counter
from pathlib import Path

import pytest
import yaml

from sfsec import framework
from sfsec.adapters import get_adapter

ROOT = framework.FRAMEWORK_ROOT
CHECKLIST = ROOT / "specification" / "SECURITY-CHECKLIST.yaml"
CATEGORIES = ROOT / "specification" / "SECURITY-CATEGORIES.yaml"
SEVERITY = ROOT / "specification" / "SEVERITY.yaml"

# What each adapter can emit (must stay in sync with adapter implementations).
ADAPTER_EVIDENCE: dict[str, set[str]] = {
    "project_artifact": {
        "config_inspection",
        "invariant_definition",
        "threat_model_artifact",
    },
    "source_capture": {"source_reference"},
    "traceability": {"config_inspection"},
    "forge_build": {"command_output"},
    "forge_test": {
        "test_execution",
        "fuzz_execution",
        "invariant_execution",
        "exploit_test",
        "command_output",
    },
    "slither": {"static_analysis_output"},
}

STEP_EVIDENCE = {
    "agent_analysis": {"reasoning_note"},
    "human_review": {"human_review_note"},
}

ID_RE = re.compile(r"^SEC-([A-Z]+)-(\d{3})$")


@pytest.fixture(scope="module")
def checklist():
    data = yaml.safe_load(CHECKLIST.read_text())
    assert data["schema_version"]
    return data["checks"]


@pytest.fixture(scope="module")
def categories():
    data = yaml.safe_load(CATEGORIES.read_text())
    return set(data["categories"].keys())


@pytest.fixture(scope="module")
def severities():
    data = yaml.safe_load(SEVERITY.read_text())
    return set(data["levels"].keys())


def _producible(check: dict) -> set[str]:
    out: set[str] = set()
    for step in check["procedure"]:
        st = step["type"]
        if st in STEP_EVIDENCE:
            out |= STEP_EVIDENCE[st]
        elif st == "automated":
            adapter = step["adapter"]
            args = step.get("adapter_args") or {}
            # forge_test may override evidence type
            if adapter == "forge_test" and "evidence_type" in args:
                out.add(args["evidence_type"])
            out |= ADAPTER_EVIDENCE.get(adapter, set())
            # project_artifact evidence depends on artifact arg
            if adapter == "project_artifact":
                art = args.get("artifact")
                if art == "invariants":
                    out.add("invariant_definition")
                elif art == "threat-model":
                    out.update({"config_inspection", "threat_model_artifact"})
                else:
                    out.add("config_inspection")
    return out


def test_unique_ids(checklist):
    ids = [c["id"] for c in checklist]
    dupes = [i for i, n in Counter(ids).items() if n > 1]
    assert not dupes, f"duplicate check IDs: {dupes}"


def test_id_category_and_registry(checklist, categories, severities):
    for c in checklist:
        m = ID_RE.match(c["id"])
        assert m, f"bad id format: {c['id']}"
        cat_from_id = m.group(1)
        assert c["category"] == cat_from_id, f"{c['id']} category mismatch"
        assert c["category"] in categories, f"{c['id']} unknown category"
        assert c["severity"] in severities, f"{c['id']} unknown severity"


def test_adapters_registered(checklist):
    for c in checklist:
        for step in c["procedure"]:
            if step["type"] == "automated":
                adapter = step.get("adapter")
                assert adapter, f"{c['id']} automated step missing adapter"
                # raises KeyError if unknown
                get_adapter(adapter)


def test_evidence_producible(checklist):
    for c in checklist:
        need = set(c["required_evidence"])
        can = _producible(c)
        missing = need - can
        assert not missing, (
            f"{c['id']} requires {sorted(missing)} but procedure cannot produce them "
            f"(producible={sorted(can)})"
        )


def test_affected_artifacts_nontrivial(checklist):
    for c in checklist:
        arts = c["affected_artifacts"]
        assert arts, f"{c['id']} empty affected_artifacts"
        assert not all(a in (".", "./", "*") for a in arts), f"{c['id']} trivial artifacts"


def test_references_for_non_proc(checklist):
    for c in checklist:
        if c["category"] == "PROC":
            continue
        if c.get("status") == "deprecated":
            continue
        refs = c.get("references") or []
        assert refs, f"{c['id']} (non-PROC) must have references"


def test_manual_critical_human_review(checklist):
    for c in checklist:
        if c["verification"] == "manual" and c["severity"] in ("critical", "high"):
            assert c.get("human_review_required") is True, (
                f"{c['id']} manual+{c['severity']} must set human_review_required"
            )
        if c.get("human_review_required"):
            assert "human_review_note" in c["required_evidence"], (
                f"{c['id']} human_review_required but missing human_review_note evidence"
            )


def test_depends_on_exist(checklist):
    ids = {c["id"] for c in checklist}
    for c in checklist:
        for dep in c.get("depends_on") or []:
            assert dep in ids, f"{c['id']} depends_on unknown {dep}"


def test_minimum_knowledge_base_size(checklist):
    active = [c for c in checklist if c.get("status", "active") == "active"]
    assert len(active) >= 120, f"expected >=120 active checks, got {len(active)}"


def test_schema_validates(checklist):
    import jsonschema

    schema = framework.load_schema("checklist")
    jsonschema.validate({"schema_version": "1.0", "checks": checklist}, schema)
