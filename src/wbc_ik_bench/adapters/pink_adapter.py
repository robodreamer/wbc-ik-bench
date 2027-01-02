"""pink adapter. Loads the canonical URDF through Pinocchio."""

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
from wbc_ik_bench.support import project_com_target, support_box


class PinkAdapter(CpuAdapterBase):
    name = "pink"
    device = "cpu"
    qp_solver = "quadprog"

    def __init__(self) -> None:
        super().__init__()
        try:
            import pink
            from pink.tasks import ComTask, FrameTask, PostureTask
        except ImportError as exc:
            raise AdapterNotAvailable(f"pink import failed: {exc}") from exc
        self.pink = pink
        self.FrameTask = FrameTask
        self.PostureTask = PostureTask
        self.ComTask = ComTask
        self.version = getattr(pink, "__version__", "unknown")

    def load(self, robot: RobotSpec, task: TaskSpec, config: dict) -> None:
        self.robot = robot
        self.task = task
        self.config = config
        self.qp_solver = str(config.get("qp_solver", "quadprog"))
        _, self.model, self.data = load_pin_model(robot)
        settings = config.get("settings", "recommended")
        tune = config.get("tune") or {}
        # pink examples/arm_ur3.py and the biped README use PostureTask cost 1e-3.
        posture_cost = float(tune.get("posture_cost", 1e-3 if settings == "recommended" else 1e-2))
        self.resolved = {
            "posture_cost": posture_cost,
            "posture_source": "https://github.com/stephane-caron/pink/blob/main/examples/arm_ur3.py",
            "velocity_limits": "URDF, pink.solve_ik default ConfigurationLimit and VelocityLimit",
        }
        self.config["resolved"] = self.resolved
        top_weight = float(config.get("top_weight", 1.0))
        lower_weight = float(config.get("lower_weight", 1.0))
        if (task.extra or {}).get("priority"):
            lower_weight = CONFLICT_LOWER_WEIGHT
        self.frame_tasks = {}
        for key in task.frames:
            frame = robot.ee_frames.get(key, key)
            weight = frame_weight(task, key, top_weight, lower_weight)
            self.frame_tasks[key] = self.FrameTask(
                frame, position_cost=weight, orientation_cost=weight
            )
        self.posture = self.PostureTask(cost=posture_cost)
        self.com_task = None
        if task.constraints.get("com_support") and robot.name == "g1":
            self.com_task = self.ComTask(cost=np.array([1.0, 1.0, 0.0]))

    def reset(self, q0: np.ndarray) -> None:
        super().reset(q0)
        self.configuration = self.pink.Configuration(self.model, self.data, self.q)
        self.posture.set_target(self.q)
        if self.com_task is not None:
            self._set_com_target(self.q)

    def step(self, q: np.ndarray, targets: dict[str, np.ndarray], dt: float) -> StepResult:
        self.configuration.update(np.asarray(q, dtype=float))
        poses = as_pose_targets(targets)
        tasks = [self.posture]
        for key, pose in poses.items():
            task = self.frame_tasks.get(key)
            if task is None:
                continue
            import pinocchio as pin

            task.set_target(pin.SE3(pose[:3, :3], pose[:3, 3]))
            tasks.append(task)
        if self.com_task is not None:
            self._set_com_target(np.asarray(q, dtype=float))
            tasks.append(self.com_task)
        import time

        try:
            t0 = time.perf_counter()
            velocity = self.pink.solve_ik(
                self.configuration, tasks, dt, solver=self.qp_solver
            )
            bare = time.perf_counter() - t0
        except Exception as exc:  # noqa: BLE001
            return StepResult(q_next=np.asarray(q, dtype=float), solver_status=f"fail:{exc}")
        self.configuration.integrate_inplace(velocity, dt)
        return StepResult(
            q_next=np.asarray(self.configuration.q, dtype=float).reshape(-1),
            solver_status="ok",
            extras={"bare_solve_time_s": bare},
        )

    def capabilities(self) -> dict:
        return {
            "priorities": False,
            "collision": False,
            "limits": True,
            "com_support": True,
            "com_constraint": "soft",
            "batch": False,
            "qp_solver": self.qp_solver,
        }

    def _set_com_target(self, q: np.ndarray) -> None:
        if self.com_task is None:
            return
        import pinocchio as pin

        lo, hi, _polygon = support_box(pin, self.model, self.data, q)
        com = np.asarray(pin.centerOfMass(self.model, self.data, q), dtype=float)
        self.com_task.set_target(project_com_target(com, lo, hi))
