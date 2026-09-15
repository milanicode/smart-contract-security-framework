"""Current-state resolution: the single source of truth used by status, report
and gate. State is always DERIVED from (checklist x ledger x repository); it is
never read from a cached file, so nothing can pin an outdated status."""

from dataclasses import dataclass, field
from typing import Any

from sfsec.checklist import is_applicable, load_checks
from sfsec.ledger import Ledger
from sfsec.project import Project
from sfsec.staleness import staleness_reasons


@dataclass
class CheckState:
    check: dict[str, Any]
    applicable: bool
    record: dict[str, Any] | None
    status: str  # effective status after staleness decay
    recorded_status: str | None
    stale: bool
    stale_reasons: list[str] = field(default_factory=list)

    @property
    def check_id(self) -> str:
        return self.check["id"]


def resolve_states(project: Project) -> dict[str, CheckState]:
    checks = load_checks(project)
    latest = Ledger(project).latest_by_check()
    states: dict[str, CheckState] = {}
    for check_id, check in checks.items():
        if check.get("status") == "deprecated":
            continue
        applicable = is_applicable(check, project)
        record = latest.get(check_id)
        if not applicable:
            states[check_id] = CheckState(
                check=check, applicable=False, record=record,
                status="NOT_APPLICABLE", recorded_status=None, stale=False,
            )
            continue
        if record is None:
            states[check_id] = CheckState(
                check=check, applicable=True, record=None,
                status="UNVERIFIED", recorded_status=None, stale=False,
            )
            continue
        reasons = staleness_reasons(record, check, project)
        stale = bool(reasons)
        recorded = record["status"]
        # Stale evidence cannot vouch for anything: PASS/FAIL/N-A decay to
        # UNVERIFIED. (A stale FAIL decaying is safe: UNVERIFIED also gates.)
        effective = "UNVERIFIED" if stale else recorded
        states[check_id] = CheckState(
            check=check, applicable=True, record=record, status=effective,
            recorded_status=recorded, stale=stale, stale_reasons=reasons,
        )
    return states
