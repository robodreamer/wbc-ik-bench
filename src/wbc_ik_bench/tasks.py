"""Load YAML task specs and seeded problem sets."""

from __future__ import annotations

from pathlib import Path
from typing import Any

import yaml

from wbc_ik_bench.adapters.base import TaskSpec
from wbc_ik_bench.constants import (
    DEFAULT_DT,
    DEFAULT_MAX_STEPS,
    DEFAULT_ORIENTATION_TOL_RAD,
    DEFAULT_POSITION_TOL_M,
)
from wbc_ik_bench.paths import PROBLEMS_DIR, TASKS_DIR


def load_task_yaml(path: str | Path) -> dict[str, Any]:
    path = Path(path)
    with path.open() as handle:
        data = yaml.safe_load(handle)
    data["_path"] = str(path)
    return data


def iter_task_files() -> list[Path]:
    return sorted(TASKS_DIR.glob("*/*.yaml"))


def task_spec_from_yaml(data: dict[str, Any]) -> TaskSpec:
    problems = list(data.get("problems") or [])
    problem_file = data.get("problem_file")
    if problem_file:
        problem_path = Path(problem_file)
        if not problem_path.is_file():
            problem_path = PROBLEMS_DIR / problem_file
        loaded = yaml.safe_load(problem_path.read_text())
        problems = list(loaded.get("problems") or loaded)
    return TaskSpec(
        name=data["name"],
        robot=data["robot"],
        category=data.get("category", "qp_wbc"),
        mode=data.get("mode", "one_shot"),
        dt=float(data.get("dt", DEFAULT_DT)),
        max_steps=int(data.get("max_steps", DEFAULT_MAX_STEPS)),
        position_tol_m=float(data.get("position_tol_m", DEFAULT_POSITION_TOL_M)),
        orientation_tol_rad=float(data.get("orientation_tol_rad", DEFAULT_ORIENTATION_TOL_RAD)),
        frames=list(data.get("frames") or []),
        constraints=dict(data.get("constraints") or {}),
        problems=problems,
        extra=data,
    )


def load_task(name: str) -> TaskSpec:
    matches = list(TASKS_DIR.glob(f"*/{name}.yaml")) + list(TASKS_DIR.glob(f"{name}.yaml"))
    if not matches:
        # allow t1_panda_reach style
        matches = [p for p in iter_task_files() if p.stem == name]
    if not matches:
        raise FileNotFoundError(f"task '{name}' not found under {TASKS_DIR}")
    return task_spec_from_yaml(load_task_yaml(matches[0]))
