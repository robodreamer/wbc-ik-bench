"""Benchmark runner. Owns timing, warm-up, logging, and capability skips."""

from __future__ import annotations

import gzip
import json
import subprocess
import time
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

import numpy as np

from wbc_ik_bench.constants import LIBRARY_CATEGORIES

# JAX has to initialize before MuJoCo. Importing MuJoCo first changes the
# two-hand PyRoki solve on the bimanual model.
try:
    import jax as _jax  # noqa: F401
except ImportError:
    pass
from wbc_ik_bench.hardware import collect_hardware, thread_settings
from wbc_ik_bench.judge import LIMIT_TOLERANCE, Judge
from wbc_ik_bench.paths import RESULTS_DIR, ROOT
from wbc_ik_bench.plugins import load_solver
from wbc_ik_bench.registry import get_suite, get_task, solver_supports
from wbc_ik_bench.robot import robot_spec_from_yaml
from wbc_ik_bench.schema import RESULTS_SCHEMA_VERSION, validate_manifest, validate_row


def _git_commit() -> str:
    try:
        return subprocess.check_output(
            ["git", "rev-parse", "HEAD"], cwd=ROOT, text=True
        ).strip()
    except Exception:
        return "unknown"


def _targets_from_problem(problem: dict[str, Any], step: int, mode: str) -> dict[str, np.ndarray]:
    if mode == "tracking" and problem.get("waypoints"):
        targets = {}
        for key, waypoints in problem["waypoints"].items():
            idx = min(step, len(waypoints) - 1)
            targets[key] = np.array(waypoints[idx], dtype=float, copy=True).reshape(4, 4)
        return targets
    return {
        key: np.array(value, dtype=float, copy=True).reshape(4, 4)
        for key, value in (problem.get("targets") or {}).items()
    }


def run_benchmark(
    *,
    suite: str = "core-v0",
    solvers: list[str] | None = None,
    task_ids: list[str] | None = None,
    settings: str = "recommended",
    repeats: int = 1,
    max_problems: int | None = None,
    out_dir: str | None = None,
) -> dict[str, Any]:
    suite_spec = get_suite(suite) if not task_ids else {"id": suite, "tasks": task_ids}
    selected_tasks = task_ids or list(suite_spec.get("tasks") or [])
    # PyRoki runs first. Importing MuJoCo before a PyRoki solve changes the
    # bimanual two-hand result, and mink loads MuJoCo.
    selected_solvers = solvers or ["pyroki", "dls", "embodik", "mink", "pink", "placo"]

    run_id = datetime.now(UTC).strftime("run-%Y%m%dT%H%M%SZ")
    results_dir = Path(out_dir) if out_dir else RESULTS_DIR / run_id
    results_dir.mkdir(parents=True, exist_ok=True)

    library_manifest: dict[str, Any] = {}
    rows: list[dict[str, Any]] = []
    skips: list[dict[str, Any]] = []

    judges: dict[str, Judge] = {}

    for solver_name in selected_solvers:
        try:
            adapter = load_solver(solver_name)
            caps = adapter.capabilities()
            com_supported = bool(caps.get("com_support", False))
            library_manifest[solver_name] = {
                "version": adapter.version,
                "commit": None,
                "qp_solver": adapter.qp_solver,
                "category": LIBRARY_CATEGORIES.get(solver_name, "qp_wbc"),
                "available": True,
                "unavailable_reason": None,
                "setup_time_s": None,
                "jit_compile_time_s": None,
            }
        except Exception as exc:  # noqa: BLE001
            library_manifest[solver_name] = {
                "version": "unavailable",
                "commit": None,
                "qp_solver": "none",
                "category": LIBRARY_CATEGORIES.get(solver_name, "qp_wbc"),
                "available": False,
                "unavailable_reason": str(exc),
                "setup_time_s": None,
                "jit_compile_time_s": None,
            }
            skips.append({"solver": solver_name, "task": "*", "reason": str(exc), "status": "n/a"})
            continue

        for task_id in selected_tasks:
            task = get_task(task_id)
            requires = task.extra.get("requires") or {}
            supported, reason = solver_supports({**caps, "device": adapter.device}, requires)
            task_id = str(task.extra.get("id", task.name))
            single_shot = LIBRARY_CATEGORIES.get(solver_name) == "single_shot_ik"
            if task_id.startswith("tracking/") and single_shot:
                supported, reason = False, "single-shot solver is not ranked on path tracking"
            if "conflict" in task_id and not bool(caps.get("priorities", False)):
                # Weighted solvers declare priorities False but still accept the
                # fixed lower-task weight. DLS has no priority or weight split.
                if solver_name == "dls":
                    supported, reason = False, "no priority support"
            if not supported:
                skips.append(
                    {
                        "solver": solver_name,
                        "task": task.extra.get("id", task.name),
                        "reason": reason,
                        "status": "n/a",
                    }
                )
                continue

            robot = robot_spec_from_yaml(task.robot)
            if task.robot not in judges:
                judges[task.robot] = Judge(task.robot)
            judge = judges[task.robot]
            t_load = time.perf_counter()
            adapter.load(robot, task, {"settings": settings})
            library_manifest[solver_name]["setup_time_s"] = time.perf_counter() - t_load
            resolved = getattr(adapter, "resolved", None)
            if resolved:
                library_manifest[solver_name]["resolved_settings"] = resolved

            scored_problems = task.problems[: max_problems or len(task.problems)]
            appendix_problems = list(task.extra.get("appendix_problems") or [])
            problems = [(problem, "scored") for problem in scored_problems]
            problems.extend((problem, "appendix") for problem in appendix_problems)
            for problem, problem_split in problems:
                for repeat in range(repeats):
                    q = np.asarray(problem["q0"], dtype=float)
                    adapter.reset(q)
                    q_prev = q.copy()
                    n_steps = (
                        1
                        if solver_name == "pyroki" and task.mode != "tracking"
                        else task.max_steps
                    )
                    # Warm-up is excluded from logged solve times.
                    warm_targets = _targets_from_problem(problem, 0, task.mode)
                    warmup = getattr(adapter, "warmup", None)
                    if callable(warmup):
                        warmup(q, warm_targets)
                    elif n_steps > 1:
                        adapter.step(q, warm_targets, task.dt)
                        adapter.reset(q)
                    score_constraints = dict(task.constraints)
                    if single_shot:
                        # A one-shot jump is not a per-step velocity command.
                        score_constraints["velocity_limits"] = False
                    com_required = bool(task.constraints.get("com_support", False))
                    if com_required and not com_supported:
                        # Pose is still scored. Balance is N/A when the solver
                        # cannot express the CoM-in-support constraint.
                        score_constraints["com_support"] = False
                    for step in range(n_steps):
                        targets = _targets_from_problem(problem, step, task.mode)
                        t0 = time.perf_counter()
                        result = adapter.step(q, targets, task.dt)
                        step_time = time.perf_counter() - t0
                        bare = result.extras.get("bare_solve_time_s")
                        solve_time = float(bare) if bare is not None else float(step_time)
                        binding_overhead = (
                            max(0.0, float(step_time) - float(bare)) if bare is not None else None
                        )
                        q = np.asarray(result.q_next, dtype=float).reshape(-1)
                        scored = judge.score(
                            q,
                            targets,
                            position_tol_m=task.position_tol_m,
                            orientation_tol_rad=task.orientation_tol_rad,
                            constraints=score_constraints,
                            q_prev=q_prev,
                            dt=task.dt,
                            check_collision=bool(task.constraints.get("collision", False)),
                        )
                        pose_success = bool(scored.details.get("pose_ok", scored.success))
                        top_frames = list((task.extra.get("priority") or {}).get("top") or [])
                        if top_frames:
                            pose_success = True
                            for key in top_frames:
                                pos = float(scored.pos_err_m.get(key, float("inf")))
                                ori = float(scored.ori_err_rad.get(key, float("inf")))
                                if pos > task.position_tol_m or ori > task.orientation_tol_rad:
                                    pose_success = False
                            if scored.joint_limit_violation > LIMIT_TOLERANCE:
                                pose_success = False
                            vel = 0.0 if single_shot else scored.velocity_limit_violation
                            if (
                                score_constraints.get("velocity_limits")
                                and vel > LIMIT_TOLERANCE
                            ):
                                pose_success = False
                        balance_success = (
                            None
                            if not com_required or not com_supported
                            else bool(scored.details.get("balance_ok"))
                        )
                        success = pose_success if top_frames else bool(scored.success)
                        if top_frames and balance_success is False:
                            success = False
                        row = {
                            "library": solver_name,
                            "robot": task.robot,
                            "task": task.extra.get("id", task.name),
                            "problem_id": str(problem.get("problem_id", "p0")),
                            "repeat": repeat,
                            "step": step,
                            "batch_size": 1,
                            "solve_time_s": float(solve_time),
                            "binding_overhead_s": binding_overhead,
                            "pos_err_m": scored.pos_err_m,
                            "ori_err_rad": scored.ori_err_rad,
                            "joint_limit_violation": scored.joint_limit_violation,
                            "velocity_limit_violation": (
                                0.0 if single_shot else scored.velocity_limit_violation
                            ),
                            "min_collision_distance": scored.min_collision_distance,
                            "com_margin": scored.com_margin,
                            "solver_status": result.solver_status,
                            "success": bool(success),
                            "pose_success": bool(pose_success),
                            "balance_success": balance_success,
                            "qp_solver": adapter.qp_solver,
                            "category": LIBRARY_CATEGORIES.get(solver_name, task.category),
                            "settings_column": settings,
                            "mode": task.mode,
                            "constraint_ignored": False,
                            "peak_rss_bytes": None,
                            "suite": suite,
                            "problem_split": problem_split,
                        }
                        validate_row(row)
                        rows.append(row)
                        q_prev = q.copy()
                        if scored.success and task.mode == "one_shot" and solver_name != "pyroki":
                            break

            jit_by_task = getattr(adapter, "jit_by_task", None)
            if jit_by_task:
                library_manifest[solver_name]["jit_compile_time_by_task_s"] = {
                    key: float(value) for key, value in jit_by_task.items()
                }
                library_manifest[solver_name]["jit_compile_time_s"] = float(
                    sum(float(value) for value in jit_by_task.values())
                )

    manifest = {
        "schema_version": RESULTS_SCHEMA_VERSION,
        "run_id": run_id,
        "timestamp_utc": datetime.now(UTC).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "bench_git_commit": _git_commit(),
        "libraries": library_manifest,
        "hardware": collect_hardware(),
        "thread_settings": thread_settings(),
        "cpu_governor": collect_hardware().get("cpu_governor"),
        "seeds": [0],
        "tolerances": {"position_m": 0.001, "orientation_rad": 0.01},
        "budgets": {"dt": 0.01, "max_steps": 200, "repeats": repeats, "warmup_steps": 1},
        "settings_column": settings,
        "notes": (
            "CPU run. Unsupported solver/task pairs are recorded as N/A in skips.json, "
            "never as failures. JIT/compile time is stored on the manifest, not in solve_time_s."
        ),
        "suite": suite,
        "skips": skips,
    }
    validate_manifest(manifest)
    (results_dir / "manifest.json").write_text(json.dumps(manifest, indent=2))
    with gzip.open(results_dir / "rows.jsonl.gz", "wt") as handle:
        for row in rows:
            handle.write(json.dumps(row) + "\n")
    summary = {
        "run_id": run_id,
        "rows": len(rows),
        "solvers": selected_solvers,
        "tasks": selected_tasks,
        "settings": settings,
        "repeats": repeats,
        "max_problems": max_problems,
    }
    (results_dir / "summary.json").write_text(json.dumps(summary, indent=2))
    (results_dir / "skips.json").write_text(json.dumps(skips, indent=2))
    return {"run_id": run_id, "results_dir": str(results_dir), "rows": len(rows), "skips": skips}
