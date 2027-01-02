"""Shared adapter helpers."""

from __future__ import annotations

from typing import Any

import numpy as np

from wbc_ik_bench.adapters.base import BatchResult, RobotSpec, TaskSpec


def as_pose_targets(targets: dict[str, np.ndarray]) -> dict[str, np.ndarray]:
    poses = {}
    for key, value in targets.items():
        array = np.asarray(value, dtype=float)
        if array.shape == (4, 4):
            poses[key] = array
            continue
        from wbc_ik_bench.judge import pose_from_target

        pos, rot = pose_from_target(array)
        mat = np.eye(4)
        mat[:3, :3] = rot
        mat[:3, 3] = pos
        poses[key] = mat
    return poses


def rotation_to_wxyz(rotation: np.ndarray) -> np.ndarray:
    # Robust enough for adapter I/O; judge uses geodesic error, not this conversion.
    m = np.asarray(rotation, dtype=float)
    t = np.trace(m)
    if t > 0:
        s = 0.5 / np.sqrt(t + 1.0)
        w = 0.25 / s
        x = (m[2, 1] - m[1, 2]) * s
        y = (m[0, 2] - m[2, 0]) * s
        z = (m[1, 0] - m[0, 1]) * s
    elif m[0, 0] > m[1, 1] and m[0, 0] > m[2, 2]:
        s = 2.0 * np.sqrt(1.0 + m[0, 0] - m[1, 1] - m[2, 2])
        w = (m[2, 1] - m[1, 2]) / s
        x = 0.25 * s
        y = (m[0, 1] + m[1, 0]) / s
        z = (m[0, 2] + m[2, 0]) / s
    elif m[1, 1] > m[2, 2]:
        s = 2.0 * np.sqrt(1.0 + m[1, 1] - m[0, 0] - m[2, 2])
        w = (m[0, 2] - m[2, 0]) / s
        x = (m[0, 1] + m[1, 0]) / s
        y = 0.25 * s
        z = (m[1, 2] + m[2, 1]) / s
    else:
        s = 2.0 * np.sqrt(1.0 + m[2, 2] - m[0, 0] - m[1, 1])
        w = (m[1, 0] - m[0, 1]) / s
        x = (m[0, 2] + m[2, 0]) / s
        y = (m[1, 2] + m[2, 1]) / s
        z = 0.25 * s
    quat = np.array([w, x, y, z], dtype=float)
    return quat / np.linalg.norm(quat)


def load_pin_model(robot: RobotSpec):
    import pinocchio as pin

    if robot.extra.get("urdf_needs_freeflyer") or robot.floating_base:
        model = pin.buildModelFromUrdf(robot.urdf_path, pin.JointModelFreeFlyer())
    else:
        model = pin.buildModelFromUrdf(robot.urdf_path)
    return pin, model, model.createData()


class CpuAdapterBase:
    name = "base"
    version = "0"
    device = "cpu"
    qp_solver = "none"

    def __init__(self) -> None:
        self.robot: RobotSpec | None = None
        self.task: TaskSpec | None = None
        self.config: dict[str, Any] = {}
        self.q = None

    def reset(self, q0: np.ndarray) -> None:
        self.q = np.asarray(q0, dtype=float).reshape(-1).copy()

    def solve_batch(self, q0: np.ndarray, targets: dict, dt: float) -> BatchResult:
        raise NotImplementedError(f"{self.name} CPU adapter has no batch path")

    def capabilities(self) -> dict:
        return {
            "priorities": False,
            "collision": False,
            "limits": True,
            "com_support": False,
            "com_constraint": "none",
            "batch": False,
            "qp_solver": self.qp_solver,
        }


# Fixed conflict mapping for weighted solvers. Not tuned per solver or task.
CONFLICT_LOWER_WEIGHT = 0.01


def frame_weight(task: TaskSpec, key: str, top_weight: float, lower_weight: float) -> float:
    """Return the pose weight for one scored frame.

    Conflict tasks name a top set and a lower set. Other tasks keep the
    existing foot-versus-hand split used by the Pareto sweep.
    """

    priority = (task.extra or {}).get("priority") or {}
    top = set(priority.get("top") or [])
    lower = set(priority.get("lower") or [])
    if top or lower:
        if key in lower:
            return float(lower_weight)
        if key in top:
            return float(top_weight)
    if "foot" in key:
        return float(lower_weight)
    return float(top_weight)
