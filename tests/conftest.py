"""Shared fixtures for framework enforcement tests.

`temp_project` produces a throwaway git repository seeded from
fixtures/flawed-vault, so tests can seed real ledger records (via the runner's
tool-free adapters) and then corrupt state to prove the gate rejects it.
"""

import shutil
import subprocess
from pathlib import Path

import pytest

FRAMEWORK_ROOT = Path(__file__).resolve().parents[1]
FIXTURE = FRAMEWORK_ROOT / "fixtures" / "flawed-vault"


def _git(root: Path, *args: str) -> None:
    subprocess.run(["git", "-C", str(root), *args], check=True, capture_output=True)


def _copy_fixture(dst: Path) -> None:
    for item in FIXTURE.iterdir():
        if item.name in ("out", "cache", "lib"):
            continue
        target = dst / item.name
        if item.is_dir():
            shutil.copytree(item, target)
        else:
            shutil.copyfile(item, target)


@pytest.fixture
def temp_project(tmp_path: Path) -> Path:
    root = tmp_path / "proj"
    root.mkdir()
    _copy_fixture(root)
    _git(root, "init", "-b", "main")
    _git(root, "config", "user.email", "test@sfsec.dev")
    _git(root, "config", "user.name", "sfsec-test")
    _git(root, "add", "-A")
    _git(root, "commit", "-m", "seed")
    return root


@pytest.fixture
def git():
    return _git
