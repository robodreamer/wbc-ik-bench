#!/usr/bin/env python3
"""Build warm-start T1 problems: q0 is the sample, target is 2 cm above it."""

from __future__ import annotations

import numpy as np
import yaml

from wbc_ik_bench.judge import Judge
from wbc_ik_bench.paths import PROBLEMS_DIR


def _pose_list(mat: np.ndarray) -> list[float]:
    return np.asarray(mat, dtype=float).reshape(-1).tolist()


def warm_from(src_name: str, robot: str, frame: str, out_name: str) -> None:
    src = yaml.safe_load((PROBLEMS_DIR / src_name).read_text())
    judge = Judge(robot)
    problems = []
    for item in src["problems"]:
        q = np.asarray(item["q_sample"], dtype=float)
        pose = judge.fk(q)[frame].copy()
        pose[2, 3] += 0.02
        problems.append(
            {
                "problem_id": item["problem_id"].replace("t1_", "warm_"),
                "q0": q.tolist(),
                "targets": {frame: _pose_list(pose)},
                "reachable": True,
            }
        )
    payload = {"seed": src.get("seed", 0), "robot": robot, "start": "warm", "problems": problems}
    (PROBLEMS_DIR / out_name).write_text(yaml.safe_dump(payload, sort_keys=False))


def main() -> int:
    warm_from("t1_panda_reach.yaml", "panda", "ee", "t1_panda_warm.yaml")
    warm_from("t1_g1_arm_reach.yaml", "g1", "left_hand", "t1_g1_warm.yaml")
    print("wrote warm-start problem files")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
