"""PyRoki CPU adapter. One-shot nonlinear least squares, not a QP-WBC stepper.

The jaxls problem is analyzed once per (robot, target shape). Later solves reuse
that analyzed problem and pass new targets and the initial configuration as
array inputs. ``warmup`` is the only call that compiles. G1 solves optimize the
floating base and start from ``q0``.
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
            import jax
            import jax.numpy as jnp
            import jaxlie
            import jaxls
            import pyroki as pk
            import yourdfpy
        except ImportError as exc:
            raise AdapterNotAvailable(f"pyroki import failed: {exc}") from exc
        self.jax = jax
        self.jnp = jnp
        self.jaxlie = jaxlie
        self.jaxls = jaxls
        self.pk = pk
        self.yourdfpy = yourdfpy
        self.version = getattr(pk, "__version__", "0.0.0")
        self.jit_compile_time_s = 0.0
        self.jit_by_task: dict[str, float] = {}
        self._warmed: set[tuple] = set()
        self._problems: dict[tuple, dict] = {}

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
        # Reloading rebuilds this robot, so its analyzed problems are stale.
        # Other robots stay cached. Drop this robot's warmed keys so the next
        # warmup compiles outside the timed solve.
        self._problems = {
            key: value for key, value in self._problems.items() if key[0] != robot.name
        }
        self._warmed = {key for key in self._warmed if key[0] != robot.name}

    def _joint_q_indices(self) -> list[int]:
        indices = []
        for name in self.actuated_names:
            if not self.pin_model.existJointName(name):
                indices.append(-1)
                continue
            joint_id = self.pin_model.getJointId(name)
            indices.append(int(self.pin_model.idx_qs[joint_id]))
        self._q_nq = []
        for name in self.actuated_names:
            if not self.pin_model.existJointName(name):
                self._q_nq.append(1)
                continue
            joint_id = self.pin_model.getJointId(name)
            self._q_nq.append(int(self.pin_model.joints[joint_id].nq))
        return indices

    def _q_to_actuated(self, q: np.ndarray) -> np.ndarray:
        q = np.asarray(q, dtype=float).reshape(-1)
        out = np.zeros(len(self.actuated_names))
        for i, idx in enumerate(self._q_index):
            if not (0 <= idx < q.size):
                continue
            if self._q_nq[i] == 2 and idx + 1 < q.size:
                out[i] = float(np.arctan2(q[idx + 1], q[idx]))
            else:
                out[i] = q[idx]
        return out

    def _actuated_to_q(self, cfg: np.ndarray, q_template: np.ndarray) -> np.ndarray:
        q = np.asarray(q_template, dtype=float).copy()
        cfg = np.asarray(cfg, dtype=float).reshape(-1)
        for i, idx in enumerate(self._q_index):
            if not (0 <= idx < q.size and i < cfg.size):
                continue
            if self._q_nq[i] == 2 and idx + 1 < q.size:
                q[idx] = float(np.cos(cfg[i]))
                q[idx + 1] = float(np.sin(cfg[i]))
            else:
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

    def _joint_mask(self, frame: str):
        """Lock the other arm when a frame belongs to one side of a bimanual robot."""

        names = self.actuated_names
        if frame.startswith("left_") and any(name.startswith("right_") for name in names):
            mask = [0.0 if name.startswith("right_") else 1.0 for name in names]
            return self.jnp.asarray(mask)
        if frame.startswith("right_") and any(name.startswith("left_") for name in names):
            mask = [0.0 if name.startswith("left_") else 1.0 for name in names]
            return self.jnp.asarray(mask)
        return 1.0

    def _pose_keys(self, targets: dict[str, np.ndarray]) -> list[str]:
        assert self.robot is not None
        keys = []
        for key in sorted(targets):
            frame = self.robot.ee_frames.get(key, key)
            if frame in self.pk_robot.links.names:
                keys.append(key)
        return keys

    def _target_wxyz_xyz(self, pose: np.ndarray) -> np.ndarray:
        wxyz = rotation_to_wxyz(pose[:3, :3])
        return np.concatenate([wxyz, pose[:3, 3]]).astype(np.float32)

    def _build_problem(self, targets: dict[str, np.ndarray]) -> dict:
        assert self.robot is not None
        poses = as_pose_targets(targets)
        joint_var = self.pk_robot.joint_var_cls(0)
        base_var = self.jaxls.SE3Var(0) if self.robot.floating_base else None
        costs = []
        pose_keys = self._pose_keys(targets)
        for key in pose_keys:
            pose = poses[key]
            frame = self.robot.ee_frames.get(key, key)
            idx = self.pk_robot.links.names.index(frame)
            wxyz_xyz = self._target_wxyz_xyz(pose)
            target = self.jaxlie.SE3(self.jnp.asarray(wxyz_xyz))
            lower = set(((self.task.extra or {}).get("priority") or {}).get("lower") or [])
            scale = 0.01 if key in lower else 1.0
            if base_var is None:
                mask = self._joint_mask(frame)
                costs.append(
                    self.pk.costs.pose_cost_analytic_jac(
                        self.pk_robot,
                        joint_var,
                        target,
                        self.jnp.array(idx),
                        pos_weight=self.pos_weight * scale,
                        ori_weight=self.ori_weight * scale,
                        joint_mask=mask,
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
                        pos_weight=self.pos_weight * scale,
                        ori_weight=self.ori_weight * scale,
                    )
                )
        costs.append(self.pk.costs.limit_constraint(self.pk_robot, joint_var))
        variables = [joint_var] if base_var is None else [joint_var, base_var]
        analyzed = self.jaxls.LeastSquaresProblem(costs=costs, variables=variables).analyze()
        target_slot = self._find_target_slot(analyzed, pose_keys)
        return {
            "analyzed": analyzed,
            "joint_var": joint_var,
            "base_var": base_var,
            "pose_keys": pose_keys,
            "target_slot": target_slot,
        }

    def _find_target_slot(self, analyzed, pose_keys: list[str]) -> list[tuple[str, int, int]]:
        """Match each pose cost to its target by link index, not stacked-cost order.

        jaxls may reorder stacked costs between analyzes. Pairing targets by
        discovery order swaps the two hands and sends the solve more than a
        metre off the targets.
        """

        assert self.robot is not None
        n_poses = len(pose_keys)
        slots = []
        for cost_index, cost in enumerate(analyzed._stacked_costs):
            leaves = self.jax.tree.leaves(cost.args)
            target_leaf = None
            link_index = None
            for leaf_index, leaf in enumerate(leaves):
                shape = tuple(getattr(leaf, "shape", ()))
                if shape == (n_poses, 7) and n_poses > 1:
                    return [(pose_keys[0], cost_index, leaf_index)]
                if shape == (1, 7):
                    target_leaf = leaf_index
                # The link index is the int32 scalar stored after the target.
                # An earlier int32 scalar is the joint variable id, which can
                # also be a valid link index.
                if (
                    target_leaf is not None
                    and leaf_index > target_leaf
                    and shape == (1,)
                    and str(getattr(leaf, "dtype", "")) == "int32"
                ):
                    value = int(np.asarray(leaf).reshape(-1)[0])
                    if 0 <= value < len(self.pk_robot.links.names):
                        link_index = value
                        break
            if target_leaf is None or link_index is None:
                continue
            frame = self.pk_robot.links.names[link_index]
            matched = None
            for key in pose_keys:
                if self.robot.ee_frames.get(key, key) == frame:
                    matched = key
                    break
            if matched is None:
                continue
            slots.append((matched, cost_index, target_leaf))
        if len(slots) == n_poses and {key for key, _, _ in slots} == set(pose_keys):
            return slots
        raise RuntimeError("cached PyRoki problem has no target pose array")

    def _write_targets(self, entry: dict, targets: dict[str, np.ndarray]) -> None:
        poses = as_pose_targets(targets)
        analyzed = entry["analyzed"]
        costs = list(analyzed._stacked_costs)
        slots = entry["target_slot"]
        if len(slots) == 1 and len(entry["pose_keys"]) > 1:
            rows = [self._target_wxyz_xyz(poses[key]) for key in entry["pose_keys"]]
            writes = [(slots[0][1], slots[0][2], np.stack(rows, axis=0))]
        else:
            writes = []
            for key, cost_index, leaf_index in slots:
                row = self._target_wxyz_xyz(poses[key])
                writes.append((cost_index, leaf_index, row.reshape(1, 7)))
        for cost_index, leaf_index, value in writes:
            cost = costs[cost_index]
            leaves, treedef = self.jax.tree.flatten(cost.args)
            leaves[leaf_index] = self.jnp.asarray(value)
            new_args = self.jax.tree.unflatten(treedef, leaves)
            costs[cost_index] = _replace_args(cost, new_args)
        object.__setattr__(analyzed, "_stacked_costs", tuple(costs))

    def warmup(self, q: np.ndarray, targets: dict[str, np.ndarray]) -> float:
        """Compile once per robot and target shape. Returns compile seconds."""

        key = self._shape_key(targets)
        task_id = "unknown"
        if self.task is not None:
            task_id = str(self.task.extra.get("id", self.task.name))
        if key in self._warmed and key in self._problems:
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
        assert self.robot is not None
        q = np.asarray(q, dtype=float).reshape(-1)
        key = self._shape_key(targets)
        entry = self._problems.get(key)
        if entry is None:
            entry = self._build_problem(targets)
            self._problems[key] = entry
        else:
            # jaxls can restack costs between solves. Rematch targets by link
            # index on every solve so a stale slot cannot swap the hands.
            entry["target_slot"] = self._find_target_slot(
                entry["analyzed"], entry["pose_keys"]
            )
        self._write_targets(entry, targets)
        joint_var = entry["joint_var"]
        base_var = entry["base_var"]
        initial = [joint_var.with_value(self.jnp.array(self._q_to_actuated(q)))]
        if base_var is not None:
            initial.append(base_var.with_value(self._base_from_q(q)))
        sol = entry["analyzed"].solve(
            initial_vals=self.jaxls.VarValues.make(initial),
            verbose=False,
            linear_solver="dense_cholesky",
        )
        cfg = np.asarray(sol[joint_var], dtype=float)
        base = None
        if base_var is not None:
            base = np.asarray(sol[base_var].wxyz_xyz, dtype=float)
        return cfg, base

    def step(self, q: np.ndarray, targets: dict[str, np.ndarray], dt: float) -> StepResult:
        del dt
        q = np.asarray(q, dtype=float)
        key = self._shape_key(targets)
        compiled_here = key not in self._problems or key not in self._warmed
        t0 = time.perf_counter()
        try:
            cfg, base = self._solve_once(q, targets)
        except Exception as exc:  # noqa: BLE001
            return StepResult(q_next=q.reshape(-1), solver_status=f"fail:{exc}")
        elapsed = time.perf_counter() - t0
        if compiled_here:
            # A compile inside a timed solve is compile time, never hidden.
            task_id = "unknown"
            if self.task is not None:
                task_id = str(self.task.extra.get("id", self.task.name))
            self.jit_by_task[task_id] = self.jit_by_task.get(task_id, 0.0) + elapsed
            self.jit_compile_time_s += elapsed
            self._warmed.add(key)
        q_next = self._actuated_to_q(cfg, q)
        if base is not None:
            # jaxlie stores wxyz_xyz. Pinocchio free flyer is xyz + xyzw.
            w, x, y, z = base[:4]
            q_next[0:3] = base[4:7]
            q_next[3:7] = np.array([x, y, z, w])
        return StepResult(
            q_next=q_next,
            solver_status="ok",
            extras={
                "bare_solve_time_s": elapsed,
                "solve_includes_jit": compiled_here,
                "compile_time_s": elapsed if compiled_here else 0.0,
            },
        )

    def capabilities(self) -> dict:
        return {
            "priorities": False,
            "collision": False,
            "limits": True,
            "batch": True,
            "com_support": False,
            "com_constraint": "none",
            "qp_solver": self.qp_solver,
            "category": "single_shot_ik",
        }


def _replace_args(cost, new_args):
    """Return a copy of a jaxls analyzed cost with updated array arguments."""

    object.__setattr__(cost, "args", new_args)
    return cost
