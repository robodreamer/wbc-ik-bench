#!/usr/bin/env python3
"""Generate seeded morphology problems from URDF forward kinematics."""

from __future__ import annotations

import math

import numpy as np
import pinocchio as pin
import yaml

from wbc_ik_bench.paths import PROBLEMS_DIR
from wbc_ik_bench.robot import home_configuration_pin, load_robot_yaml

SEED = 0
N_PROBLEMS = 3


def _pose_list(model, data, frame: str) -> list[float]:
    placement = data.oMf[model.getFrameId(frame)]
    mat = np.eye(4)
    mat[:3, :3] = placement.rotation
    mat[:3, 3] = placement.translation
    return mat.reshape(-1).tolist()


def _fk(model, data, q, frames: dict[str, str]) -> dict[str, list[float]]:
    pin.forwardKinematics(model, data, q)
    pin.updateFramePlacements(model, data)
    return {key: _pose_list(model, data, frame) for key, frame in frames.items()}


def _sample(model, rng: np.random.Generator, home: np.ndarray, scale: float) -> np.ndarray:
    q = home.copy()
    for index in range(1, model.njoints):
        joint = model.joints[index]
        if joint.nq != 1:
            continue
        iq = int(joint.idx_q)
        lower = float(model.lowerPositionLimit[iq])
        upper = float(model.upperPositionLimit[iq])
        if not (math.isfinite(lower) and math.isfinite(upper) and upper > lower):
            continue
        span = upper - lower
        margin = min(0.05, 0.1 * span)
        target = float(rng.uniform(lower + margin, upper - margin))
        q[iq] = float(home[iq] + scale * (target - home[iq]))
        q[iq] = float(np.clip(q[iq], lower + margin, upper - margin))
    return q


def _write(name: str, payload: dict) -> None:
    path = PROBLEMS_DIR / name
    path.write_text(yaml.safe_dump(payload, sort_keys=False))
    print(path)


def generate_robot(robot: str, prefix: str, carry: bool) -> None:
    spec = load_robot_yaml(robot)
    model = pin.buildModelFromUrdf(spec["urdf_path"])
    data = model.createData()
    home = home_configuration_pin(spec)
    frames = dict(spec["ee_frames"])
    rng = np.random.default_rng(SEED)

    cold = []
    warm = []
    for index in range(N_PROBLEMS):
        q_cold = _sample(model, rng, home, 1.0)
        q_warm = _sample(model, rng, home, 0.35)
        q_goal = _sample(model, rng, home, 0.8)
        cold.append(
            {
                "problem_id": f"{prefix}_cold_{index:03d}",
                "q0": home.tolist(),
                "q_sample": q_cold.tolist(),
                "targets": _fk(model, data, q_cold, frames),
                "reachable": True,
            }
        )
        warm.append(
            {
                "problem_id": f"{prefix}_warm_{index:03d}",
                "q0": q_warm.tolist(),
                "q_sample": q_goal.tolist(),
                "targets": _fk(model, data, q_goal, frames),
                "reachable": True,
            }
        )
    _write(
        f"morphology_{prefix}_cold.yaml",
        {"seed": SEED, "robot": robot, "start": "cold", "problems": cold},
    )
    _write(
        f"morphology_{prefix}_warm.yaml",
        {"seed": SEED, "robot": robot, "start": "warm", "problems": warm},
    )
    if not carry:
        return
    pin.forwardKinematics(model, data, home)
    pin.updateFramePlacements(model, data)
    starts = {}
    for key, frame in frames.items():
        placement = data.oMf[model.getFrameId(frame)]
        mat = np.eye(4)
        mat[:3, :3] = placement.rotation
        mat[:3, 3] = placement.translation
        starts[key] = mat
    waypoints = {key: [] for key in frames}
    steps = 40
    for step in range(steps):
        delta = 0.08 * step / (steps - 1)
        for key, mat in starts.items():
            moved = mat.copy()
            moved[0, 3] += delta
            waypoints[key].append(moved.reshape(-1).tolist())
    final = {key: waypoints[key][-1] for key in frames}
    _write(
        f"morphology_{prefix}_carry.yaml",
        {
            "seed": SEED,
            "robot": robot,
            "problems": [
                {
                    "problem_id": f"{prefix}_carry_000",
                    "q0": home.tolist(),
                    "targets": final,
                    "waypoints": waypoints,
                    "reachable": True,
                }
            ],
        },
    )


def main() -> None:
    generate_robot("fr3_duo", "fr3", carry=True)
    generate_robot("yam", "yam", carry=False)
    generate_robot("rby1m", "rby1m", carry=False)
    generate_robot("rby1a", "rby1a", carry=False)


if __name__ == "__main__":
    main()
