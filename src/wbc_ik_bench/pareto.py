"""T2 Pareto sweep: top-task error versus lower-task error."""

from __future__ import annotations

import json
from pathlib import Path

import numpy as np

from wbc_ik_bench.judge import Judge
from wbc_ik_bench.plugins import load_solver
from wbc_ik_bench.registry import get_task
from wbc_ik_bench.robot import robot_spec_from_yaml

WEIGHT_RATIOS = (0.1, 1.0, 10.0)
WEIGHTED_SOLVERS = ("mink", "pink", "pyroki")


def _top_and_lower(scored, task) -> tuple[float, float]:
    hands = [scored.pos_err_m[k] for k in scored.pos_err_m if "hand" in k or k == "ee"]
    feet = [scored.pos_err_m[k] for k in scored.pos_err_m if "foot" in k]
    top = float(np.mean(hands)) if hands else float("nan")
    lower = float(np.mean(feet)) if feet else float("nan")
    return top, lower


def run_pareto(out_dir: str | Path, max_steps: int = 40) -> Path:
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    task = get_task("wholebody/g1-conflict-v0")
    robot = robot_spec_from_yaml("g1")
    judge = Judge("g1")
    problem = task.problems[0]
    targets = {
        key: np.asarray(value, dtype=float).reshape(4, 4)
        for key, value in problem["targets"].items()
    }
    rows = []
    for solver_name in WEIGHTED_SOLVERS:
        try:
            adapter = load_solver(solver_name)
        except Exception as exc:  # noqa: BLE001
            rows.append({"solver": solver_name, "status": "n/a", "reason": str(exc)})
            continue
        for ratio in WEIGHT_RATIOS:
            adapter.load(
                robot,
                task,
                {
                    "settings": "recommended",
                    "top_weight": ratio,
                    "lower_weight": 1.0,
                },
            )
            q = np.asarray(problem["q0"], dtype=float)
            adapter.reset(q)
            steps = 1 if solver_name == "pyroki" else max_steps
            for _ in range(steps):
                result = adapter.step(q, targets, task.dt)
                q = np.asarray(result.q_next, dtype=float)
            scored = judge.score(
                q,
                targets,
                position_tol_m=task.position_tol_m,
                orientation_tol_rad=task.orientation_tol_rad,
                constraints=task.constraints,
                check_collision=False,
            )
            top, lower = _top_and_lower(scored, task)
            rows.append(
                {
                    "solver": solver_name,
                    "top_weight": ratio,
                    "lower_weight": 1.0,
                    "top_err_m": top,
                    "lower_err_m": lower,
                    "status": "ok",
                }
            )
    # PlaCo hard/soft split is one recommended point, not a weight sweep.
    try:
        adapter = load_solver("placo")
        adapter.load(robot, task, {"settings": "recommended", "placo_split": "hard_feet"})
        q = np.asarray(problem["q0"], dtype=float)
        adapter.reset(q)
        for _ in range(max_steps):
            result = adapter.step(q, targets, task.dt)
            q = np.asarray(result.q_next, dtype=float)
        scored = judge.score(
            q,
            targets,
            position_tol_m=task.position_tol_m,
            orientation_tol_rad=task.orientation_tol_rad,
            constraints=task.constraints,
            check_collision=False,
        )
        top, lower = _top_and_lower(scored, task)
        rows.append(
            {
                "solver": "placo",
                "split": "hard_feet_soft_hands",
                "top_err_m": top,
                "lower_err_m": lower,
                "status": "ok",
            }
        )
    except Exception as exc:  # noqa: BLE001
        rows.append({"solver": "placo", "status": "n/a", "reason": str(exc)})

    path = out_dir / "t2_pareto.json"
    path.write_text(json.dumps(rows, indent=2))
    _plot(rows, out_dir / "t2_pareto.png")
    return path


def _plot(rows: list[dict], path: Path) -> None:
    try:
        import matplotlib.pyplot as plt
    except ImportError:
        return
    fig, ax = plt.subplots()
    for solver in sorted({row["solver"] for row in rows if row.get("status") == "ok"}):
        pts = [row for row in rows if row.get("solver") == solver and row.get("status") == "ok"]
        ax.plot(
            [p["lower_err_m"] * 1000.0 for p in pts],
            [p["top_err_m"] * 1000.0 for p in pts],
            marker="o",
            label=solver,
        )
    ax.set_xlabel("lower-task error (mm)")
    ax.set_ylabel("top-task error (mm)")
    ax.set_title("T2 Pareto: top-task vs lower-task error")
    ax.legend()
    fig.tight_layout()
    fig.savefig(path)
    plt.close(fig)
