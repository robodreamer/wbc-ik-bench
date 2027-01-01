"""Template adapter. Copy this file to add a solver without editing the runner."""

from __future__ import annotations

import numpy as np

from wbc_ik_bench.adapters.base import RobotSpec, StepResult, TaskSpec
from wbc_ik_bench.adapters.common import CpuAdapterBase


class TemplateAdapter(CpuAdapterBase):
    name = "template"
    version = "0"
    device = "cpu"
    qp_solver = "none"

    def load(self, robot: RobotSpec, task: TaskSpec, config: dict) -> None:
        self.robot = robot
        self.task = task
        self.config = config

    def step(self, q: np.ndarray, targets: dict[str, np.ndarray], dt: float) -> StepResult:
        del targets, dt
        return StepResult(q_next=np.asarray(q, dtype=float).copy(), solver_status="template")

    def capabilities(self) -> dict:
        return {
            "priorities": False,
            "collision": False,
            "limits": False,
            "batch": False,
            "qp_solver": self.qp_solver,
        }
