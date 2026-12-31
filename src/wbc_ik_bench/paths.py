"""Repository path helpers."""

from __future__ import annotations

from pathlib import Path


def repo_root() -> Path:
    here = Path(__file__).resolve()
    for parent in here.parents:
        if (parent / "pyproject.toml").is_file() and (parent / "robots").is_dir():
            return parent
    return Path.cwd()


ROOT = repo_root()
ROBOTS_DIR = ROOT / "robots"
TASKS_DIR = ROOT / "tasks"
PROBLEMS_DIR = ROOT / "problems"
RESULTS_DIR = ROOT / "results"
REPORTS_DIR = ROOT / "reports"
