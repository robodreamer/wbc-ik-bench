"""PyRoki CPU adapter. One-shot nonlinear least squares, not a QP-WBC stepper.

JIT is compiled once per (robot, target shape) in ``warmup``, outside the
timed solve. G1 solves optimize the floating base and start from ``q0``.
"""

from __future__ import annotations

import time

import numpy as np

from wbc_ik_bench.adapters.base import AdapterNotAvailable, RobotSpec, StepResult, TaskSpec
from wbc_ik_bench.adapters.common import (
    CpuAdapterBase,
    as_pose_targets,
    load_pin_model,
    rotation_to_wxyz,
)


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
        self.jit_by_task: dict[str, float] = {}
        self._warmed: set[tuple] = set()

    def load(self, robot: RobotSpec, task: TaskSpec, config: dict) -> None:
        self.robot = robot
        self.task = task
        self.config = config
        urdf = self.yourdfpy.URDF.load(robot.urdf_path)
        self.pk_robot = self.pk.Robot.from_urdf(urdf)
        self.actuated_names = list(self.pk_robot.joints.actuated_names)
        _, self.pin_model, _ = load_pin_model(robot)
        settings = config.get("settings", "recommended")
        tune = config.get("tune") or {}
        self.pos_weight = float(tune.get("pos_weight", 50.0 if settings == "recommended" else 80.0))
        self.ori_weight = 10.0 if settings == "recommended" else 20.0
        self.top_weight = float(config.get("top_weight", 1.0))
        self.pos_weight *= self.top_weight
        # No posture / rest cost in the recommended single-shot row.
        self.rest_weight = float(tune.get("rest_weight", 0.0))
        self.resolved = {
            "pos_weight": self.pos_weight,
            "ori_weight": self.ori_weight,
            "rest_weight": self.rest_weight,
            "posture_source": "no rest cost in the recommended PyRoki IK row",
            "floating_base": bool(robot.floating_base),
        }
        self.config["resolved"] = self.resolved
        self._q_index = self._joint_q_indices()

    def _joint_q_indices(self) -> list[int]:
        indices = []
        for name in self.actuated_names:
            if not self.pin_model.existJointName(name):
                indices.append(-1)
                continue
            joint_id = self.pin_model.getJointId(name)
            indices.append(int(self.pin_model.idx_qs[joint_id]))
        return indices

    def _q_to_actuated(self, q: np.ndarray) -> np.ndarray:
        q = np.asarray(q, dtype=float).reshape(-1)
        out = np.zeros(len(self.actuated_names))
        for i, idx in enumerate(self._q_index):
            if 0 <= idx < q.size:
                out[i] = q[idx]
        return out

    def _actuated_to_q(self, cfg: np.ndarray, q_template: np.ndarray) -> np.ndarray:
        q = np.asarray(q_template, dtype=float).copy()
        cfg = np.asarray(cfg, dtype=float).reshape(-1)
        for i, idx in enumerate(self._q_index):
            if 0 <= idx < q.size and i < cfg.size:
                q[idx] = cfg[i]
        return q

    def _base_from_q(self, q: np.ndarray):
        q = np.asarray(q, dtype=float).reshape(-1)
        x, y, z, qx, qy, qz, qw = q[:7]
        return self.jaxlie.SE3.from_rotation_and_translation(
            self.jaxlie.SO3(self.jnp.array([qw, qx, qy, qz])),
            self.jnp.array([x, y, z]),
        )

    def _shape_key(self, targets: dict[str, np.ndarray]) -> tuple:
        assert self.robot is not None
        return (self.robot.name, tuple(sorted(targets)), bool(self.robot.floating_base))

    def warmup(self, q: np.ndarray, targets: dict[str, np.ndarray]) -> float:
        """Compile once per robot and target shape. Returns compile seconds."""

        key = self._shape_key(targets)
        task_id = "unknown"
        if self.task is not None:
            task_id = str(self.task.extra.get("id", self.task.name))
        if key in self._warmed:
            # Same robot and target shape: compile time belongs to the first task.
            self.jit_by_task.setdefault(task_id, 0.0)
            return 0.0
        t0 = time.perf_counter()
        self._solve_once(np.asarray(q, dtype=float), targets)
        elapsed = time.perf_counter() - t0
        self._warmed.add(key)
        self.jit_by_task[task_id] = elapsed
        self.jit_compile_time_s = elapsed
        return elapsed

    def _solve_once(
        self, q: np.ndarray, targets: dict[str, np.ndarray]
    ) -> tuple[np.ndarray, np.ndarray | None]:
        poses = as_pose_targets(targets)
        assert self.robot is not None
        q = np.asarray(q, dtype=float).reshape(-1)
        joint_var = self.pk_robot.joint_var_cls(0)
        costs = []
        base_var = None
        if self.robot.floating_base:
            base_var = self.jaxls.SE3Var(0)
        for key, pose in poses.items():
            frame = self.robot.ee_frames.get(key, key)
            if frame not in self.pk_robot.links.names:
                continue
            idx = self.pk_robot.links.names.index(frame)
            wxyz = rotation_to_wxyz(pose[:3, :3])
            target = self.jaxlie.SE3.from_rotation_and_translation(
                self.jaxlie.SO3(self.jnp.array(wxyz)),
                self.jnp.array(pose[:3, 3]),
            )
            if base_var is None:
                costs.append(
                    self.pk.costs.pose_cost_analytic_jac(
                        self.pk_robot,
                        joint_var,
                        target,
                        self.jnp.array(idx),
                        pos_weight=self.pos_weight,
                        ori_weight=self.ori_weight,
                    )
                )
            else:
                costs.append(
                    self.pk.costs.pose_cost_with_base(
                        self.pk_robot,
                        joint_var,
                        base_var,
                        target,
                        self.jnp.array(idx),
                        pos_weight=self.pos_weight,
                        ori_weight=self.ori_weight,
                    )
                )
        costs.append(self.pk.costs.limit_constraint(self.pk_robot, joint_var))
        variables = [joint_var] if base_var is None else [joint_var, base_var]
        initial = [joint_var.with_value(self.jnp.array(self._q_to_actuated(q)))]
        if base_var is not None:
            initial.append(base_var.with_value(self._base_from_q(q)))
        sol = (
            self.jaxls.LeastSquaresProblem(costs=costs, variables=variables)
            .analyze()
            .solve(
                initial_vals=self.jaxls.VarValues.make(initial),
                verbose=False,
                linear_solver="dense_cholesky",
            )
        )
        cfg = np.asarray(sol[joint_var], dtype=float)
        base = None
        if base_var is not None:
            base = np.asarray(sol[base_var].wxyz_xyz, dtype=float)
        return cfg, base

    def step(self, q: np.ndarray, targets: dict[str, np.ndarray], dt: float) -> StepResult:
        del dt
        q = np.asarray(q, dtype=float)
        t0 = time.perf_counter()
        try:
            cfg, base = self._solve_once(q, targets)
        except Exception as exc:  # noqa: BLE001
            return StepResult(q_next=q.reshape(-1), solver_status=f"fail:{exc}")
        elapsed = time.perf_counter() - t0
        q_next = self._actuated_to_q(cfg, q)
        if base is not None:
            # jaxlie stores wxyz_xyz. Pinocchio free flyer is xyz + xyzw.
            w, x, y, z = base[:4]
            q_next[0:3] = base[4:7]
            q_next[3:7] = np.array([x, y, z, w])
        return StepResult(
            q_next=q_next,
            solver_status="ok",
            extras={"bare_solve_time_s": elapsed, "solve_includes_jit": False},
        )

    def capabilities(self) -> dict:
        return {
            "priorities": False,
            "collision": False,
            "limits": True,
            "batch": True,
            "qp_solver": self.qp_solver,
            "category": "single_shot_ik",
        }
