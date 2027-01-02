"""PlaCo adapter. Loads the canonical URDF."""

from __future__ import annotations

import numpy as np

from wbc_ik_bench.adapters.base import AdapterNotAvailable, RobotSpec, StepResult, TaskSpec
from wbc_ik_bench.adapters.common import CpuAdapterBase, as_pose_targets, load_pin_model
from wbc_ik_bench.support import support_box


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
        # PlaCo regularization docs: joints task posture weight 1e-6.
        # The PlaCo examples posture weight is 1e-5. 1e-2 holds the arm short of the target.
        # The first labeled run's 1e-2 remains available as placo_posture=legacy.
        if config.get("placo_posture") == "legacy":
            default_posture = 1e-2
            posture_source = "legacy adapter value from the first labeled run"
        elif settings == "recommended":
            default_posture = 1e-6
            posture_source = (
                "https://placo.readthedocs.io/en/stable/kinematics/regularization.html "
                "posture joints task weight 1e-6"
            )
        else:
            default_posture = 1e-5
            posture_source = "placo-examples kinematics example posture weight 1e-5"
        posture_weight = float(tune.get("posture_weight", default_posture))
        self.resolved = {
            "frame_weight": frame_weight,
            "posture_weight": posture_weight,
            "posture_source": posture_source,
            "velocity_limits": "URDF, solver.enable_velocity_limits(True)",
        }
        self.config["resolved"] = self.resolved
        hard_feet = config.get("placo_split", "hard_feet") == "hard_feet"
        priority = (task.extra or {}).get("priority") or {}
        top_frames = set(priority.get("top") or [])
        self.frame_tasks = {}
        for key in task.frames:
            frame = robot.ee_frames.get(key, key)
            handle = self.solver.add_frame_task(frame, np.eye(4))
            if top_frames:
                kind = "hard" if key in top_frames else "soft"
            else:
                kind = "hard" if hard_feet and "foot" in key else "soft"
            handle.configure(key, kind, frame_weight)
            self.frame_tasks[key] = handle
        self.posture = self.solver.add_joints_task()
        self.posture.configure("posture", "soft", posture_weight)
        if task.constraints.get("collision"):
            self.solver.add_avoid_self_collisions_constraint()
        self.com_constraint = None
        self._pin = None
        self._pin_model = None
        self._pin_data = None
        if task.constraints.get("com_support") and robot.name == "g1":
            # Same axis-aligned support box the judge uses, expanded by 6 cm.
            self._pin, self._pin_model, self._pin_data = load_pin_model(robot)
            home = np.asarray(robot.home_q, dtype=float)
            _lo, _hi, polygon = support_box(self._pin, self._pin_model, self._pin_data, home)
            self.com_constraint = self.solver.add_com_polygon_constraint(
                [row for row in polygon], 0.0
            )
            # PlaCo defaults this polygon to soft. The library supports hard.
            self.com_constraint.configure("com_support", "hard")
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
        # Rebuild the solver so a discardable warmup step cannot leak internal
        # state into the measured run.
        if self.robot is not None and self.task is not None:
            self.load(self.robot, self.task, self.config)
        super().reset(q0)
        self._apply_q(self.q)
        joints = {}
        assert self.robot is not None
        # Keep a posture near the start configuration.
        names = list(self.wrapper.joint_names())
        for name in names:
            joints[name] = float(self.wrapper.get_joint(name))
        self.posture.set_joints(joints)
        self._update_com_polygon(self.q)

    def step(self, q: np.ndarray, targets: dict[str, np.ndarray], dt: float) -> StepResult:
        import time

        self.solver.dt = float(dt)
        self._apply_q(q)
        poses = as_pose_targets(targets)
        for key, pose in poses.items():
            handle = self.frame_tasks.get(key)
            if handle is None:
                continue
            handle.T_world_frame = pose
        self._update_com_polygon(np.asarray(q, dtype=float))
        try:
            t0 = time.perf_counter()
            self.solver.solve(True)
            bare = time.perf_counter() - t0
        except Exception as exc:  # noqa: BLE001
            return StepResult(q_next=np.asarray(q, dtype=float), solver_status=f"fail:{exc}")
        return StepResult(
            q_next=self._read_q(),
            solver_status="ok",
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

    def _update_com_polygon(self, q: np.ndarray) -> None:
        if self.com_constraint is None or self._pin is None:
            return
        _lo, _hi, polygon = support_box(self._pin, self._pin_model, self._pin_data, q)
        self.com_constraint.polygon = [row for row in polygon]
