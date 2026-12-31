"""EmbodiK adapter. EmbodiK is the author's library."""

from __future__ import annotations

import numpy as np

from wbc_ik_bench.adapters.base import AdapterNotAvailable, RobotSpec, StepResult, TaskSpec
from wbc_ik_bench.adapters.common import CpuAdapterBase, as_pose_targets


class EmbodiKAdapter(CpuAdapterBase):
    name = "embodik"
    device = "cpu"
    qp_solver = "embodik-native"

    def __init__(self) -> None:
        super().__init__()
        try:
            import embodik
        except ImportError as exc:
            raise AdapterNotAvailable(f"embodik import failed: {exc}") from exc
        self.embodik = embodik
        self.version = getattr(embodik, "__version__", "unknown")

    def load(self, robot: RobotSpec, task: TaskSpec, config: dict) -> None:
        self.robot = robot
        self.task = task
        self.config = config
        self.model = self.embodik.load_robot(
            robot.urdf_path, floating_base=bool(robot.floating_base)
        )
        settings = config.get("settings", "recommended")
        tune = config.get("tune") or {}
        ik = self.embodik.IK(self.model, dt=float(task.dt))
        for key in task.frames:
            frame = robot.ee_frames.get(key, key)
            priority = 0
            ik.frame(key, frame, priority=priority, weight=1.0)
        if task.constraints.get("posture", True) or task.constraints.get("hold_posture"):
            posture_weight = float(
                tune.get("posture_weight", 0.1 if settings == "recommended" else 0.05)
            )
            ik.posture(q_ref=robot.home_q, weight=posture_weight, priority=10)
        if task.constraints.get("collision"):
            margin = float(task.constraints.get("collision_margin_m", 0.01))
            ik.avoid_collisions(min_distance=margin)
        self.ik = ik

    def step(self, q: np.ndarray, targets: dict[str, np.ndarray], dt: float) -> StepResult:
        poses = as_pose_targets(targets)
        result = self.ik.step(np.asarray(q, dtype=float), poses)
        status = "ok" if result.accepted else str(result.status)
        return StepResult(
            q_next=np.asarray(result.q, dtype=float).reshape(-1),
            solver_status=status,
        )

    def capabilities(self) -> dict:
        return {
            "priorities": True,
            "collision": True,
            "limits": True,
            "batch": False,
            "qp_solver": self.qp_solver,
        }
