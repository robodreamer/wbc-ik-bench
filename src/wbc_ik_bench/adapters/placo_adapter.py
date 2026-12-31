"""PlaCo adapter. Loads the canonical URDF."""

from __future__ import annotations

import numpy as np

from wbc_ik_bench.adapters.base import AdapterNotAvailable, RobotSpec, StepResult, TaskSpec
from wbc_ik_bench.adapters.common import CpuAdapterBase, as_pose_targets


class PlacoAdapter(CpuAdapterBase):
    name = "placo"
    device = "cpu"
    qp_solver = "qpmad"

    def __init__(self) -> None:
        super().__init__()
        try:
            # Pinocchio must load before PlaCo in the same process. The reverse
            # order breaks Pinocchio's native module lookup.
            import pinocchio  # noqa: F401
            import placo
        except ImportError as exc:
            raise AdapterNotAvailable(f"placo import failed: {exc}") from exc
        self.placo = placo
        self.version = getattr(placo, "__version__", "0.13.0")

    def load(self, robot: RobotSpec, task: TaskSpec, config: dict) -> None:
        self.robot = robot
        self.task = task
        self.config = config
        self.wrapper = self.placo.RobotWrapper(robot.urdf_path)
        self.solver = self.placo.KinematicsSolver(self.wrapper)
        self.solver.dt = float(task.dt)
        self.solver.mask_fbase(not robot.floating_base)
        self.solver.enable_joint_limits(True)
        self.solver.enable_velocity_limits(True)
        settings = config.get("settings", "recommended")
        tune = config.get("tune") or {}
        frame_weight = 1.0
        posture_weight = float(
            tune.get("posture_weight", 1e-2 if settings == "recommended" else 5e-3)
        )
        hard_feet = config.get("placo_split", "hard_feet") == "hard_feet"
        self.frame_tasks = {}
        for key in task.frames:
            frame = robot.ee_frames.get(key, key)
            handle = self.solver.add_frame_task(frame, np.eye(4))
            kind = "hard" if hard_feet and "foot" in key else "soft"
            handle.configure(key, kind, frame_weight)
            self.frame_tasks[key] = handle
        self.posture = self.solver.add_joints_task()
        self.posture.configure("posture", "soft", posture_weight)
        if task.constraints.get("collision"):
            self.solver.add_avoid_self_collisions_constraint()
        if task.constraints.get("com_support") and robot.floating_base:
            # Soft CoM task toward the current support center is set on reset.
            self.com_task = self.solver.add_com_task(np.zeros(3))
            self.com_task.configure("com", "soft", 1.0)
        else:
            self.com_task = None

    def _apply_q(self, q: np.ndarray) -> None:
        q = np.asarray(q, dtype=float).reshape(-1)
        state_q = np.asarray(self.wrapper.state.q, dtype=float)
        if state_q.size == q.size:
            self.wrapper.state.q[:] = q
        elif state_q.size == q.size + 7:
            self.wrapper.state.q[:7] = np.array([0, 0, 0, 0, 0, 0, 1], dtype=float)
            self.wrapper.state.q[7:] = q
        else:
            raise ValueError(f"placo q size {state_q.size} incompatible with {q.size}")
        self.wrapper.update_kinematics()

    def _read_q(self) -> np.ndarray:
        state_q = np.asarray(self.wrapper.state.q, dtype=float).reshape(-1)
        assert self.robot is not None
        if self.robot.floating_base:
            return state_q.copy()
        if state_q.size == self.robot.nq + 7:
            return state_q[7:].copy()
        return state_q.copy()

    def reset(self, q0: np.ndarray) -> None:
        super().reset(q0)
        self._apply_q(self.q)
        joints = {}
        assert self.robot is not None
        # Keep a posture near the start configuration.
        names = list(self.wrapper.joint_names())
        for name in names:
            joints[name] = float(self.wrapper.get_joint(name))
        self.posture.set_joints(joints)
        if self.com_task is not None:
            self.com_task.target_world = np.asarray(self.wrapper.com_world(), dtype=float)

    def step(self, q: np.ndarray, targets: dict[str, np.ndarray], dt: float) -> StepResult:
        self.solver.dt = float(dt)
        self._apply_q(q)
        poses = as_pose_targets(targets)
        for key, pose in poses.items():
            handle = self.frame_tasks.get(key)
            if handle is None:
                continue
            handle.T_world_frame = pose
        try:
            self.solver.solve(True)
        except Exception as exc:  # noqa: BLE001
            return StepResult(q_next=np.asarray(q, dtype=float), solver_status=f"fail:{exc}")
        return StepResult(q_next=self._read_q(), solver_status="ok")

    def capabilities(self) -> dict:
        return {
            "priorities": True,
            "collision": True,
            "limits": True,
            "batch": False,
            "qp_solver": self.qp_solver,
        }
