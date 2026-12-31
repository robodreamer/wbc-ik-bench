#!/usr/bin/env python3
"""Offline multi-seed bounded least squares for best achievable pose error.

Writes ``best_achievable`` onto each problem in the requested YAML files.
The stored error is the independent judge position error of the best seed.
"""

from __future__ import annotations

import argparse

import numpy as np
import yaml
from scipy.optimize import least_squares

from wbc_ik_bench.judge import Judge, geodesic_orientation_error, pose_from_target
from wbc_ik_bench.paths import PROBLEMS_DIR


def _residual(judge: Judge, frame: str, target: np.ndarray, q: np.ndarray) -> np.ndarray:
    pose = judge.fk(q)[frame]
    target_pos, target_rot = pose_from_target(target)
    pos = pose[:3, 3] - target_pos
    # Rotation residual via the relative rotation vector.
    rel = pose[:3, :3].T @ target_rot
    angle = geodesic_orientation_error(pose[:3, :3], target_rot)
    if angle < 1e-12:
        rot = np.zeros(3)
    else:
        axis = np.array(
            [rel[2, 1] - rel[1, 2], rel[0, 2] - rel[2, 0], rel[1, 0] - rel[0, 1]]
        )
        norm = np.linalg.norm(axis)
        rot = axis * (angle / norm) if norm > 1e-12 else np.zeros(3)
    return np.concatenate([pos, 0.2 * rot])


def solve_problem(judge: Judge, problem: dict, frame: str, seeds: int, seed: int) -> dict:
    model = judge.model
    lo = np.asarray(model.lowerPositionLimit, dtype=float).copy()
    hi = np.asarray(model.upperPositionLimit, dtype=float).copy()
    q0 = np.asarray(problem["q0"], dtype=float)
    # Fingers stay at the problem value.
    free = [
        i
        for i in range(model.nq)
        if np.isfinite(lo[i]) and np.isfinite(hi[i]) and hi[i] > lo[i]
    ]
    if model.nq >= 9:
        free = [i for i in free if i < 7]
    target = np.asarray(problem["targets"]["ee"], dtype=float).reshape(4, 4)
    rng = np.random.default_rng(seed)
    best = None
    converged = 0

    def fun(x: np.ndarray) -> np.ndarray:
        q = q0.copy()
        q[free] = x
        return _residual(judge, frame, target, q)

    starts = [q0[free]]
    for _ in range(seeds):
        starts.append(rng.uniform(lo[free], hi[free]))
    for start in starts:
        result = least_squares(
            fun,
            start,
            bounds=(lo[free], hi[free]),
            xtol=1e-12,
            ftol=1e-12,
            gtol=1e-12,
            max_nfev=200,
        )
        q = q0.copy()
        q[free] = result.x
        scored = judge.score(
            q,
            {"ee": target},
            position_tol_m=0.001,
            orientation_tol_rad=0.01,
            constraints={"joint_limits": True, "velocity_limits": False},
            check_collision=False,
        )
        err = float(scored.pos_err_m["ee"])
        ori = float(scored.ori_err_rad["ee"])
        if err <= 0.001 and ori <= 0.01 and scored.joint_limit_violation <= 1e-9:
            converged += 1
        if best is None or err < best["pos_err_m"]:
            best = {
                "pos_err_m": err,
                "ori_err_rad": ori,
                "q": [float(v) for v in q],
            }
    assert best is not None
    best["seeds"] = seeds
    best["converged"] = converged
    best["method"] = "bounded least squares, random seeds plus the problem q0"
    return best


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--problems", nargs="+", default=["t1_panda_reach.yaml"])
    parser.add_argument("--seeds", type=int, default=302)
    parser.add_argument("--seed", type=int, default=0)
    args = parser.parse_args()
    judge = Judge("panda")
    frame = "ee"
    for name in args.problems:
        path = PROBLEMS_DIR / name
        data = yaml.safe_load(path.read_text())
        for problem in data["problems"]:
            best = solve_problem(judge, problem, frame, args.seeds, args.seed)
            problem["best_achievable"] = best
            print(
                f"{problem['problem_id']}: best {best['pos_err_m']*1000:.4f} mm, "
                f"converged {best['converged']}/{best['seeds']+1}",
                flush=True,
            )
        path.write_text(yaml.safe_dump(data, sort_keys=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
