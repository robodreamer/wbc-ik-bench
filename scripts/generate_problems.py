#!/usr/bin/env python3
"""Generate seeded problem YAML files from canonical FK."""

from __future__ import annotations

import argparse
from pathlib import Path

import numpy as np
import yaml

from wbc_ik_bench.judge import Judge
from wbc_ik_bench.paths import PROBLEMS_DIR
from wbc_ik_bench.robot import home_configuration_pin


def _pose_list(mat: np.ndarray) -> list[float]:
    return np.asarray(mat, dtype=float).reshape(-1).tolist()


def _sample_panda(judge: Judge, rng: np.random.Generator) -> np.ndarray:
    spec = judge.spec
    q = home_configuration_pin(spec)
    lo = np.asarray(judge.model.lowerPositionLimit)
    hi = np.asarray(judge.model.upperPositionLimit)
    for i in range(7):
        q[i] = rng.uniform(lo[i] + 0.05, hi[i] - 0.05)
    q[7] = 0.04
    q[8] = 0.04
    return q


def generate_t1_panda(n: int, seed: int) -> dict:
    judge = Judge("panda")
    rng = np.random.default_rng(seed)
    home = home_configuration_pin(judge.spec)
    problems = []
    for i in range(n):
        q = _sample_panda(judge, rng)
        pose = judge.fk(q)["ee"]
        problems.append(
            {
                "problem_id": f"t1_panda_{i:03d}",
                "q0": home.tolist(),
                "q_sample": q.tolist(),
                "targets": {"ee": _pose_list(pose)},
                "reachable": True,
            }
        )
    return {"seed": seed, "robot": "panda", "problems": problems}


def generate_t1_g1(n: int, seed: int) -> dict:
    judge = Judge("g1")
    rng = np.random.default_rng(seed)
    home = home_configuration_pin(judge.spec)
    problems = []
    for i in range(n):
        q = home.copy()
        # Perturb left arm joints only: indices 22-28 in pin q after free flyer.
        for idx in range(22, 29):
            lo = judge.model.lowerPositionLimit[idx]
            hi = judge.model.upperPositionLimit[idx]
            q[idx] = rng.uniform(lo + 0.05, hi - 0.05)
        pose = judge.fk(q)["left_hand"]
        problems.append(
            {
                "problem_id": f"t1_g1_{i:03d}",
                "q0": home.tolist(),
                "q_sample": q.tolist(),
                "targets": {"left_hand": _pose_list(pose)},
                "reachable": True,
            }
        )
    return {"seed": seed, "robot": "g1", "problems": problems}


def generate_t2(conflict: bool, seed: int) -> dict:
    judge = Judge("g1")
    home = home_configuration_pin(judge.spec)
    poses = judge.fk(home)
    keys = ("left_hand", "right_hand", "left_foot", "right_foot")
    targets = {key: _pose_list(poses[key]) for key in keys}
    if conflict:
        left = np.asarray(targets["left_hand"], dtype=float).reshape(4, 4)
        left[1, 3] += 0.25
        targets["left_hand"] = _pose_list(left)
    return {
        "seed": seed,
        "robot": "g1",
        "problems": [
            {
                "problem_id": "t2_conflict" if conflict else "t2_hold",
                "q0": home.tolist(),
                "targets": targets,
                "reachable": not conflict,
            }
        ],
    }


def _circle_targets(
    center: np.ndarray, rot: np.ndarray, radius: float, n: int
) -> list[list[float]]:
    out = []
    for i in range(n):
        theta = 2.0 * np.pi * i / n
        mat = np.eye(4)
        mat[:3, :3] = rot
        mat[:3, 3] = center + np.array([radius * np.cos(theta), radius * np.sin(theta), 0.0])
        out.append(_pose_list(mat))
    return out


def generate_t3(kind: str, seed: int) -> dict:
    judge = Judge("panda")
    home = home_configuration_pin(judge.spec)
    pose = judge.fk(home)["ee"]
    center = pose[:3, 3].copy()
    rot = pose[:3, :3].copy()
    n = 100
    waypoints = []
    if kind == "circle":
        waypoints = _circle_targets(center, rot, 0.08, n)
    elif kind == "line":
        for i in range(n):
            mat = pose.copy()
            mat[0, 3] = center[0] + 0.12 * (i / (n - 1) - 0.5)
            waypoints.append(_pose_list(mat))
    elif kind == "figure8":
        for i in range(n):
            t = 2.0 * np.pi * i / n
            mat = pose.copy()
            mat[0, 3] = center[0] + 0.06 * np.sin(t)
            mat[1, 3] = center[1] + 0.06 * np.sin(t) * np.cos(t)
            waypoints.append(_pose_list(mat))
    else:
        raise ValueError(kind)
    return {
        "seed": seed,
        "robot": "panda",
        "problems": [
            {
                "problem_id": f"t3_{kind}",
                "q0": home.tolist(),
                "targets": {"ee": waypoints[0]},
                "waypoints": {"ee": waypoints},
                "reachable": True,
            }
        ],
    }


def generate_t4(seed: int) -> dict:
    judge = Judge("panda")
    home = home_configuration_pin(judge.spec)
    problems = []
    # Near full extension: stretch joints toward a long reach.
    q_ext = home.copy()
    q_ext[:7] = np.array([0.0, -0.2, 0.0, -0.2, 0.0, 1.6, 0.0])
    pose = judge.fk(q_ext)["ee"]
    problems.append(
        {
            "problem_id": "t4_extension",
            "q0": home.tolist(),
            "targets": {"ee": _pose_list(pose)},
            "reachable": True,
        }
    )
    # Near joint limits.
    q_lim = home.copy()
    q_lim[0] = judge.model.upperPositionLimit[0] - 0.02
    pose = judge.fk(q_lim)["ee"]
    problems.append(
        {
            "problem_id": "t4_joint_limit",
            "q0": home.tolist(),
            "targets": {"ee": _pose_list(pose)},
            "reachable": True,
        }
    )
    # Wrist singularity neighborhood.
    q_sing = home.copy()
    q_sing[5] = 0.0
    pose = judge.fk(q_sing)["ee"]
    problems.append(
        {
            "problem_id": "t4_wrist_singularity",
            "q0": home.tolist(),
            "targets": {"ee": _pose_list(pose)},
            "reachable": True,
        }
    )
    # Unreachable target 2 m above the home hand pose.
    unreachable = judge.fk(home)["ee"].copy()
    unreachable[2, 3] += 2.0
    problems.append(
        {
            "problem_id": "t4_unreachable",
            "q0": home.tolist(),
            "targets": {"ee": _pose_list(unreachable)},
            "reachable": False,
        }
    )
    return {"seed": seed, "robot": "panda", "problems": problems}


def generate_t5_panda(seed: int) -> dict:
    judge = Judge("panda")
    home = home_configuration_pin(judge.spec)
    q = home.copy()
    q[1] = -0.4
    pose = judge.fk(q)["ee"]
    return {
        "seed": seed,
        "robot": "panda",
        "scene": {
            "boxes": [
                {"name": "box_a", "pos": [0.45, 0.0, 0.25], "size": [0.06, 0.06, 0.25]},
            ]
        },
        "problems": [
            {
                "problem_id": "t5_panda_box",
                "q0": home.tolist(),
                "targets": {"ee": _pose_list(pose)},
                "reachable": True,
            }
        ],
    }


def generate_t5_g1(seed: int) -> dict:
    judge = Judge("g1")
    home = home_configuration_pin(judge.spec)
    q = home.copy()
    q[22] = 0.6
    q[29] = 0.6
    poses = judge.fk(q)
    return {
        "seed": seed,
        "robot": "g1",
        "problems": [
            {
                "problem_id": "t5_g1_arms",
                "q0": home.tolist(),
                "targets": {
                    "left_hand": _pose_list(poses["left_hand"]),
                    "right_hand": _pose_list(poses["right_hand"]),
                },
                "reachable": True,
            }
        ],
    }


def write_yaml(path: Path, payload: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(yaml.safe_dump(payload, sort_keys=False))


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--seed", type=int, default=0)
    parser.add_argument("--t1-count", type=int, default=8)
    parser.add_argument("--smoke", action="store_true", help="Tiny sets for CI")
    args = parser.parse_args()
    n = 3 if args.smoke else args.t1_count
    PROBLEMS_DIR.mkdir(parents=True, exist_ok=True)
    write_yaml(PROBLEMS_DIR / "t1_panda_reach.yaml", generate_t1_panda(n, args.seed))
    write_yaml(PROBLEMS_DIR / "t1_g1_arm_reach.yaml", generate_t1_g1(n, args.seed + 1))
    write_yaml(PROBLEMS_DIR / "t2_g1_wholebody.yaml", generate_t2(False, args.seed + 2))
    write_yaml(PROBLEMS_DIR / "t2_g1_conflict.yaml", generate_t2(True, args.seed + 3))
    write_yaml(PROBLEMS_DIR / "t3_panda_circle.yaml", generate_t3("circle", args.seed + 4))
    write_yaml(PROBLEMS_DIR / "t3_panda_line.yaml", generate_t3("line", args.seed + 5))
    write_yaml(PROBLEMS_DIR / "t3_panda_figure8.yaml", generate_t3("figure8", args.seed + 6))
    write_yaml(PROBLEMS_DIR / "t4_panda_limits.yaml", generate_t4(args.seed + 7))
    write_yaml(PROBLEMS_DIR / "t5_panda_boxes.yaml", generate_t5_panda(args.seed + 8))
    write_yaml(PROBLEMS_DIR / "t5_g1_self_collision.yaml", generate_t5_g1(args.seed + 9))
    print(f"wrote problem files under {PROBLEMS_DIR}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
