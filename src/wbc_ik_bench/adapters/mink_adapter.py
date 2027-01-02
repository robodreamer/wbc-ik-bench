"""mink adapter. Loads the canonical MJCF."""

from __future__ import annotations

import numpy as np

from wbc_ik_bench.adapters.base import AdapterNotAvailable, RobotSpec, StepResult, TaskSpec
from wbc_ik_bench.adapters.common import (
    CONFLICT_LOWER_WEIGHT,
    CpuAdapterBase,
    as_pose_targets,
    frame_weight,
    load_pin_model,
)
from wbc_ik_bench.robot import mjcf_q_to_pin, pin_q_to_mjcf
from wbc_ik_bench.support import support_box

# Panda MJCF joint names differ from the URDF names that carry velocity limits.
_PANDA_MJCF_TO_PIN = {
    "joint1": "panda_joint1",
    "joint2": "panda_joint2",
    "joint3": "panda_joint3",
    "joint4": "panda_joint4",
    "joint5": "panda_joint5",
    "joint6": "panda_joint6",
    "joint7": "panda_joint7",
    "finger_joint1": "panda_finger_joint1",
    "finger_joint2": "panda_finger_joint2",
}


def _apply_urdf_position_limits(robot: RobotSpec, mj_model) -> None:
    """Mink reads position limits from the MJCF. Overwrite them with the URDF."""
    import mujoco

    _, model, _ = load_pin_model(robot)
    mapped = None
    if robot.extra.get("use_morphology_joint_map"):
        from wbc_ik_bench.morphology_gate import load_joint_map

        mapped = {
            item["mjcf"]: item for item in load_joint_map()["robots"][robot.name]["joints"]
        }
    for joint_id in range(mj_model.njnt):
        if mj_model.jnt_type[joint_id] == mujoco.mjtJoint.mjJNT_FREE:
            continue
        mj_name = mujoco.mj_id2name(mj_model, mujoco.mjtObj.mjOBJ_JOINT, joint_id)
        pin_name = mj_name
        sign = 1.0
        offset = 0.0
        if mapped is not None:
            item = mapped.get(mj_name)
            if item is None:
                continue
            pin_name = item["pin"]
            sign = float(item["sign"])
            offset = float(item["offset"])
        elif not model.existJointName(pin_name):
            pin_name = _PANDA_MJCF_TO_PIN.get(mj_name, mj_name)
        if not model.existJointName(pin_name):
            continue
        joint = model.joints[model.getJointId(pin_name)]
        if joint.nq != 1 or not mj_model.jnt_limited[joint_id]:
            continue
        lower = float(model.lowerPositionLimit[joint.idx_q])
        upper = float(model.upperPositionLimit[joint.idx_q])
        mapped_lower = sign * lower + offset
        mapped_upper = sign * upper + offset
        if mapped_lower > mapped_upper:
            mapped_lower, mapped_upper = mapped_upper, mapped_lower
        mj_model.jnt_range[joint_id] = (mapped_lower, mapped_upper)


def _urdf_velocity_limits(robot: RobotSpec, mj_model) -> dict[str, float]:
    import mujoco

    _, model, _ = load_pin_model(robot)
    pin_limits = {}
    for joint_id in range(1, model.njoints):
        idx_v = int(model.idx_vs[joint_id])
        pin_limits[str(model.names[joint_id])] = float(model.velocityLimit[idx_v])
    limits = {}
    for joint_id in range(mj_model.njnt):
        if mj_model.jnt_type[joint_id] == mujoco.mjtJoint.mjJNT_FREE:
            continue
        mj_name = mujoco.mj_id2name(mj_model, mujoco.mjtObj.mjOBJ_JOINT, joint_id)
        pin_name = _PANDA_MJCF_TO_PIN.get(mj_name, mj_name)
        limit = pin_limits.get(pin_name)
        if limit is None or not np.isfinite(limit) or limit <= 0:
            continue
        limits[mj_name] = float(limit)
    return limits


class MinkAdapter(CpuAdapterBase):
    name = "mink"
    device = "cpu"
    qp_solver = "daqp"

    def __init__(self) -> None:
        super().__init__()
        try:
            import mink
            import mujoco
        except ImportError as exc:
            raise AdapterNotAvailable(f"mink import failed: {exc}") from exc
        self.mink = mink
        self.mujoco = mujoco
        self.version = getattr(mink, "__version__", "1.5.0")

    def load(self, robot: RobotSpec, task: TaskSpec, config: dict) -> None:
        self.robot = robot
        self.task = task
        self.config = config
        self.qp_solver = str(config.get("qp_solver", "daqp"))
        self.model = self.mujoco.MjModel.from_xml_path(robot.mjcf_path)
        _apply_urdf_position_limits(robot, self.model)
        self.configuration = self.mink.Configuration(self.model)
        settings = config.get("settings", "recommended")
        tune = config.get("tune") or {}
        # mink examples/arm_panda.py and arm_iiwa.py use PostureTask cost 1e-2
        # against frame costs of 1.0. The tutorial's 0.1 is a stronger bias.
        posture_cost = float(tune.get("posture_cost", 1e-2 if settings == "recommended" else 1e-3))
        self.resolved = {
            "posture_cost": posture_cost,
            "posture_source": "https://github.com/kevinzakka/mink/blob/main/examples/arm_panda.py",
            "velocity_limits": "URDF velocity limits, not a uniform 10 rad/s",
        }
        self.config["resolved"] = self.resolved
        top_weight = float(config.get("top_weight", 1.0))
        lower_weight = float(config.get("lower_weight", 1.0))
        if (task.extra or {}).get("priority"):
            lower_weight = CONFLICT_LOWER_WEIGHT
        self.frame_tasks = {}
        mj_frames = robot.extra.get("mjcf_ee_frames") or robot.ee_frames
        for key in task.frames:
            body = mj_frames.get(key, robot.ee_frames.get(key, key))
            weight = frame_weight(task, key, top_weight, lower_weight)
            self.frame_tasks[key] = self.mink.FrameTask(
                body, "body", position_cost=weight, orientation_cost=weight
            )
        self.posture = self.mink.PostureTask(self.model, cost=posture_cost)
        self.limits = [
            self.mink.ConfigurationLimit(self.model),
            self.mink.VelocityLimit(self.model, _urdf_velocity_limits(robot, self.model)),
        ]
        self.com_task = None
        self.com_limit = None
        self._pin = None
        self._pin_model = None
        self._pin_data = None
        if task.constraints.get("com_support") and robot.name == "g1":
            # Mink has a hard support-polygon limit. Use that, not a soft CoM cost.
            self._pin, self._pin_model, self._pin_data = load_pin_model(robot)
            self.com_limit = self._support_limit(np.asarray(robot.home_q, dtype=float))
            self.limits.append(self.com_limit)

    def reset(self, q0: np.ndarray) -> None:
        super().reset(q0)
        assert self.robot is not None
        q_mj = pin_q_to_mjcf(self.q, self.robot.floating_base, self.robot.extra)
        self.configuration.update(q_mj)
        self.posture.set_target_from_configuration(self.configuration)

    def step(self, q: np.ndarray, targets: dict[str, np.ndarray], dt: float) -> StepResult:
        assert self.robot is not None
        q_mj = pin_q_to_mjcf(np.asarray(q, dtype=float), self.robot.floating_base, self.robot.extra)
        self.configuration.update(q_mj)
        poses = as_pose_targets(targets)
        tasks = [self.posture]
        for key, pose in poses.items():
            task = self.frame_tasks.get(key)
            if task is None:
                continue
            task.set_target(self.mink.SE3.from_matrix(pose))
            tasks.append(task)
        if self.com_limit is not None:
            self.com_limit = self._support_limit(np.asarray(q, dtype=float))
            self.limits[-1] = self.com_limit
        import time

        try:
            t0 = time.perf_counter()
            vel = self.mink.solve_ik(
                self.configuration, tasks, dt, self.qp_solver, limits=self.limits
            )
            solve_time = time.perf_counter() - t0
        except Exception as exc:  # noqa: BLE001
            return StepResult(q_next=np.asarray(q, dtype=float), solver_status=f"fail:{exc}")
        self.configuration.integrate_inplace(vel, dt)
        q_next = mjcf_q_to_pin(
            self.configuration.q, self.robot.floating_base, self.robot.extra
        )
        return StepResult(
            q_next=q_next, solver_status="ok", extras={"bare_solve_time_s": solve_time}
        )

    def capabilities(self) -> dict:
        return {
            "priorities": False,
            "collision": False,
            "limits": True,
            "com_support": True,
            "com_constraint": "hard",
            "batch": False,
            "qp_solver": self.qp_solver,
        }

    def _support_limit(self, q_pin: np.ndarray):
        _lo, _hi, polygon = support_box(self._pin, self._pin_model, self._pin_data, q_pin)
        return self.mink.SupportPolygonLimit.from_vertices(
            self.model,
            frame_name="world",
            frame_type="body",
            vertices=polygon,
            margin=0.0,
        )
