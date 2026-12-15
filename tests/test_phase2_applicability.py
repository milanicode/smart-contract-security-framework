"""Phase 2: new feature flags drive applicability for knowledge-base checks."""

from sfsec.checklist import is_applicable, load_checks
from sfsec.project import Project


def test_phase2_feature_flags_make_new_categories_applicable(temp_project):
    project = Project(temp_project)
    checks = load_checks(project)

    # Enabled on flawed-vault fixture for spot-checking Phase 2 categories
    assert project.features.get("has_complex_business_logic") is True
    assert project.features.get("integrates_arbitrary_tokens") is True
    assert project.features.get("uses_erc4626") is True
    assert project.features.get("supports_eip7702_callers") is True

    assert is_applicable(checks["SEC-LOGIC-001"], project)
    assert is_applicable(checks["SEC-TOKEN-001"], project)
    assert is_applicable(checks["SEC-MATH-003"], project)
    assert is_applicable(checks["SEC-DELEG-001"], project)

    # Disabled → NOT applicable
    assert not is_applicable(checks["SEC-AI-001"], project)
    assert not is_applicable(checks["SEC-GOV-001"], project)
    assert not is_applicable(checks["SEC-FLASH-001"], project)


def test_coverage_map_lists_all_top10(temp_project):
    import yaml

    from sfsec import framework

    cov_path = framework.FRAMEWORK_ROOT / "specification" / "COVERAGE-MAP.yaml"
    cov = yaml.safe_load(cov_path.read_text())
    ids = {e["id"] for e in cov["owasp_sc_top10_2026"]}
    assert ids == {f"SC0{i}:2026" for i in range(1, 10)} | {"SC10:2026"}
    assert cov["out_of_scope_or_partial"]
    checks = load_checks(Project(temp_project))
    for entry in cov["owasp_sc_top10_2026"]:
        for cid in entry["check_ids"]:
            assert cid in checks, f"coverage map references missing check {cid}"
