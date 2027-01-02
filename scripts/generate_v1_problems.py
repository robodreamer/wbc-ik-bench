#!/usr/bin/env python3
"""Generate the v1 problem sets.

Scored problems are feasible by construction. Each stores a witness
configuration that the independent judge accepts. A candidate whose witness
misses the task tolerance, the URDF limits, the 0.5x velocity check, or a
scored collision check is written to the appendix and is not counted in
success.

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
DT = 0.01
WITNESS_VELOCITY_SCALE = 0.5


def _pose_list(mat: np.ndarray) -> list[float]:
    return np.asarray(mat, dtype=float).reshape(-1).tolist()


def _targets_from_q(judge: Judge, q: np.ndarray, frames: list[str]) -> dict[str, list[float]]:
    poses = judge.fk(q)
    return {key: _pose_list(poses[key]) for key in frames}


def _as_mats(targets: dict) -> dict[str, np.ndarray]:
    return {key: np.asarray(value, dtype=float).reshape(4, 4) for key, value in targets.items()}


def _judge_ok(
    judge: Judge,
    task: dict,
    q: np.ndarray,
    targets: dict,
    *,
    frames: list[str] | None = None,
    require_com: bool | None = None,
) -> bool:
    mats = _as_mats(targets)
    if frames is not None:
        mats = {key: mats[key] for key in frames if key in mats}
    constraints = dict(task.get("constraints") or {})
    if require_com is False:
        constraints["com_support"] = False
    scored = judge.score(
        q,
        mats,
        position_tol_m=float(task["position_tol_m"]),
        orientation_tol_rad=float(task["orientation_tol_rad"]),
        constraints=constraints,
        check_collision=bool(constraints.get("collision", False)),
    )
    return bool(scored.details.get("pose_ok", scored.success)) and (
        (not constraints.get("com_support")) or bool(scored.details.get("balance_ok"))
    )


def _limits(judge: Judge) -> tuple[np.ndarray, np.ndarray]:
    return (
        np.asarray(judge.model.lowerPositionLimit, dtype=float),
        np.asarray(judge.model.upperPositionLimit, dtype=float),
    )


def _velocity_ratio(judge: Judge, q_prev: np.ndarray, q: np.ndarray, dt: float = DT) -> float:
    velocity = judge.pin.difference(judge.model, q_prev, q) / dt
    limits = np.asarray(judge.model.velocityLimit, dtype=float)
    start = 6 if judge.spec.get("floating_base") else 0
    ratio = 0.0
    for index in range(start, min(len(velocity), len(limits))):
        limit = float(limits[index])
        if np.isfinite(limit) and 0.0 < limit < 1e6:
            ratio = max(ratio, abs(float(velocity[index])) / limit)
    return ratio


def _lock_panda_fingers(q: np.ndarray) -> np.ndarray:
    q = np.asarray(q, dtype=float).copy()
    if q.size >= 9:
        q[7] = 0.04
        q[8] = 0.04
    return q


def _sample_panda(judge: Judge, rng: np.random.Generator, home: np.ndarray) -> np.ndarray:
    """Full-range Panda sample used by the r1 reach and limits tasks."""
    q = home.copy()
    lo, hi = _limits(judge)
    for index in range(7):
        q[index] = float(rng.uniform(lo[index] + 0.08, hi[index] - 0.08))
    return _lock_panda_fingers(q)


def _limit_gap(judge: Judge, q: np.ndarray) -> float:
    lo, hi = _limits(judge)
    gap = np.inf
    for index in range(7):
        gap = min(gap, float(q[index] - lo[index]), float(hi[index] - q[index]))
    return float(gap)


def _sample_panda_near_limit(
    judge: Judge, rng: np.random.Generator, home: np.ndarray
) -> np.ndarray:
    """Full-range sample with one witness joint within 0.25 rad of a limit."""
    q = _sample_panda(judge, rng, home)
    lo, hi = _limits(judge)
    index = int(rng.integers(0, 7))
    gap = float(rng.uniform(0.02, 0.25))
    if rng.random() < 0.5:
        q[index] = float(lo[index] + gap)
    else:
        q[index] = float(hi[index] - gap)
    return _lock_panda_fingers(q)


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
    for _ in range(80):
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
        if float(np.linalg.norm(error)) < 1e-6:
            break
        jacobian = np.vstack(jacobians)
        damping = 1e-4
        step = jacobian.T @ np.linalg.solve(
            jacobian @ jacobian.T + damping * np.eye(jacobian.shape[0]), error
        )
        step = np.clip(step, -0.08, 0.08)
        q = pin.integrate(model, q, step)
        lo = np.asarray(model.lowerPositionLimit, dtype=float)
        hi = np.asarray(model.upperPositionLimit, dtype=float)
        start = 7 if judge.spec.get("floating_base") else 0
        for index in range(start, min(len(q), len(lo))):
            if np.isfinite(lo[index]) and np.isfinite(hi[index]) and hi[index] > lo[index]:
                q[index] = float(np.clip(q[index], lo[index], hi[index]))
        if judge.robot_name == "panda":
            q = _lock_panda_fingers(q)
    return q


def _problem(
    problem_id: str,
    q0: np.ndarray,
    witness: np.ndarray,
    targets: dict,
    *,
    waypoints: dict | None = None,
    witness_trajectory: list | None = None,
    extra: dict | None = None,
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
    if witness_trajectory is not None:
        row["witness_trajectory"] = [
            np.asarray(item, dtype=float).tolist() for item in witness_trajectory
        ]
    if extra:
        row.update(extra)
    return row


def generate_reach(
    task: dict, seed: int, count: int, warm: bool, near_limit: bool = False
) -> tuple[list, list]:
    judge = Judge(task["robot"])
    home = home_configuration_pin(judge.spec)
    rng = np.random.default_rng(seed)
    frames = list(task["frames"])
    scored: list = []
    appendix: list = []
    attempts = 0
    while len(scored) < count and attempts < count * 40:
        attempts += 1
        if task["robot"] == "panda" and near_limit:
            witness = _sample_panda_near_limit(judge, rng, home)
        elif task["robot"] == "panda":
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
        near_ok = (not near_limit) or _limit_gap(judge, witness) <= 0.25 + 1e-12
        if _judge_ok(judge, task, witness, targets) and near_ok:
            scored.append(problem)
        elif len(appendix) < 3:
            problem["problem_id"] = f"{task['name']}_reject_{len(appendix):03d}"
            problem["reachable"] = False
            problem["appendix_reason"] = "witness misses the judge tolerance"
            appendix.append(problem)
    if len(scored) < count:
        raise RuntimeError(f"{task['id']} generated only {len(scored)} feasible problems")
    return scored, appendix


def _circle_waypoints(pose: np.ndarray, radius: float, phase: float, n: int) -> list[np.ndarray]:
    p0 = pose[:3, 3].copy()
    out = []
    for step in range(n):
        theta = phase + 2.0 * np.pi * step / (n - 1)
        mat = pose.copy()
        mat[0, 3] = p0[0] + radius * (np.cos(theta) - np.cos(phase))
        mat[1, 3] = p0[1] + radius * (np.sin(theta) - np.sin(phase))
        out.append(mat)
    return out


def _line_waypoints(
    pose: np.ndarray, length: float, direction: np.ndarray, n: int
) -> list[np.ndarray]:
    p0 = pose[:3, 3].copy()
    direction = np.asarray(direction, dtype=float)
    direction = direction / max(float(np.linalg.norm(direction)), 1e-12)
    out = []
    for step in range(n):
        mat = pose.copy()
        mat[:3, 3] = p0 + direction * (length * step / (n - 1))
        out.append(mat)
    return out


def _figure8_waypoints(pose: np.ndarray, radius: float, n: int) -> list[np.ndarray]:
    p0 = pose[:3, 3].copy()
    out = []
    for step in range(n):
        t = 2.0 * np.pi * step / (n - 1)
        mat = pose.copy()
        mat[0, 3] = p0[0] + radius * np.sin(t)
        mat[1, 3] = p0[1] + radius * np.sin(t) * np.cos(t)
        out.append(mat)
    return out


def _track_witnesses(
    judge: Judge,
    task: dict,
    q0: np.ndarray,
    frames: list[str],
    waypoints: dict[str, list[np.ndarray]],
) -> tuple[list[np.ndarray] | None, str | None]:
    witnesses = [np.asarray(q0, dtype=float).copy()]
    first_targets = {key: _pose_list(waypoints[key][0]) for key in frames}
    if not _judge_ok(judge, task, q0, first_targets):
        return None, "start witness misses the judge tolerance"
    n_steps = len(waypoints[frames[0]])
    for step in range(1, n_steps):
        targets = {key: _pose_list(waypoints[key][step]) for key in frames}
        witness = _solve_witness(judge, witnesses[-1], targets, frames)
        if not _judge_ok(judge, task, witness, targets):
            return None, "a path witness misses the judge tolerance"
        if _velocity_ratio(judge, witnesses[-1], witness) > WITNESS_VELOCITY_SCALE:
            return None, "a path witness exceeds 0.5x the URDF velocity limits"
        witnesses.append(witness)
    return witnesses, None


def generate_cartesian_tracking(task: dict, seed: int, count: int) -> tuple[list, list]:
    judge = Judge(task["robot"])
    home = home_configuration_pin(judge.spec)
    rng = np.random.default_rng(seed)
    frames = list(task["frames"])
    kind = "circle"
    if "line" in task["id"]:
        kind = "line"
    elif "figure8" in task["id"]:
        kind = "figure8"
    scored: list = []
    appendix: list = []
    attempts = 0
    while len(scored) < count and attempts < count * 80:
        attempts += 1
        q0 = home.copy() if attempts == 1 else _sample_panda(judge, rng, home)
        pose = judge.fk(q0)["ee"]
        phase = float(rng.uniform(0.0, 2.0 * np.pi))
        direction = np.array(
            [rng.uniform(-1.0, 1.0), rng.uniform(-1.0, 1.0), 0.0], dtype=float
        )
        if float(np.linalg.norm(direction)) < 1e-6:
            direction = np.array([1.0, 0.0, 0.0])
        scale = float(rng.uniform(0.10, 0.30))
        witnesses, reason = None, None
        n_steps = max(TRACK_STEPS, int(np.ceil(scale / 0.0006)))
        waypoints = {"ee": [pose]}
        for _grow in range(8):
            if n_steps > 800:
                reason = "path duration exceeded the 800-step cap"
                witnesses = None
                break
            if kind == "circle":
                path = _circle_waypoints(pose, scale, phase, n_steps)
            elif kind == "line":
                path = _line_waypoints(pose, scale, direction, n_steps)
            else:
                path = _figure8_waypoints(pose, scale, n_steps)
            waypoints = {"ee": path}
            witnesses, reason = _track_witnesses(judge, task, q0, frames, waypoints)
            if witnesses is not None:
                break
            if reason and "velocity" in reason:
                n_steps = int(np.ceil(n_steps * 1.25))
                continue
            break
        stored = {key: [_pose_list(mat) for mat in waypoints[key]] for key in frames}
        final_targets = {key: stored[key][-1] for key in frames}
        problem = _problem(
            f"{task['name']}_{len(scored):03d}",
            q0,
            witnesses[-1] if witnesses is not None else q0,
            final_targets,
            waypoints=stored,
            witness_trajectory=witnesses,
            extra={
                "path_kind": kind,
                "path_scale_m": scale,
                "path_steps": len(stored[frames[0]]),
                "path_duration_s": (len(stored[frames[0]]) - 1) * DT,
            },
        )
        if witnesses is not None:
            scored.append(problem)
        elif len(appendix) < 3:
            problem["problem_id"] = f"{task['name']}_reject_{len(appendix):03d}"
            problem["reachable"] = False
            problem["appendix_reason"] = reason or "a path witness misses the judge tolerance"
            appendix.append(problem)
    if len(scored) < count:
        raise RuntimeError(f"{task['id']} generated only {len(scored)} feasible trajectories")
    max_steps = max(len(problem["waypoints"][frames[0]]) for problem in scored)
    for problem in scored:
        _pad_tracking_problem(problem, frames, max_steps)
    return scored, appendix


def _pad_tracking_problem(problem: dict, frames: list[str], max_steps: int) -> None:
    """Hold the final waypoint so every trajectory in the task has one length."""
    for key in frames:
        waypoints = problem["waypoints"][key]
        while len(waypoints) < max_steps:
            waypoints.append(list(waypoints[-1]))
    trajectory = problem.get("witness_trajectory") or []
    while len(trajectory) < max_steps:
        trajectory.append(list(trajectory[-1]))
    problem["witness_trajectory"] = trajectory
    problem["targets"] = {key: problem["waypoints"][key][-1] for key in frames}


def _interp_pose(start: np.ndarray, goal: np.ndarray, alpha: float) -> np.ndarray:
    mat = start.copy()
    mat[:3, 3] = (1.0 - alpha) * start[:3, 3] + alpha * goal[:3, 3]
    mat[:3, :3] = start[:3, :3]
    return mat


def generate_wholebody(task: dict, seed: int, count: int) -> tuple[list, list]:
    judge = Judge(task["robot"])
    home = home_configuration_pin(judge.spec)
    rng = np.random.default_rng(seed)
    frames = list(task["frames"])
    home_poses = judge.fk(home)
    scored: list = []
    appendix: list = []
    attempts = 0
    while len(scored) < count and attempts < count * 25:
        attempts += 1
        sample = _sample_g1_arms(judge, rng, home)
        sample = home + 0.28 * (sample - home)
        goal = _targets_from_q(judge, sample, frames)
        if not _judge_ok(judge, task, sample, goal):
            continue
        waypoints = {key: [] for key in frames}
        path_ok = True
        witnesses = [home.copy()]
        for step in range(TRACK_STEPS):
            alpha = step / (TRACK_STEPS - 1)
            targets = {}
            for key in frames:
                if "foot" in key:
                    targets[key] = _pose_list(home_poses[key])
                else:
                    start = home_poses[key]
                    finish = np.asarray(goal[key], dtype=float).reshape(4, 4)
                    targets[key] = _pose_list(_interp_pose(start, finish, alpha))
                waypoints[key].append(targets[key])
            if step == 0:
                if not _judge_ok(judge, task, home, targets):
                    path_ok = False
                    break
                continue
            witness = _solve_witness(judge, witnesses[-1], targets, frames)
            if not _judge_ok(judge, task, witness, targets):
                path_ok = False
                break
            if _velocity_ratio(judge, witnesses[-1], witness) > WITNESS_VELOCITY_SCALE:
                path_ok = False
                break
            witnesses.append(witness)
        problem = _problem(
            f"{task['name']}_{len(scored):03d}",
            home,
            witnesses[-1] if path_ok else sample,
            {key: waypoints[key][-1] for key in frames} if waypoints[frames[0]] else goal,
            waypoints=waypoints if path_ok else None,
            witness_trajectory=witnesses if path_ok else None,
        )
        if path_ok:
            scored.append(problem)
        elif len(appendix) < 3:
            problem["problem_id"] = f"{task['name']}_reject_{len(appendix):03d}"
            problem["reachable"] = False
            problem["appendix_reason"] = "a path witness misses the judge tolerance"
            appendix.append(problem)
    if len(scored) < count:
        raise RuntimeError(f"{task['id']} generated only {len(scored)} feasible problems")
    return scored, appendix


def generate_hold(task: dict, seed: int, count: int) -> tuple[list, list]:
    judge = Judge(task["robot"])
    home = home_configuration_pin(judge.spec)
    rng = np.random.default_rng(seed)
    frames = list(task["frames"])
    home_targets = _targets_from_q(judge, home, frames)
    scored: list = []
    appendix: list = []
    attempts = 0
    while len(scored) < count and attempts < count * 25:
        attempts += 1
        delta = np.array(
            [rng.uniform(-0.018, 0.018), rng.uniform(-0.014, 0.014), rng.uniform(-0.008, 0.010)],
            dtype=float,
        )
        if float(np.linalg.norm(delta[:2])) < 0.012:
            delta[0] += 0.014
        waypoints = {key: [] for key in frames}
        witnesses = [home.copy()]
        path_ok = True
        for step in range(TRACK_STEPS):
            alpha = step / (TRACK_STEPS - 1)
            targets = {}
            for key in frames:
                mat = np.asarray(home_targets[key], dtype=float).reshape(4, 4).copy()
                if key == "pelvis":
                    mat[:3, 3] = mat[:3, 3] + alpha * delta
                targets[key] = _pose_list(mat)
                waypoints[key].append(targets[key])
            if step == 0:
                continue
            witness = _solve_witness(judge, witnesses[-1], targets, frames)
            if not _judge_ok(judge, task, witness, targets):
                path_ok = False
                break
            if _velocity_ratio(judge, witnesses[-1], witness) > WITNESS_VELOCITY_SCALE:
                path_ok = False
                break
            witnesses.append(witness)
        problem = _problem(
            f"{task['name']}_{len(scored):03d}",
            home,
            witnesses[-1] if path_ok else home,
            {key: waypoints[key][-1] for key in frames},
            waypoints=waypoints if path_ok else None,
            witness_trajectory=witnesses if path_ok else None,
            extra={"pelvis_delta_m": delta.tolist()},
        )
        if path_ok:
            scored.append(problem)
        elif len(appendix) < 3:
            problem["problem_id"] = f"{task['name']}_reject_{len(appendix):03d}"
            problem["reachable"] = False
            problem["appendix_reason"] = "hold witness misses the judge tolerance"
            appendix.append(problem)
    if len(scored) < count:
        raise RuntimeError(f"{task['id']} generated only {len(scored)} feasible hold problems")
    return scored, appendix


def _both_hands_reachable(judge: Judge, task: dict, targets: dict, seeds: list[np.ndarray]) -> bool:
    frames = list(task["frames"])
    for seed_q in seeds:
        witness = _solve_witness(judge, seed_q, targets, frames)
        if _judge_ok(judge, task, witness, targets, require_com=False):
            return True
    return False


def generate_conflict(task: dict, seed: int, count: int) -> tuple[list, list]:
    judge = Judge(task["robot"])
    home = home_configuration_pin(judge.spec)
    rng = np.random.default_rng(seed)
    frames = list(task["frames"])
    top = list((task.get("priority") or {}).get("top") or ["right_hand", "left_foot", "right_foot"])
    lower = list((task.get("priority") or {}).get("lower") or ["left_hand"])
    home_targets = _targets_from_q(judge, home, frames)
    scored: list = []
    appendix: list = []
    attempts = 0
    while len(scored) < count and attempts < count * 40:
        attempts += 1
        pull = float(rng.uniform(0.62, 0.72))
        axis = 1 if rng.random() < 0.5 else 0
        sign = 1.0 if rng.random() < 0.5 else -1.0
        # Top-task targets come from a moved witness, so q0 does not already
        # satisfy the right hand and feet.
        moved = _sample_g1_arms(judge, rng, home)
        moved_targets = _targets_from_q(judge, moved, frames)
        start_err = 0.0
        home_poses = judge.fk(home)
        for key in top:
            target = np.asarray(moved_targets[key], dtype=float).reshape(4, 4)
            start_err = max(
                start_err,
                float(np.linalg.norm(home_poses[key][:3, 3] - target[:3, 3])),
            )
        if start_err < 0.02:
            continue
        final_targets = {key: list(moved_targets[key]) for key in frames}
        left = np.asarray(moved_targets["left_hand"], dtype=float).reshape(4, 4).copy()
        left[axis, 3] += sign * pull
        final_targets["left_hand"] = _pose_list(left)
        seeds = [home]
        for _ in range(10):
            seeds.append(_sample_g1_arms(judge, rng, home))
        for _ in range(4):
            shifted = home.copy()
            shifted[0] = float(rng.uniform(-0.12, 0.12))
            shifted[1] = float(rng.uniform(-0.12, 0.12))
            seeds.append(shifted)
        if _both_hands_reachable(judge, task, final_targets, seeds):
            continue
        waypoints = {key: [] for key in frames}
        witnesses = [home.copy()]
        path_ok = True
        for step in range(TRACK_STEPS):
            alpha = step / (TRACK_STEPS - 1)
            targets = {}
            for key in frames:
                start = np.asarray(home_targets[key], dtype=float).reshape(4, 4)
                goal = np.asarray(final_targets[key], dtype=float).reshape(4, 4)
                mat = start.copy()
                mat[:3, 3] = (1.0 - alpha) * start[:3, 3] + alpha * goal[:3, 3]
                targets[key] = _pose_list(mat)
                waypoints[key].append(targets[key])
            if step == 0:
                continue
            witness = _solve_witness(judge, witnesses[-1], {key: targets[key] for key in top}, top)
            if not _judge_ok(judge, task, witness, targets, frames=top):
                path_ok = False
                break
            if _velocity_ratio(judge, witnesses[-1], witness) > WITNESS_VELOCITY_SCALE:
                path_ok = False
                break
            witnesses.append(witness)
        final_witness = witnesses[-1] if path_ok else home
        lower_err = None
        if path_ok:
            scored_final = judge.score(
                final_witness,
                _as_mats({key: waypoints[key][-1] for key in frames}),
                position_tol_m=float(task["position_tol_m"]),
                orientation_tol_rad=float(task["orientation_tol_rad"]),
                constraints={"joint_limits": True, "com_support": False},
                check_collision=False,
            )
            lower_err = max(float(scored_final.pos_err_m[key]) for key in lower)
            if lower_err <= float(task["position_tol_m"]):
                path_ok = False
        problem = _problem(
            f"{task['name']}_{len(scored):03d}",
            home,
            final_witness,
            {key: waypoints[key][-1] for key in frames},
            waypoints=waypoints if path_ok else None,
            witness_trajectory=witnesses if path_ok else None,
            extra={"conflict_pull_m": pull, "top_frames": top, "lower_frames": lower},
        )
        if path_ok:
            scored.append(problem)
        elif len(appendix) < 3:
            problem["problem_id"] = f"{task['name']}_reject_{len(appendix):03d}"
            problem["reachable"] = False
            problem["appendix_reason"] = "conflict witness misses the top-task tolerance"
            appendix.append(problem)
    if len(scored) < count:
        raise RuntimeError(f"{task['id']} generated only {len(scored)} feasible conflict problems")
    return scored, appendix


def generate_carry(task: dict, seed: int, count: int) -> tuple[list, list]:
    judge = Judge(task["robot"])
    home = home_configuration_pin(judge.spec)
    rng = np.random.default_rng(seed)
    frames = list(task["frames"])
    scored: list = []
    appendix: list = []
    attempts = 0
    while len(scored) < count and attempts < count * 20:
        attempts += 1
        start = _sample_free(judge, rng, home)
        start_targets = _targets_from_q(judge, start, frames)
        if not _judge_ok(judge, task, start, start_targets):
            continue
        travel = 0.08
        witnesses = None
        stored = None
        last_waypoints = None
        reason = "carry witness misses the judge tolerance"
        for scale in (1.0, 0.6, 0.4):
            waypoints = {key: [] for key in frames}
            path = [start.copy()]
            path_ok = True
            for step in range(TRACK_STEPS):
                delta = travel * scale * step / (TRACK_STEPS - 1)
                targets = {}
                for key in frames:
                    mat = np.asarray(start_targets[key], dtype=float).reshape(4, 4).copy()
                    mat[0, 3] += delta
                    targets[key] = _pose_list(mat)
                    waypoints[key].append(targets[key])
                if step == 0:
                    continue
                witness = _solve_witness(judge, path[-1], targets, frames)
                if not _judge_ok(judge, task, witness, targets):
                    path_ok = False
                    reason = "carry witness misses the judge tolerance"
                    break
                if _velocity_ratio(judge, path[-1], witness) > WITNESS_VELOCITY_SCALE:
                    path_ok = False
                    reason = "carry witness exceeds 0.5x the URDF velocity limits"
                    break
                path.append(witness)
            last_waypoints = waypoints
            if path_ok:
                witnesses = path
                stored = waypoints
                break
        if stored is None:
            # Keep the full Cartesian carry path even when the witness IK fails
            # partway. A missing waypoint list would score the reject as a hold.
            stored = {key: [] for key in frames}
            for step in range(TRACK_STEPS):
                delta = travel * step / (TRACK_STEPS - 1)
                for key in frames:
                    mat = np.asarray(start_targets[key], dtype=float).reshape(4, 4).copy()
                    mat[0, 3] += delta
                    stored[key].append(_pose_list(mat))
            del last_waypoints
        final_targets = (
            {key: stored[key][-1] for key in frames} if stored is not None else start_targets
        )
        problem = _problem(
            f"{task['name']}_{len(scored):03d}",
            start,
            witnesses[-1] if witnesses is not None else start,
            final_targets,
            waypoints=stored,
            witness_trajectory=witnesses,
        )
        if witnesses is not None:
            scored.append(problem)
        elif len(appendix) < 3:
            problem["problem_id"] = f"{task['name']}_reject_{len(appendix):03d}"
            problem["reachable"] = False
            problem["appendix_reason"] = reason
            appendix.append(problem)
    if len(scored) < count:
        raise RuntimeError(f"{task['id']} generated only {len(scored)} feasible carries")
    return scored, appendix


def generate_limits(task: dict, seed: int, count: int) -> tuple[list, list]:
    judge = Judge("panda")
    home = home_configuration_pin(judge.spec)
    rng = np.random.default_rng(seed)
    scored, appendix = generate_reach(task, seed, count, warm=False, near_limit=True)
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
    if kind == "bimanual":
        scored, appendix = generate_carry(task, seed, track_count)
    elif kind == "tracking":
        scored, appendix = generate_cartesian_tracking(task, seed, track_count)
    elif kind == "limits":
        scored, appendix = generate_limits(task, seed, count)
    elif task["id"] == "wholebody/g1-hold-posture-v1":
        scored, appendix = generate_hold(task, seed, count)
    elif task["id"] == "wholebody/g1-conflict-v1":
        scored, appendix = generate_conflict(task, seed, count)
    elif task["id"] == "wholebody/g1-bimanual-v1":
        scored, appendix = generate_wholebody(task, seed, count)
    elif task.get("mode") == "tracking" and task["robot"] == "g1":
        scored, appendix = generate_wholebody(task, seed, count)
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
        if payload["task"].startswith("tracking/panda-"):
            task = load_task_yaml(path)
            lengths = [
                len(problem["waypoints"]["ee"]) for problem in payload["problems"]
            ]
            task["max_steps"] = int(max(lengths))
            path.write_text(yaml.safe_dump(task, sort_keys=False))
        print(
            f"{payload['task']}: scored {len(payload['problems'])} "
            f"appendix {len(payload['appendix'])} -> {out.name}",
            flush=True,
        )


if __name__ == "__main__":
    main()
