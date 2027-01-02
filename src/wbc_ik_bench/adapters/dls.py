"""Pinocchio damped-least-squares / Levenberg-Marquardt floor baseline."""

from __future__ import annotations

import numpy as np

from wbc_ik_bench.adapters.base import RobotSpec, StepResult, TaskSpec
from wbc_ik_bench.adapters.common import (
    CpuAdapterBase,
    as_pose_targets,
    load_pin_model,
)
from wbc_ik_bench.support import com_outside_error, support_box


class DlsAdapter(CpuAdapterBase):
    name = "dls"
    version = "pinocchio-dls-lm"
    device = "cpu"
    qp_solver = "none"

    def load(self, robot: RobotSpec, task: TaskSpec, config: dict) -> None:
        self.robot = robot
        self.task = task
        self.config = config
        self.pin, self.model, self.data = load_pin_model(robot)
        settings = config.get("settings", "recommended")
        tune = config.get("tune") or {}
        self.damping = float(tune.get("damping", 1e-2 if settings == "recommended" else 1e-3))
        self.lm = True
        self.gain = 1.0

    def _frame_error(self, frame: str, target: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
        fid = self.model.getFrameId(frame)
        current = self.data.oMf[fid]
        desired = self.pin.SE3(target[:3, :3], target[:3, 3])
        error = self.pin.log6(current.actInv(desired)).vector
        jacobian = self.pin.getFrameJacobian(
            self.model, self.data, fid, self.pin.LOCAL
        )
        return error, jacobian

    def step(self, q: np.ndarray, targets: dict[str, np.ndarray], dt: float) -> StepResult:
        q = np.asarray(q, dtype=float).reshape(-1)
        poses = as_pose_targets(targets)
        self.pin.forwardKinematics(self.model, self.data, q)
        self.pin.updateFramePlacements(self.model, self.data)
        self.pin.computeJointJacobians(self.model, self.data, q)

        errors = []
        jacobians = []
        assert self.robot is not None
        for key, pose in poses.items():
            frame = self.robot.ee_frames.get(key, key)
            if not self.model.existFrame(frame):
                continue
            err, jac = self._frame_error(frame, pose)
            errors.append(err)
            jacobians.append(jac)
        if (
            self.task is not None
            and self.task.constraints.get("com_support")
            and self.robot is not None
            and self.robot.name == "g1"
        ):
            lo, hi, _polygon = support_box(self.pin, self.model, self.data, q)
            com = np.asarray(self.pin.centerOfMass(self.model, self.data, q), dtype=float)
            com_err = com_outside_error(com, lo, hi)
            if float(np.linalg.norm(com_err)) > 0.0:
                com_jac = np.asarray(self.pin.jacobianCenterOfMass(self.model, self.data, q))
                errors.append(com_err)
                jacobians.append(com_jac[:2, :])
        if not errors:
            return StepResult(q_next=q.copy(), solver_status="no_targets")

        err = np.concatenate(errors)
        jac = np.vstack(jacobians)
        import time

        t0 = time.perf_counter()
        hess = jac @ jac.T
        hess.flat[:: hess.shape[0] + 1] += self.damping
        try:
            dq = jac.T @ np.linalg.solve(hess, self.gain * err)
        except np.linalg.LinAlgError:
            return StepResult(q_next=q.copy(), solver_status="dls_failed")

        # dq is a configuration increment from J dq = e.
        # Limit the step by URDF velocity * dt. Do not clip q_next to joint limits.
        limits = np.asarray(self.model.velocityLimit, dtype=float)
        for i in range(min(len(dq), len(limits))):
            if np.isfinite(limits[i]) and limits[i] > 0:
                step_lim = limits[i] * dt
                if dq[i] > step_lim:
                    dq[i] = step_lim
                elif dq[i] < -step_lim:
                    dq[i] = -step_lim

        q_next = self.pin.integrate(self.model, q, dq)
        bare = time.perf_counter() - t0
        return StepResult(
            q_next=np.asarray(q_next, dtype=float),
            solver_status="ok",
            extras={"bare_solve_time_s": bare},
        )

    def capabilities(self) -> dict:
        caps = super().capabilities()
        caps.update(
            {
                "priorities": False,
                "collision": False,
                "limits": True,
                "com_support": True,
                "com_constraint": "soft",
            }
        )
        return caps
