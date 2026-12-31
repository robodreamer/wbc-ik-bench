"""mink adapter. Loads the canonical MJCF."""

from __future__ import annotations

import numpy as np

from wbc_ik_bench.adapters.base import AdapterNotAvailable, RobotSpec, StepResult, TaskSpec
from wbc_ik_bench.adapters.common import CpuAdapterBase, as_pose_targets
from wbc_ik_bench.robot import mjcf_q_to_pin, pin_q_to_mjcf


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
        self.configuration = self.mink.Configuration(self.model)
        settings = config.get("settings", "recommended")
        tune = config.get("tune") or {}
        posture_cost = float(tune.get("posture_cost", 1e-2 if settings == "recommended" else 5e-3))
        top_weight = float(config.get("top_weight", 1.0))
        lower_weight = float(config.get("lower_weight", 1.0))
        self.frame_tasks = {}
        mj_frames = robot.extra.get("mjcf_ee_frames") or robot.ee_frames
        for key in task.frames:
            body = mj_frames.get(key, robot.ee_frames.get(key, key))
            weight = lower_weight if "foot" in key else top_weight
            self.frame_tasks[key] = self.mink.FrameTask(
                body, "body", position_cost=weight, orientation_cost=weight
            )
        self.posture = self.mink.PostureTask(self.model, cost=posture_cost)
        self.limits = [
            self.mink.ConfigurationLimit(self.model),
            self.mink.VelocityLimit(
                self.model,
                {
                    self.mujoco.mj_id2name(self.model, self.mujoco.mjtObj.mjOBJ_JOINT, i): 10.0
                    for i in range(self.model.njnt)
                    if self.model.jnt_type[i] != self.mujoco.mjtJoint.mjJNT_FREE
                },
            ),
        ]

    def reset(self, q0: np.ndarray) -> None:
        super().reset(q0)
        assert self.robot is not None
        q_mj = pin_q_to_mjcf(self.q, self.robot.floating_base)
        self.configuration.update(q_mj)
        self.posture.set_target_from_configuration(self.configuration)

    def step(self, q: np.ndarray, targets: dict[str, np.ndarray], dt: float) -> StepResult:
        assert self.robot is not None
        q_mj = pin_q_to_mjcf(np.asarray(q, dtype=float), self.robot.floating_base)
        self.configuration.update(q_mj)
        poses = as_pose_targets(targets)
        tasks = [self.posture]
        for key, pose in poses.items():
            task = self.frame_tasks.get(key)
            if task is None:
                continue
            task.set_target(self.mink.SE3.from_matrix(pose))
            tasks.append(task)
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
        q_next = mjcf_q_to_pin(self.configuration.q, self.robot.floating_base)
        return StepResult(
            q_next=q_next, solver_status="ok", extras={"bare_solve_time_s": solve_time}
        )

    def capabilities(self) -> dict:
        return {
            "priorities": False,
            "collision": True,
            "limits": True,
            "batch": False,
            "qp_solver": self.qp_solver,
        }
