"""PyRoki CPU adapter. One-shot nonlinear least squares, not a QP-WBC stepper."""

from __future__ import annotations

import time

import numpy as np

from wbc_ik_bench.adapters.base import AdapterNotAvailable, RobotSpec, StepResult, TaskSpec
from wbc_ik_bench.adapters.common import CpuAdapterBase, as_pose_targets, rotation_to_wxyz


class PyrokiAdapter(CpuAdapterBase):
    name = "pyroki"
    device = "cpu"
    qp_solver = "jaxls-dense_cholesky"

    def __init__(self) -> None:
        super().__init__()
        try:
            import jax.numpy as jnp
            import jaxlie
            import jaxls
            import pyroki as pk
            import yourdfpy
        except ImportError as exc:
            raise AdapterNotAvailable(f"pyroki import failed: {exc}") from exc
        self.jnp = jnp
        self.jaxlie = jaxlie
        self.jaxls = jaxls
        self.pk = pk
        self.yourdfpy = yourdfpy
        self.version = getattr(pk, "__version__", "0.0.0")
        self.jit_compile_time_s = 0.0

    def load(self, robot: RobotSpec, task: TaskSpec, config: dict) -> None:
        self.robot = robot
        self.task = task
        self.config = config
        urdf = self.yourdfpy.URDF.load(robot.urdf_path)
        self.pk_robot = self.pk.Robot.from_urdf(urdf)
        self.actuated_names = list(self.pk_robot.joints.actuated_names)
        settings = config.get("settings", "recommended")
        tune = config.get("tune") or {}
        self.pos_weight = float(tune.get("pos_weight", 50.0 if settings == "recommended" else 80.0))
        self.ori_weight = 10.0 if settings == "recommended" else 20.0
        self.top_weight = float(config.get("top_weight", 1.0))
        self.pos_weight *= self.top_weight
        self._compiled = False

    def _q_to_actuated(self, q: np.ndarray) -> np.ndarray:
        assert self.robot is not None
        q = np.asarray(q, dtype=float).reshape(-1)
        if self.robot.floating_base:
            joints = q[7:]
        else:
            joints = q
        # Map by order; pad or trim to actuated count.
        n = len(self.actuated_names)
        out = np.zeros(n)
        out[: min(n, joints.size)] = joints[: min(n, joints.size)]
        return out

    def _actuated_to_q(self, cfg: np.ndarray, q_template: np.ndarray) -> np.ndarray:
        assert self.robot is not None
        q = np.asarray(q_template, dtype=float).copy()
        cfg = np.asarray(cfg, dtype=float).reshape(-1)
        if self.robot.floating_base:
            n = min(cfg.size, q.size - 7)
            q[7 : 7 + n] = cfg[:n]
        else:
            n = min(cfg.size, q.size)
            q[:n] = cfg[:n]
            # Keep a locked second finger if PyRoki exposed only one finger joint.
            if q.size >= 9 and cfg.size == 8:
                q[8] = q[7]
        return q

    def _solve_once(self, targets: dict[str, np.ndarray]) -> np.ndarray:
        poses = as_pose_targets(targets)
        assert self.robot is not None
        joint_var = self.pk_robot.joint_var_cls(0)
        costs = []
        for key, pose in poses.items():
            frame = self.robot.ee_frames.get(key, key)
            if frame not in self.pk_robot.links.names:
                continue
            idx = self.pk_robot.links.names.index(frame)
            wxyz = rotation_to_wxyz(pose[:3, :3])
            costs.append(
                self.pk.costs.pose_cost_analytic_jac(
                    self.pk_robot,
                    joint_var,
                    self.jaxlie.SE3.from_rotation_and_translation(
                        self.jaxlie.SO3(self.jnp.array(wxyz)),
                        self.jnp.array(pose[:3, 3]),
                    ),
                    self.jnp.array(idx),
                    pos_weight=self.pos_weight,
                    ori_weight=self.ori_weight,
                )
            )
        costs.append(self.pk.costs.limit_constraint(self.pk_robot, joint_var))
        sol = (
            self.jaxls.LeastSquaresProblem(costs=costs, variables=[joint_var])
            .analyze()
            .solve(verbose=False, linear_solver="dense_cholesky")
        )
        return np.asarray(sol[joint_var], dtype=float)

    def step(self, q: np.ndarray, targets: dict[str, np.ndarray], dt: float) -> StepResult:
        del dt
        t0 = time.perf_counter()
        try:
            cfg = self._solve_once(targets)
        except Exception as exc:  # noqa: BLE001
            return StepResult(q_next=np.asarray(q, dtype=float), solver_status=f"fail:{exc}")
        elapsed = time.perf_counter() - t0
        if not self._compiled:
            self.jit_compile_time_s = elapsed
            self._compiled = True
        q_next = self._actuated_to_q(cfg, np.asarray(q, dtype=float))
        return StepResult(
            q_next=q_next,
            solver_status="ok",
            extras={"solve_includes_jit": not self._compiled},
        )

    def capabilities(self) -> dict:
        return {
            "priorities": False,
            "collision": True,
            "limits": True,
            "batch": True,
            "qp_solver": self.qp_solver,
            "category": "single_shot_ik",
        }
