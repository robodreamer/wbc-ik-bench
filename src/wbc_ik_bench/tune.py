"""Budget-equal automated tuning on a held-out set. No hand-tuned competitors."""

from __future__ import annotations

import json
from pathlib import Path

import numpy as np

from wbc_ik_bench.judge import Judge
from wbc_ik_bench.plugins import load_solver
from wbc_ik_bench.registry import get_task
from wbc_ik_bench.robot import robot_spec_from_yaml

# Same trial budget for every library.
DEFAULT_TRIALS = 8
SEARCH_SPACE = {
    "dls": {"damping": (1e-4, 1e-1)},
    "embodik": {"posture_weight": (1e-2, 1.0)},
    "mink": {"posture_cost": (1e-3, 1e-1)},
    "pink": {"posture_cost": (1e-4, 1e-2)},
    "placo": {"posture_weight": (1e-3, 1e-1)},
    "pyroki": {"pos_weight": (10.0, 100.0)},
}


def _sample(trial, space: dict) -> dict:
    params = {}
    for name, (lo, hi) in space.items():
        params[name] = trial.suggest_float(name, lo, hi, log=True)
    return params


def tune_solver(solver_name: str, n_trials: int = DEFAULT_TRIALS, seed: int = 1) -> dict:
    try:
        import optuna
    except ImportError as exc:
        return {"solver": solver_name, "status": "n/a", "reason": f"optuna missing: {exc}"}

    task = get_task("reach/panda-warm-v0")
    robot = robot_spec_from_yaml("panda")
    judge = Judge("panda")
    # Held-out: last warm problem if present, else the only one. Eval uses the first.
    problem = task.problems[-1]
    target = np.asarray(problem["targets"]["ee"], dtype=float).reshape(4, 4)
    space = SEARCH_SPACE[solver_name]

    def objective(trial: optuna.Trial) -> float:
        params = _sample(trial, space)
        adapter = load_solver(solver_name)
        adapter.load(robot, task, {"settings": "recommended", "tune": params})
        q = np.asarray(problem["q0"], dtype=float)
        adapter.reset(q)
        steps = 1 if solver_name == "pyroki" else 40
        for _ in range(steps):
            result = adapter.step(q, {"ee": target}, task.dt)
            q = np.asarray(result.q_next, dtype=float)
        scored = judge.score(
            q,
            {"ee": target},
            position_tol_m=task.position_tol_m,
            orientation_tol_rad=task.orientation_tol_rad,
            check_collision=False,
        )
        return float(scored.pos_err_m["ee"])

    study = optuna.create_study(direction="minimize", sampler=optuna.samplers.TPESampler(seed=seed))
    study.optimize(objective, n_trials=n_trials)
    return {
        "solver": solver_name,
        "status": "ok",
        "n_trials": n_trials,
        "seed": seed,
        "best_params": study.best_params,
        "best_heldout_error_m": study.best_value,
        "heldout_problem": problem.get("problem_id"),
    }


def tune_all(out_path: str | Path, n_trials: int = DEFAULT_TRIALS) -> Path:
    rows = [tune_solver(name, n_trials=n_trials) for name in SEARCH_SPACE]
    path = Path(out_path)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(rows, indent=2))
    return path
