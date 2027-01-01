#!/usr/bin/env python3
"""Generate the v1 problem sets.

Scored problems are feasible by construction. Each stores a witness
configuration that the independent judge accepts. A candidate whose witness
misses the task tolerance, the URDF limits, or a scored collision check is
written to the appendix and is not counted in success.

Seed ranges, disjoint from the frozen problem seeds 0-9 and the tuning seed 1:
- mvp-v1 scored generation: 11001-11012
- morphology-v1 scored generation: 12001-12012
- appendix generation: 13001-13012
"""

from __future__ import annotations

import argparse
from pathlib import Path

import numpy as np
import yaml

from wbc_ik_bench.judge import Judge, pose_from_target
from wbc_ik_bench.paths import PROBLEMS_DIR, ROOT
from wbc_ik_bench.robot import home_configuration_pin

SCORED_COUNT = 20
TRACK_COUNT = 10
TRACK_STEPS = 40


def _pose_list(mat: np.ndarray) -> list[float]:
    return np.asarray(mat, dtype=float).reshape(-1).tolist()


def _targets_from_q(judge: Judge, q: np.ndarray, frames: list[str]) -> dict[str, list[float]]:
    poses = judge.fk(q)
    return {key: _pose_list(poses[key]) for key in frames}


def _judge_ok(judge: Judge, task: dict, q: np.ndarray, targets: dict) -> bool:
    scored = judge.score(
        q,
        {key: np.asarray(value, dtype=float).reshape(4, 4) for key, value in targets.items()},
        position_tol_m=float(task["position_tol_m"]),
        orientation_tol_rad=float(task["orientation_tol_rad"]),
        constraints=task.get("constraints") or {},
        check_collision=bool((task.get("constraints") or {}).get("collision", False)),
    )
    return bool(scored.success)


def _limits(judge: Judge) -> tuple[np.ndarray, np.ndarray]:
    return (
        np.asarray(judge.model.lowerPositionLimit, dtype=float),
        np.asarray(judge.model.upperPositionLimit, dtype=float),
    )


def _sample_panda(judge: Judge, rng: np.random.Generator, home: np.ndarray) -> np.ndarray:
    q = home.copy()
    lo, hi = _limits(judge)
    for index in range(7):
        q[index] = float(rng.uniform(lo[index] + 0.08, hi[index] - 0.08))
    q[7] = 0.04
    q[8] = 0.04
    return q


def _sample_g1_arms(judge: Judge, rng: np.random.Generator, home: np.ndarray) -> np.ndarray:
    q = home.copy()
    lo, hi = _limits(judge)
    for index in list(range(22, 29)) + list(range(29, 36)):
        q[index] = float(rng.uniform(lo[index] + 0.05, hi[index] - 0.05))
    return q


def _sample_g1_left(judge: Judge, rng: np.random.Generator, home: np.ndarray) -> np.ndarray:
    q = home.copy()
    lo, hi = _limits(judge)
    for index in range(22, 29):
        q[index] = float(rng.uniform(lo[index] + 0.05, hi[index] - 0.05))
    return q


def _sample_free(judge: Judge, rng: np.random.Generator, home: np.ndarray) -> np.ndarray:
    q = home.copy()
    lo, hi = _limits(judge)
    start = 7 if judge.spec.get("floating_base") else 0
    for index in range(start, judge.model.nq):
        if np.isfinite(lo[index]) and np.isfinite(hi[index]) and hi[index] > lo[index]:
            margin = min(0.05, 0.15 * (hi[index] - lo[index]))
            q[index] = float(rng.uniform(lo[index] + margin, hi[index] - margin))
    locked = judge.spec.get("locked_joints") or {}
    for name, value in locked.items():
        if judge.model.existJointName(name):
            joint = judge.model.joints[judge.model.getJointId(name)]
            q[joint.idx_q] = float(value)
    return q


def _warm_start(home: np.ndarray, sample: np.ndarray, rng: np.random.Generator) -> np.ndarray:
    blend = float(rng.uniform(0.15, 0.45))
    return home + blend * (sample - home)


def _solve_witness(
    judge: Judge, q0: np.ndarray, targets: dict[str, list[float]], frames: list[str]
) -> np.ndarray:
    """Deterministic damped least squares used only to propose a witness."""
    pin = judge.pin
    model = judge.model
    data = judge.data
    q = np.asarray(q0, dtype=float).copy()
    frame_ids = [model.getFrameId(judge.frame_map[key]) for key in frames]
    for _ in range(60):
        pin.computeJointJacobians(model, data, q)
        pin.updateFramePlacements(model, data)
        errors = []
        jacobians = []
        for key, frame_id in zip(frames, frame_ids, strict=True):
            current = data.oMf[frame_id]
            target_pos, target_rot = pose_from_target(
                np.asarray(targets[key], dtype=float).reshape(4, 4)
            )
            desired = pin.SE3(target_rot, target_pos)
            errors.append(pin.log6(current.actInv(desired)).vector)
            jacobians.append(pin.getFrameJacobian(model, data, frame_id, pin.LOCAL))
        error = np.concatenate(errors)
        if float(np.linalg.norm(error)) < 1e-5:
            break
        jacobian = np.vstack(jacobians)
        damping = 1e-4
        step = jacobian.T @ np.linalg.solve(
            jacobian @ jacobian.T + damping * np.eye(jacobian.shape[0]), error
        )
        q = pin.integrate(model, q, step)
    return q


def _problem(
    problem_id: str,
    q0: np.ndarray,
    witness: np.ndarray,
    targets: dict,
    *,
    waypoints: dict | None = None,
) -> dict:
    row = {
        "problem_id": problem_id,
        "q0": np.asarray(q0, dtype=float).tolist(),
        "targets": targets,
        "witness_q": np.asarray(witness, dtype=float).tolist(),
        "reachable": True,
    }
    if waypoints is not None:
        row["waypoints"] = waypoints
    return row


def _accept_or_appendix(
    judge: Judge,
    task: dict,
    problem: dict,
    scored: list,
    appendix: list,
    reason: str,
) -> None:
    targets = problem["targets"]
    witness = np.asarray(problem["witness_q"], dtype=float)
    if _judge_ok(judge, task, witness, targets):
        scored.append(problem)
        return
    problem = dict(problem)
    problem["reachable"] = False
    problem["appendix_reason"] = reason
    appendix.append(problem)


def generate_reach(task: dict, seed: int, count: int, warm: bool) -> tuple[list, list]:
    judge = Judge(task["robot"])
    home = home_configuration_pin(judge.spec)
    rng = np.random.default_rng(seed)
    frames = list(task["frames"])
    scored: list = []
    appendix: list = []
    attempts = 0
    while len(scored) < count and attempts < count * 20:
        attempts += 1
        if task["robot"] == "panda":
            witness = _sample_panda(judge, rng, home)
        elif task["robot"] == "g1" and frames == ["left_hand"]:
            witness = _sample_g1_left(judge, rng, home)
        elif task["robot"] == "g1":
            witness = _sample_g1_arms(judge, rng, home)
        else:
            witness = _sample_free(judge, rng, home)
        targets = _targets_from_q(judge, witness, frames)
        q0 = _warm_start(home, witness, rng) if warm else home.copy()
        problem = _problem(
            f"{task['name']}_{len(scored):03d}",
            q0,
            witness,
            targets,
        )
        if _judge_ok(judge, task, witness, targets):
            scored.append(problem)
        elif len(appendix) < 3:
            problem["problem_id"] = f"{task['name']}_reject_{len(appendix):03d}"
            problem["reachable"] = False
            problem["appendix_reason"] = "witness misses the judge tolerance"
            appendix.append(problem)
    if len(scored) < count:
        raise RuntimeError(f"{task['id']} generated only {len(scored)} feasible problems")
    return scored, appendix


def generate_tracking(task: dict, seed: int, count: int) -> tuple[list, list]:
    judge = Judge(task["robot"])
    home = home_configuration_pin(judge.spec)
    rng = np.random.default_rng(seed)
    frames = list(task["frames"])
    scored: list = []
    appendix: list = []
    attempts = 0
    while len(scored) < count and attempts < count * 20:
        attempts += 1
        if task["robot"] == "panda":
            start = _sample_panda(judge, rng, home)
            goal = _sample_panda(judge, rng, home)
        elif task["robot"] == "g1":
            start = _sample_g1_arms(judge, rng, home)
            goal = _sample_g1_arms(judge, rng, home)
        else:
            start = _sample_free(judge, rng, home)
            goal = _sample_free(judge, rng, home)
        waypoints = {key: [] for key in frames}
        path_ok = True
        final_witness = goal
        for step in range(TRACK_STEPS):
            alpha = step / (TRACK_STEPS - 1)
            q = (1.0 - alpha) * start + alpha * goal
            targets = _targets_from_q(judge, q, frames)
            if not _judge_ok(judge, task, q, targets):
                path_ok = False
                break
            for key in frames:
                waypoints[key].append(targets[key])
            final_witness = q
        final_targets = {key: waypoints[key][-1] for key in frames} if waypoints[frames[0]] else {}
        problem = _problem(
            f"{task['name']}_{len(scored):03d}",
            start,
            final_witness,
            final_targets or _targets_from_q(judge, goal, frames),
            waypoints=waypoints if path_ok else None,
        )
        if path_ok:
            scored.append(problem)
        elif len(appendix) < 3:
            problem["reachable"] = False
            problem["appendix_reason"] = "a path witness misses the judge tolerance"
            appendix.append(problem)
    if len(scored) < count:
        raise RuntimeError(f"{task['id']} generated only {len(scored)} feasible trajectories")
    return scored, appendix


def generate_carry(task: dict, seed: int, count: int) -> tuple[list, list]:
    judge = Judge(task["robot"])
    home = home_configuration_pin(judge.spec)
    rng = np.random.default_rng(seed)
    frames = list(task["frames"])
    scored: list = []
    appendix: list = []
    attempts = 0
    while len(scored) < count and attempts < count * 15:
        attempts += 1
        start = _sample_free(judge, rng, home)
        start_targets = _targets_from_q(judge, start, frames)
        if not _judge_ok(judge, task, start, start_targets):
            continue
        waypoints = {key: [] for key in frames}
        for step in range(TRACK_STEPS):
            delta = 0.08 * step / (TRACK_STEPS - 1)
            for key in frames:
                mat = np.asarray(start_targets[key], dtype=float).reshape(4, 4).copy()
                mat[0, 3] += delta
                waypoints[key].append(_pose_list(mat))
        final_targets = {key: waypoints[key][-1] for key in frames}
        witness = _solve_witness(judge, start, final_targets, frames)
        problem = _problem(
            f"{task['name']}_{len(scored):03d}",
            start,
            witness,
            final_targets,
            waypoints=waypoints,
        )
        if _judge_ok(judge, task, witness, final_targets):
            scored.append(problem)
        elif len(appendix) < 3:
            problem["problem_id"] = f"{task['name']}_reject_{len(appendix):03d}"
            problem["reachable"] = False
            problem["appendix_reason"] = "carry witness misses the judge tolerance"
            appendix.append(problem)
    if len(scored) < count:
        raise RuntimeError(f"{task['id']} generated only {len(scored)} feasible carries")
    return scored, appendix


def generate_limits(task: dict, seed: int, count: int) -> tuple[list, list]:
    judge = Judge("panda")
    home = home_configuration_pin(judge.spec)
    rng = np.random.default_rng(seed)
    scored, appendix = generate_reach(task, seed, count, warm=False)
    # Unreachable targets are appendix rows: no witness meets the tolerance.
    for index in range(3):
        target = judge.fk(home)["ee"].copy()
        target[2, 3] += 1.5 + 0.1 * index
        appendix.append(
            {
                "problem_id": f"{task['name']}_unreachable_{index:03d}",
                "q0": home.tolist(),
                "targets": {"ee": _pose_list(target)},
                "witness_q": home.tolist(),
                "reachable": False,
                "appendix_reason": "witness misses the judge tolerance",
            }
        )
    del rng
    return scored, appendix


def known_local_trap() -> dict:
    frozen = yaml.safe_load((PROBLEMS_DIR / "t1_panda_warm.yaml").read_text())
    for problem in frozen["problems"]:
        if problem["problem_id"] == "warm_panda_001":
            row = dict(problem)
            row["witness_q"] = list(problem["best_achievable"]["q"])
            row["appendix_reason"] = (
                "local trap: every solver failed the frozen row, and the stored "
                "best-achievable configuration is the witness"
            )
            return row
    raise RuntimeError("warm_panda_001 missing from the frozen problem file")


def load_task_yaml(path: Path) -> dict:
    return yaml.safe_load(path.read_text())


def generate_task(task_path: Path, seed: int, count: int, track_count: int) -> dict:
    task = load_task_yaml(task_path)
    kind = task["id"].split("/")[0]
    if kind in {"tracking", "bimanual"}:
        n = track_count
        if kind == "bimanual":
            scored, appendix = generate_carry(task, seed, n)
        else:
            scored, appendix = generate_tracking(task, seed, n)
    elif kind == "limits":
        scored, appendix = generate_limits(task, seed, count)
    elif task.get("mode") == "tracking" and task["robot"] == "g1":
        scored, appendix = generate_tracking(task, seed, count)
    else:
        warm = task.get("start") == "warm"
        scored, appendix = generate_reach(task, seed, count, warm)
    if task["id"] == "reach/panda-warm-v1":
        appendix.append(known_local_trap())
    return {
        "seed": seed,
        "robot": task["robot"],
        "task": task["id"],
        "problems": scored,
        "appendix": appendix,
    }


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--count", type=int, default=SCORED_COUNT)
    parser.add_argument("--track-count", type=int, default=TRACK_COUNT)
    args = parser.parse_args()
    jobs = []
    mvp_tasks = sorted((ROOT / "tasks" / "mvp_v1").glob("*.yaml"))
    morph_tasks = sorted((ROOT / "tasks" / "morphology_v1").glob("*.yaml"))
    for index, path in enumerate(mvp_tasks):
        jobs.append((path, 11001 + index))
    for index, path in enumerate(morph_tasks):
        jobs.append((path, 12001 + index))
    for path, seed in jobs:
        payload = generate_task(path, seed, args.count, args.track_count)
        out = PROBLEMS_DIR / f"v1_{path.stem}.yaml"
        out.write_text(yaml.safe_dump(payload, sort_keys=False))
        print(
            f"{payload['task']}: scored {len(payload['problems'])} "
            f"appendix {len(payload['appendix'])} -> {out.name}",
            flush=True,
        )


if __name__ == "__main__":
    main()
