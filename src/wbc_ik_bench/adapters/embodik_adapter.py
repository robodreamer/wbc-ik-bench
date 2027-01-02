"""EmbodiK adapter. EmbodiK is the author's library.

``solve_position_step`` treats position and orientation gains as rates:
velocity = gain * error. The library default gain is 1.0, which at dt=0.01
closes about 1% of the pose error per step. The recommended row sets both
gains to 1/dt so one step closes the full error, matching mink, pink, and DLS.
"""

from __future__ import annotations

import time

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
        dt = float(task.dt)
        # Rate gains. recommended closes the pose error in one dt.
        default_gain = (1.0 / dt) if settings == "recommended" else 1.0
        position_gain = float(tune.get("position_gain", default_gain))
        orientation_gain = float(tune.get("orientation_gain", default_gain))
        ik = self.embodik.IK(self.model, dt=dt)
        priority = (task.extra or {}).get("priority") or {}
        lower_frames = set(priority.get("lower") or [])
        for key in task.frames:
            frame = robot.ee_frames.get(key, key)
            ik.frame(
                key,
                frame,
                priority=1 if key in lower_frames else 0,
                weight=1.0,
                position_gain=position_gain,
                orientation_gain=orientation_gain,
            )
        posture_weight = None
        if task.constraints.get("posture", True) or task.constraints.get("hold_posture"):
            # QP posture weight, not a rate. 0.1 is the adapter default used
            # with the EmbodiK Python IK helper; it is recorded, not swept.
            posture_weight = float(
                tune.get("posture_weight", 0.1 if settings == "recommended" else 0.05)
            )
            ik.posture(q_ref=robot.home_q, weight=posture_weight, priority=10)
        if task.constraints.get("collision"):
            margin = float(task.constraints.get("collision_margin_m", 0.01))
            ik.avoid_collisions(min_distance=margin)
        solver = ik.solver
        if hasattr(solver, "enable_position_limits"):
            solver.enable_position_limits(True)
        if hasattr(solver, "enable_velocity_limits"):
            solver.enable_velocity_limits(True)
        self._com_enabled = False
        self._pin = None
        self._pin_model = None
        self._pin_data = None
        if task.constraints.get("com_support") and robot.name == "g1":
            from wbc_ik_bench.adapters.common import load_pin_model
            from wbc_ik_bench.support import support_box

            self._pin, self._pin_model, self._pin_data = load_pin_model(robot)
            _lo, _hi, polygon = support_box(
                self._pin, self._pin_model, self._pin_data, np.asarray(robot.home_q, dtype=float)
            )
            solver.configure_com_constraint(
                np.asfortranarray(polygon, dtype=np.float64), 0.0
            )
            self._com_enabled = True
        self.ik = ik
        self.resolved = {
            "position_gain": position_gain,
            "orientation_gain": orientation_gain,
            "gain_units": "1/s; velocity = gain * error",
            "gain_source": "per-step convention: gain = 1/dt so one step closes the error",
            "posture_weight": posture_weight,
            "posture_source": "EmbodiK IK.posture weight; recommended 0.1",
            "velocity_limits": "URDF, enable_velocity_limits(True)",
        }
        self.config["resolved"] = self.resolved

    def step(self, q: np.ndarray, targets: dict[str, np.ndarray], dt: float) -> StepResult:
        poses = as_pose_targets(targets)
        if self._com_enabled and self._pin is not None:
            from wbc_ik_bench.support import support_box

            _lo, _hi, polygon = support_box(
                self._pin, self._pin_model, self._pin_data, np.asarray(q, dtype=float)
            )
            self.ik.solver.configure_com_constraint(
                np.asfortranarray(polygon, dtype=np.float64), 0.0
            )
        t0 = time.perf_counter()
        result = self.ik.step(np.asarray(q, dtype=float), poses)
        bare = time.perf_counter() - t0
        status = "ok" if result.accepted else str(result.status)
        return StepResult(
            q_next=np.asarray(result.q, dtype=float).reshape(-1),
            solver_status=status,
            extras={"bare_solve_time_s": bare},
        )

    def capabilities(self) -> dict:
        return {
            "priorities": True,
            "collision": True,
            "limits": True,
            "com_support": True,
            "com_constraint": "hard",
            "batch": False,
            "qp_solver": self.qp_solver,
        }
