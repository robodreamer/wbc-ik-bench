"""Independent judge: Pinocchio FK, shared tolerances, MuJoCo distances.

Libraries never grade their own output. Success requires every scored frame to
meet the shared position and orientation tolerances and every required
constraint check to pass.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

import numpy as np

from wbc_ik_bench.collision import load_allowed_pairs, load_primitives, min_sphere_distance
from wbc_ik_bench.robot import load_robot_yaml, pin_q_to_mjcf

# Shared success tolerance for joint limits (rad) and velocity limits
# (rad/s, or the model's velocity units). Raw violations are always recorded.
LIMIT_TOLERANCE = 1e-6


def _require_pin():
    import pinocchio as pin

    return pin


def _require_mujoco():
    import mujoco

    return mujoco


def geodesic_orientation_error(rotation_a: np.ndarray, rotation_b: np.ndarray) -> float:
    rel = rotation_a.T @ rotation_b
    cos = np.clip((np.trace(rel) - 1.0) * 0.5, -1.0, 1.0)
    return float(np.arccos(cos))


def pose_from_target(target: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    target = np.asarray(target, dtype=float)
    if target.shape == (4, 4):
        return target[:3, 3].copy(), target[:3, :3].copy()
    if target.shape == (7,):
        # xyz + wxyz
        pos = target[:3]
        w, x, y, z = target[3:]
        rot = np.array(
            [
                [1 - 2 * (y * y + z * z), 2 * (x * y - z * w), 2 * (x * z + y * w)],
                [2 * (x * y + z * w), 1 - 2 * (x * x + z * z), 2 * (y * z - x * w)],
                [2 * (x * z - y * w), 2 * (y * z + x * w), 1 - 2 * (x * x + y * y)],
            ]
        )
        return pos, rot
    raise ValueError(f"unsupported target shape {target.shape}")


@dataclass
class JudgeResult:
    pos_err_m: dict[str, float]
    ori_err_rad: dict[str, float]
    joint_limit_violation: float
    velocity_limit_violation: float
    min_collision_distance: float | None
    com_margin: float | None
    success: bool
    details: dict[str, Any] = field(default_factory=dict)


class Judge:
    """Score one configuration against a task's targets and constraints."""

    def __init__(self, robot_name: str):
        pin = _require_pin()
        self.pin = pin
        self.mujoco = None
        self.mj_model = None
        self.mj_data = None
        self.spec = load_robot_yaml(robot_name)
        self.robot_name = robot_name
        if self.spec.get("urdf_needs_freeflyer"):
            self.model = pin.buildModelFromUrdf(
                self.spec["urdf_path"], pin.JointModelFreeFlyer()
            )
        else:
            self.model = pin.buildModelFromUrdf(self.spec["urdf_path"])
        self.data = self.model.createData()
        self.frame_map = dict(self.spec["ee_frames"])
        self.primitives = load_primitives(robot_name)
        self.allowed_pairs = load_allowed_pairs(robot_name)

    def _ensure_mujoco(self) -> None:
        # Import MuJoCo only for collision checks. Importing it earlier changes
        # the PyRoki two-hand solve on the bimanual Rizon model.
        if self.mj_model is not None:
            return
        mujoco = _require_mujoco()
        self.mujoco = mujoco
        self.mj_model = mujoco.MjModel.from_xml_path(self.spec["mjcf_path"])
        self.mj_data = mujoco.MjData(self.mj_model)

    def fk(self, q_pin: np.ndarray) -> dict[str, np.ndarray]:
        q_pin = np.asarray(q_pin, dtype=float).reshape(-1)
        self.pin.forwardKinematics(self.model, self.data, q_pin)
        self.pin.updateFramePlacements(self.model, self.data)
        poses = {}
        for key, frame in self.frame_map.items():
            if not self.model.existFrame(frame):
                continue
            placement = self.data.oMf[self.model.getFrameId(frame)]
            mat = np.eye(4)
            mat[:3, :3] = placement.rotation
            mat[:3, 3] = placement.translation
            poses[key] = mat
        return poses

    def _joint_limit_violation(self, q_pin: np.ndarray) -> float:
        q_pin = np.asarray(q_pin, dtype=float).reshape(-1)
        violation = 0.0
        # Skip floating-base coordinates.
        start = 7 if self.spec["floating_base"] else 0
        lo = np.asarray(self.model.lowerPositionLimit, dtype=float)
        hi = np.asarray(self.model.upperPositionLimit, dtype=float)
        for i in range(start, min(len(q_pin), len(lo))):
            if np.isfinite(lo[i]):
                violation = max(violation, float(lo[i] - q_pin[i]))
            if np.isfinite(hi[i]):
                violation = max(violation, float(q_pin[i] - hi[i]))
        return max(0.0, violation)

    def _velocity_limit_violation(
        self, q_prev: np.ndarray | None, q_pin: np.ndarray, dt: float
    ) -> float:
        if q_prev is None or dt <= 0:
            return 0.0
        q_prev = np.asarray(q_prev, dtype=float).reshape(-1)
        q_pin = np.asarray(q_pin, dtype=float).reshape(-1)
        v = self.pin.difference(self.model, q_prev, q_pin) / dt
        limits = np.asarray(self.model.velocityLimit, dtype=float)
        violation = 0.0
        start = 6 if self.spec["floating_base"] else 0
        for i in range(start, min(len(v), len(limits))):
            if np.isfinite(limits[i]) and limits[i] > 0:
                violation = max(violation, float(abs(v[i]) - limits[i]))
        return max(0.0, violation)

    def _min_collision_distance(self, q_pin: np.ndarray) -> float | None:
        self._ensure_mujoco()
        mujoco = self.mujoco
        q_mj = pin_q_to_mjcf(q_pin, bool(self.spec["floating_base"]), self.spec)
        if q_mj.size != self.mj_model.nq:
            return None
        self.mj_data.qpos[:] = q_mj
        mujoco.mj_forward(self.mj_model, self.mj_data)
        if self.primitives:
            filtered = {}
            parents = {}
            for body_id in range(1, self.mj_model.nbody):
                name = mujoco.mj_id2name(self.mj_model, mujoco.mjtObj.mjOBJ_BODY, body_id)
                parent_id = int(self.mj_model.body_parentid[body_id])
                parent_name = (
                    mujoco.mj_id2name(self.mj_model, mujoco.mjtObj.mjOBJ_BODY, parent_id)
                    if parent_id > 0
                    else None
                )
                filtered[name] = np.asarray(self.mj_data.xpos[body_id], dtype=float)
                parents[name] = parent_name
            radii = {item["body"]: float(item["radius_m"]) for item in self.primitives}
            names = [name for name in filtered if name in radii]
            min_dist = np.inf
            for i, a in enumerate(names):
                for b in names[i + 1 :]:
                    if parents.get(a) == b or parents.get(b) == a:
                        continue
                    if tuple(sorted((a, b))) in self.allowed_pairs:
                        continue
                    dist = float(
                        np.linalg.norm(filtered[a] - filtered[b]) - radii[a] - radii[b]
                    )
                    if dist < min_dist:
                        min_dist = dist
            if np.isfinite(min_dist):
                return float(min_dist)
            return None
        return min_sphere_distance({}, self.primitives)

    def _com_margin(self, q_pin: np.ndarray) -> float | None:
        if self.robot_name != "g1":
            return None
        self.pin.forwardKinematics(self.model, self.data, q_pin)
        self.pin.updateFramePlacements(self.model, self.data)
        com = np.asarray(self.pin.centerOfMass(self.model, self.data, q_pin), dtype=float)
        feet = []
        for frame in ("left_ankle_roll_link", "right_ankle_roll_link"):
            if self.model.existFrame(frame):
                feet.append(self.data.oMf[self.model.getFrameId(frame)].translation[:2])
        if len(feet) < 2:
            return None
        feet_xy = np.vstack(feet)
        # Axis-aligned support box expanded by a 6 cm foot half-length.
        margin_xy = 0.06
        lo = feet_xy.min(axis=0) - margin_xy
        hi = feet_xy.max(axis=0) + margin_xy
        dx = min(com[0] - lo[0], hi[0] - com[0])
        dy = min(com[1] - lo[1], hi[1] - com[1])
        return float(min(dx, dy))

    def score(
        self,
        q_pin: np.ndarray,
        targets: dict[str, np.ndarray],
        *,
        position_tol_m: float,
        orientation_tol_rad: float,
        constraints: dict[str, Any] | None = None,
        q_prev: np.ndarray | None = None,
        dt: float = 0.01,
        check_collision: bool = True,
    ) -> JudgeResult:
        constraints = constraints or {}
        poses = self.fk(q_pin)
        pos_err: dict[str, float] = {}
        ori_err: dict[str, float] = {}
        frames_ok = True
        for key, target in targets.items():
            if key not in poses:
                frames_ok = False
                pos_err[key] = float("inf")
                ori_err[key] = float("inf")
                continue
            target_pos, target_rot = pose_from_target(np.asarray(target, dtype=float))
            pose = poses[key]
            pos_err[key] = float(np.linalg.norm(pose[:3, 3] - target_pos))
            ori_err[key] = geodesic_orientation_error(pose[:3, :3], target_rot)
            if pos_err[key] > position_tol_m or ori_err[key] > orientation_tol_rad:
                frames_ok = False

        joint_viol = self._joint_limit_violation(q_pin)
        vel_viol = self._velocity_limit_violation(q_prev, q_pin, dt)
        min_coll = self._min_collision_distance(q_pin) if check_collision else None
        com_margin = self._com_margin(q_pin)

        collision_required = bool(constraints.get("collision", False))
        collision_margin = float(constraints.get("collision_margin_m", 0.0))
        com_required = bool(constraints.get("com_support", False))
        limits_required = bool(constraints.get("joint_limits", True))
        vel_required = bool(constraints.get("velocity_limits", False))

        pose_ok = frames_ok
        if limits_required and joint_viol > LIMIT_TOLERANCE:
            pose_ok = False
        if vel_required and vel_viol > LIMIT_TOLERANCE:
            pose_ok = False
        # Collision keeps the 1e-9 m distance tolerance.
        if (
            collision_required
            and min_coll is not None
            and (collision_margin - min_coll) > 1e-9
        ):
            pose_ok = False
        balance_ok = com_margin is not None and com_margin >= 0.0
        success = pose_ok
        if com_required and not balance_ok:
            success = False

        return JudgeResult(
            pos_err_m=pos_err,
            ori_err_rad=ori_err,
            joint_limit_violation=joint_viol,
            velocity_limit_violation=vel_viol,
            min_collision_distance=min_coll,
            com_margin=com_margin,
            success=success,
            details={
                "frames_ok": frames_ok,
                "pose_ok": pose_ok,
                "balance_ok": balance_ok,
            },
        )
