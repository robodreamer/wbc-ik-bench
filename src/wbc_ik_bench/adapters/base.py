"""Adapter protocol. The runner owns timing, warm-up, and logging.

Adapters only translate targets and call the library. One process per library
environment is supported so conflicting dependencies stay isolated; the runner
and adapter communicate through files.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Protocol, runtime_checkable

import numpy as np


@dataclass
class RobotSpec:
    """Canonical robot description shared by every adapter."""

    name: str
    urdf_path: str
    mjcf_path: str
    floating_base: bool
    ee_frames: dict[str, str]
    home_q: np.ndarray
    joint_names: list[str]
    nq: int
    nv: int
    extra: dict[str, Any] = field(default_factory=dict)


@dataclass
class TaskSpec:
    """Task file contents after YAML load."""

    name: str
    robot: str
    category: str
    mode: str  # "one_shot" | "tracking"
    dt: float
    max_steps: int
    position_tol_m: float
    orientation_tol_rad: float
    frames: list[str]
    constraints: dict[str, Any]
    problems: list[dict[str, Any]]
    extra: dict[str, Any] = field(default_factory=dict)


@dataclass
class StepResult:
    """One control-step output from an adapter."""

    q_next: np.ndarray
    solver_status: str
    internal_iterations: int | None = None
    extras: dict[str, Any] = field(default_factory=dict)


@dataclass
class BatchResult:
    """GPU / batched output. CPU MVP adapters may leave this unimplemented."""

    q_next: np.ndarray
    solver_status: list[str]
    extras: dict[str, Any] = field(default_factory=dict)


@runtime_checkable
class Adapter(Protocol):
    name: str
    version: str
    device: str  # "cpu" | "cuda"
    qp_solver: str  # reported as its own variable; "none" if unused

    def load(self, robot: RobotSpec, task: TaskSpec, config: dict) -> None: ...

    def reset(self, q0: np.ndarray) -> None: ...

    def step(
        self, q: np.ndarray, targets: dict[str, np.ndarray], dt: float
    ) -> StepResult: ...

    def solve_batch(
        self, q0: np.ndarray, targets: dict, dt: float
    ) -> BatchResult: ...

    def capabilities(self) -> dict: ...


class AdapterNotAvailable(RuntimeError):
    """Raised when a library cannot be imported or loaded."""
