"""Shared subprocess execution for adapters: capture everything, hide nothing."""

import os
import shutil
import subprocess
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path


def now_iso() -> str:
    return datetime.now(UTC).strftime("%Y-%m-%dT%H:%M:%SZ")


@dataclass
class ExecResult:
    command: str
    exit_code: int
    stdout: str
    stderr: str
    started_at: str
    finished_at: str


def which(binary: str) -> str | None:
    return shutil.which(binary)


def run(
    cmd: list[str],
    cwd: Path,
    timeout: int = 1800,
    env_overrides: dict[str, str] | None = None,
) -> ExecResult:
    """Run a command. ``env_overrides`` apply to this child process only; the
    parent environment is never mutated, so one step cannot leak settings
    (e.g. FOUNDRY_PROFILE) into the next."""
    started = now_iso()
    env = {**os.environ, **env_overrides} if env_overrides else None
    proc = subprocess.run(
        cmd, cwd=str(cwd), capture_output=True, text=True, timeout=timeout, env=env
    )
    return ExecResult(
        command=" ".join(cmd),
        exit_code=proc.returncode,
        stdout=proc.stdout,
        stderr=proc.stderr,
        started_at=started,
        finished_at=now_iso(),
    )


def tool_version(binary: str, flag: str = "--version") -> str:
    try:
        out = subprocess.run(
            [binary, flag], capture_output=True, text=True, timeout=60
        ).stdout.strip()
        return out.splitlines()[0] if out else "unknown"
    except Exception:
        return "unknown"
