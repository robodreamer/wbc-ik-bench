"""Task, suite, and environment registry.

Tasks are named and versioned, for example ``reach/panda-v0``. Suites such as
``core-v0`` group task ids. Specs stay declarative YAML.
"""

from __future__ import annotations

from pathlib import Path
from typing import Any

import yaml

from wbc_ik_bench.paths import ROOT, TASKS_DIR
from wbc_ik_bench.tasks import load_task_yaml, task_spec_from_yaml

SUITES_DIR = ROOT / "suites"


def _task_files() -> list[Path]:
    return sorted(TASKS_DIR.glob("*/*.yaml"))


def list_tasks() -> list[dict[str, Any]]:
    rows = []
    for path in _task_files():
        data = load_task_yaml(path)
        rows.append(
            {
                "id": data.get("id", data["name"]),
                "name": data["name"],
                "robot": data["robot"],
                "suite": data.get("suite"),
                "category": data.get("category", "qp_wbc"),
                "mode": data.get("mode", "one_shot"),
                "path": str(path.relative_to(ROOT)),
                "requires": _required_capabilities(data),
            }
        )
    return rows


def _required_capabilities(data: dict[str, Any]) -> dict[str, bool]:
    constraints = data.get("constraints") or {}
    return {
        "collision": bool(constraints.get("collision", False)),
        "priorities": bool(constraints.get("com_support", False)),
        "batch": data.get("category") == "batched_gpu_learned",
        "gpu": data.get("device") == "cuda",
    }


def get_task(task_id: str):
    for path in _task_files():
        data = load_task_yaml(path)
        if data.get("id") == task_id or data.get("name") == task_id or path.stem == task_id:
            alias = data.get("alias_of")
            if alias and alias != task_id:
                return get_task(alias)
            spec = task_spec_from_yaml(data)
            spec.extra["id"] = data.get("id", data["name"])
            spec.extra["requires"] = _required_capabilities(data)
            spec.extra["start"] = data.get("start", "cold")
            return spec
    raise KeyError(f"unknown task '{task_id}'")


def list_suites() -> list[dict[str, Any]]:
    rows = []
    for path in sorted(SUITES_DIR.glob("*.yaml")):
        data = yaml.safe_load(path.read_text())
        rows.append(
            {
                "id": data["id"],
                "status": data.get("status", "active"),
                "tasks": list(data.get("tasks") or []),
                "description": data.get("description", ""),
            }
        )
    return rows


def get_suite(suite_id: str) -> dict[str, Any]:
    path = SUITES_DIR / f"{suite_id}.yaml"
    if not path.is_file():
        raise KeyError(f"unknown suite '{suite_id}'")
    return yaml.safe_load(path.read_text())


def solver_supports(
    capabilities: dict[str, Any], task_requires: dict[str, bool]
) -> tuple[bool, str | None]:
    """Return whether a solver may attempt a task. Unsupported is N/A, not failure."""

    if task_requires.get("gpu") and capabilities.get("device", "cpu") != "cuda":
        return False, "task requires GPU"
    if task_requires.get("batch") and not capabilities.get("batch", False):
        return False, "task requires batching"
    if task_requires.get("collision") and not capabilities.get("collision", False):
        return False, "solver does not declare collision support"
    return True, None
