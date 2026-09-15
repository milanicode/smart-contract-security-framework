"""security-init: install the framework into a target project.

Creates .security/ with config + artifact skeletons, installs Cursor rules and
AGENTS.md. Idempotent: never overwrites existing files.
"""

import shutil
from pathlib import Path

from sfsec import framework

SKELETON_FILES = {
    ".security/threat-model.yaml": "threat-model.yaml",
    ".security/invariants.yaml": "invariants.yaml",
    ".security/ASSUMPTIONS.md": "ASSUMPTIONS.md",
    ".security/TRUST-MODEL.md": "TRUST-MODEL.md",
    ".security/TEST-PLAN.md": "TEST-PLAN.md",
    ".security/THREAT-MODEL.md": "THREAT-MODEL.md",
    ".security/SECURITY-REQUIREMENTS.md": "SECURITY-REQUIREMENTS.md",
    ".security/INVARIANTS.md": "INVARIANTS.md",
}

CONFIG_TEMPLATE = """\
# Project security configuration — validated against schemas/config.schema.json.
# Every relaxation of enforcement lives HERE, explicitly, and nowhere else.
config_version: "1.0"
framework_version: "{framework_version}"

project:
  name: "{name}"
  description: "TODO(sfsec): one-line description"
  contracts_root: src

# Feature flags drive check applicability. Setting these dishonestly is itself
# a detectable finding. Review after any architectural change.
features:
  handles_ether: false
  handles_erc20: false
  handles_erc721: false
  handles_erc1155: false
  handles_erc777: false
  uses_oracle: false
  is_upgradeable: false
  uses_proxy: false
  has_access_control: false
  has_economic_mechanism: false
  has_complex_business_logic: false
  uses_external_calls: false
  uses_flashloans: false
  uses_signatures: false
  uses_permit: false
  uses_governance: false
  has_timelock: false
  integrates_arbitrary_tokens: false
  uses_erc4626: false
  accepts_arbitrary_calldata: false
  has_agent_integration: false
  supports_eip7702_callers: false

policy:
  fail_on: medium
  allow_blocked_below: none
  allow_dirty_evidence: false
  required_artifacts: [threat-model, invariants]
  min_traceability_severity: high
"""


def init_project(target: Path, name: str | None = None) -> list[str]:
    created: list[str] = []
    target = target.resolve()
    security_dir = target / ".security"
    (security_dir / "ledger").mkdir(parents=True, exist_ok=True)
    (security_dir / "evidence").mkdir(parents=True, exist_ok=True)

    config_path = security_dir / "config.yaml"
    if not config_path.exists():
        config_path.write_text(
            CONFIG_TEMPLATE.format(
                framework_version=framework.framework_version(),
                name=name or target.name,
            )
        )
        created.append(str(config_path))

    for rel, template_name in SKELETON_FILES.items():
        dest = target / rel
        src = framework.TEMPLATE_DIR / template_name
        if not dest.exists() and src.exists():
            dest.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(src, dest)
            created.append(str(dest))

    rules_dst = target / ".cursor" / "rules"
    rules_dst.mkdir(parents=True, exist_ok=True)
    for rule in sorted(framework.CURSOR_RULES_DIR.glob("*.mdc")):
        dest = rules_dst / rule.name
        if not dest.exists():
            shutil.copyfile(rule, dest)
            created.append(str(dest))

    agents_src = framework.FRAMEWORK_ROOT / "AGENTS.md"
    agents_dst = target / "AGENTS.md"
    if not agents_dst.exists() and agents_src.exists():
        shutil.copyfile(agents_src, agents_dst)
        created.append(str(agents_dst))

    gitignore = security_dir / ".gitignore"
    if not gitignore.exists():
        # Evidence artifacts and the ledger are committed by design: they are
        # the verifiable record. Nothing under .security is ignored.
        gitignore.write_text("# .security contents are committed by design.\n")
        created.append(str(gitignore))
    return created
