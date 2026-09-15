"""CLI: the command surface AI agents and humans orchestrate.

Commands (also exposed as standalone entry points):

  sfsec init          — install framework into a project
  sfsec status        — current derived state of every check
  sfsec check         — run one/--all/--affected checks, writing ledger records
  sfsec diff          — change-impact analysis
  sfsec report        — generate report (JSON/Markdown) from the ledger
  sfsec final         — the deterministic final gate (exit code is the verdict)
"""

import json
import sys
from pathlib import Path

import click
from rich.console import Console
from rich.table import Table

from sfsec import framework
from sfsec.checklist import is_applicable, load_checks
from sfsec.diffimpact import affected_check_ids, impacts_since, stale_details
from sfsec.gate import run_gate
from sfsec.initcmd import init_project
from sfsec.project import Project
from sfsec.report import build_report, render_markdown
from sfsec.runner import AnalysisInput, ReviewInput, RunnerError, run_check
from sfsec.state import resolve_states

console = Console()

STATUS_STYLE = {
    "PASS": "green",
    "FAIL": "red",
    "BLOCKED": "yellow",
    "UNVERIFIED": "magenta",
    "NOT_APPLICABLE": "dim",
}


def _project(path: str | None) -> Project:
    return Project.find(Path(path) if path else None)


@click.group()
@click.version_option(framework.framework_version(), prog_name="sfsec")
def main() -> None:
    """Smart Contract Security Verification Framework tooling."""


# --------------------------------------------------------------------- init --
@main.command("init")
@click.option("--project", "project_path", default=".", help="Target project directory.")
@click.option("--name", default=None, help="Project name (defaults to directory name).")
def init_cmd(project_path: str, name: str | None) -> None:
    """Install the framework into a target project (idempotent)."""
    created = init_project(Path(project_path), name)
    for path in created:
        click.echo(f"created  {path}")
    if not created:
        click.echo("nothing to do (already initialized)")
    click.echo(
        "\nNext: edit .security/config.yaml (features + policy), complete the "
        "threat model, then run `sfsec status`."
    )


# ------------------------------------------------------------------- status --
@main.command("status")
@click.option("--project", "project_path", default=None)
@click.option("--json", "as_json", is_flag=True, help="Machine-readable output.")
def status_cmd(project_path: str | None, as_json: bool) -> None:
    """Show the derived state of every check. Exit 0 iff the gate would pass."""
    project = _project(project_path)
    states = resolve_states(project)
    if as_json:
        out = {
            cid: {
                "status": s.status,
                "recorded_status": s.recorded_status,
                "applicable": s.applicable,
                "stale": s.stale,
                "stale_reasons": s.stale_reasons,
                "severity": s.check["severity"],
            }
            for cid, s in sorted(states.items())
        }
        click.echo(json.dumps(out, indent=2))
    else:
        table = Table(title=f"Security status — {project.config['project']['name']}")
        for col in ("check", "severity", "status", "notes"):
            table.add_column(col)
        for cid, s in sorted(states.items()):
            style = STATUS_STYLE.get(s.status, "")
            note = ""
            if s.stale:
                note = "STALE: " + "; ".join(s.stale_reasons)[:80]
            elif s.record and s.status == "UNVERIFIED":
                note = "; ".join(s.record.get("missing") or [])[:80]
            elif not s.applicable:
                note = "not applicable (derived)"
            table.add_row(cid, s.check["severity"], f"[{style}]{s.status}[/{style}]", note)
        console.print(table)
    gate_result = run_gate(project)
    if not gate_result.passed:
        click.echo(f"\ngate would FAIL with {len(gate_result.errors)} error(s); "
                   "run `sfsec final` for details", err=True)
        sys.exit(1)


# -------------------------------------------------------------------- check --
@main.command("check")
@click.argument("check_id", required=False)
@click.option("--all", "run_all", is_flag=True, help="Run every applicable check.")
@click.option("--affected", is_flag=True, help="Run stale/unverified applicable checks.")
@click.option("--project", "project_path", default=None)
@click.option("--actor", default="tool:sfsec", help="Who invokes this, e.g. agent:cursor.")
@click.option("--analysis", multiple=True, type=click.Path(exists=True),
              help="Analysis note file (agent/human reasoning). Repeatable.")
@click.option("--author", default=None,
              help="Author of --analysis files, e.g. agent:cursor or human:alice.")
@click.option("--review-file", type=click.Path(exists=True), default=None,
              help="Human review note file.")
@click.option("--reviewed-by", default=None, help="Name of the human reviewer.")
@click.option("--not-applicable", "na_flag", is_flag=True,
              help="Record explicit NOT_APPLICABLE (requires --justify).")
@click.option("--justify", default=None, help="Justification for --not-applicable.")
@click.option("--notes", default=None)
def check_cmd(check_id, run_all, affected, project_path, actor, analysis, author,
              review_file, reviewed_by, na_flag, justify, notes) -> None:
    """Run security check(s) and append evidence records to the ledger."""
    project = _project(project_path)
    checks = load_checks(project)

    if sum(map(bool, (check_id, run_all, affected))) != 1:
        raise click.UsageError("provide exactly one of: CHECK_ID, --all, --affected")

    analyses = []
    if analysis:
        if not author:
            raise click.UsageError("--analysis requires --author (e.g. agent:cursor)")
        author_type, _, author_id = author.partition(":")
        if author_type not in ("agent", "human") or not author_id:
            raise click.UsageError("--author must be agent:<id> or human:<id>")
        analyses = [
            AnalysisInput(path=Path(a), author_type=author_type, author_id=author_id)
            for a in analysis
        ]
    review = None
    if review_file or reviewed_by:
        if not (review_file and reviewed_by):
            raise click.UsageError("--review-file and --reviewed-by must be used together")
        review = ReviewInput(path=Path(review_file), reviewer=reviewed_by)

    na_justification = None
    if na_flag:
        if not justify:
            raise click.UsageError("--not-applicable requires --justify")
        if not check_id:
            raise click.UsageError("--not-applicable applies to a single CHECK_ID")
        na_justification = justify

    actor_type, _, actor_id = actor.partition(":")
    actor_dict = {"type": actor_type if actor_type in ("tool", "agent", "human") else "tool",
                  "id": actor_id or actor}

    if check_id:
        ids = [check_id]
    elif run_all:
        ids = [cid for cid, c in checks.items()
               if c.get("status") != "deprecated" and is_applicable(c, project)]
    else:
        ids = affected_check_ids(project)
        if not ids:
            click.echo("no stale or unverified checks — nothing to do")
            return

    failed = False
    for cid in sorted(ids):
        if cid not in checks:
            raise click.UsageError(f"unknown check id {cid}")
        try:
            record = run_check(
                project, checks[cid], actor_dict,
                analyses=analyses, review=review,
                not_applicable_justification=na_justification, notes=notes,
            )
        except RunnerError as e:
            click.echo(f"{cid}: REFUSED — {e}", err=True)
            failed = True
            continue
        status = record["status"]
        style = STATUS_STYLE.get(status, "")
        console.print(f"{cid}: [{style}]{status}[/{style}]  ({record['record_id']})")
        if status in ("FAIL", "BLOCKED", "UNVERIFIED"):
            failed = True
            for item in record.get("missing") or []:
                click.echo(f"    missing: {item}")
            if record.get("blocked"):
                click.echo(f"    blocked: {record['blocked']['detail']}")
            if record.get("findings"):
                click.echo(f"    findings: {', '.join(record['findings'])}")
    sys.exit(1 if failed else 0)


# --------------------------------------------------------------------- diff --
@main.command("diff")
@click.option("--since", default=None,
              help="Base commit; default: each check's own latest evidence commit.")
@click.option("--project", "project_path", default=None)
@click.option("--json", "as_json", is_flag=True)
def diff_cmd(since: str | None, project_path: str | None, as_json: bool) -> None:
    """Show which checks a change set invalidates and why."""
    project = _project(project_path)
    if since:
        impacts = impacts_since(project, since)
        payload = [
            {"check_id": i.check_id, "severity": i.severity, "status": i.current_status,
             "matched_files": i.matched_files}
            for i in impacts
        ]
    else:
        payload = stale_details(project)
    if as_json:
        click.echo(json.dumps(payload, indent=2))
    elif not payload:
        click.echo("no security checks impacted")
    else:
        for item in payload:
            if "matched_files" in item:
                files = ", ".join(item["matched_files"][:5])
                click.echo(f"{item['check_id']} [{item['severity']}] "
                           f"({item['status']}): {files}")
            else:
                click.echo(f"{item['check_id']} (was {item['recorded_status']}): "
                           + "; ".join(item["reasons"]))
    sys.exit(1 if payload else 0)


# ------------------------------------------------------------------- report --
@main.command("report")
@click.option("--project", "project_path", default=None)
@click.option("--format", "fmt", type=click.Choice(["json", "md"]), default="md")
@click.option("--output", "-o", type=click.Path(), default=None)
def report_cmd(project_path: str | None, fmt: str, output: str | None) -> None:
    """Generate the security report from the evidence ledger."""
    project = _project(project_path)
    report = build_report(project)
    text = json.dumps(report, indent=2) if fmt == "json" else render_markdown(report)
    if output:
        Path(output).write_text(text)
        click.echo(f"wrote {output}")
    else:
        click.echo(text)


# -------------------------------------------------------------------- final --
@main.command("final")
@click.option("--project", "project_path", default=None)
@click.option("--exec", "execute", is_flag=True,
              help="Deep mode: re-execute automated steps of PASS checks (E006). "
                   "CI should always use this.")
@click.option("--json", "as_json", is_flag=True)
def final_cmd(project_path: str | None, execute: bool, as_json: bool) -> None:
    """The final security gate. Exit 0 = security verification complete."""
    project = _project(project_path)
    result = run_gate(project, execute=execute)
    if as_json:
        click.echo(json.dumps(
            {"passed": result.passed, "errors": [e.to_dict() for e in result.errors]},
            indent=2,
        ))
    else:
        if result.passed:
            console.print("[green]GATE PASSED[/green] — security verification complete "
                          f"at this commit under framework {framework.framework_version()}.")
        else:
            console.print(f"[red]GATE FAILED[/red] — {len(result.errors)} error(s):")
            for err in result.errors:
                console.print(f"  [red]{err.code}[/red] {err.message}")
    sys.exit(0 if result.passed else 1)


# -- standalone entry points (pyproject [project.scripts]) ---------------------
def _standalone(cmd_name: str) -> None:
    main(args=[cmd_name, *sys.argv[1:]], standalone_mode=True)


def cmd_init() -> None:
    _standalone("init")


def cmd_status() -> None:
    _standalone("status")


def cmd_check() -> None:
    _standalone("check")


def cmd_diff() -> None:
    _standalone("diff")


def cmd_report() -> None:
    _standalone("report")


def cmd_check_final() -> None:
    _standalone("final")
