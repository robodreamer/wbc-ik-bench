"""Schema and adapter-interface smoke tests for the scaffold PR."""

from __future__ import annotations

import json
from pathlib import Path

import numpy as np
import pytest

from wbc_ik_bench.adapters.base import Adapter, RobotSpec, StepResult, TaskSpec
from wbc_ik_bench.constants import (
    DEFAULT_ORIENTATION_TOL_RAD,
    DEFAULT_POSITION_TOL_M,
)
from wbc_ik_bench.schema import validate_manifest, validate_results_dir, validate_row


def _manifest() -> dict:
    return {
        "schema_version": "1.0.0",
        "run_id": "scaffold-smoke",
        "timestamp_utc": "2026-12-31T00:00:00Z",
        "bench_git_commit": "0" * 40,
        "libraries": {
            "dls": {
                "version": "0.1.0",
                "commit": None,
                "qp_solver": "none",
                "category": "qp_wbc",
                "available": True,
                "unavailable_reason": None,
                "setup_time_s": 0.0,
                "jit_compile_time_s": 0.0,
            }
        },
        "hardware": {
            "cpu_model": "test-cpu",
            "cpu_count": 1,
            "ram_gb": 1.0,
            "os": "linux",
            "python": "3.12.0",
            "gpu": None,
            "cuda": None,
            "driver": None,
        },
        "thread_settings": {"OMP_NUM_THREADS": "1", "MKL_NUM_THREADS": "1"},
        "seeds": [0],
        "tolerances": {
            "position_m": DEFAULT_POSITION_TOL_M,
            "orientation_rad": DEFAULT_ORIENTATION_TOL_RAD,
        },
        "budgets": {"dt": 0.01, "max_steps": 10, "repeats": 1, "warmup_steps": 1},
        "settings_column": "recommended",
        "notes": "schema fixture, not a measured run",
    }


def _row() -> dict:
    return {
        "library": "dls",
        "robot": "panda",
        "task": "t1_reach",
        "problem_id": "p0",
        "repeat": 0,
        "step": 0,
        "batch_size": 1,
        "solve_time_s": 0.0,
        "pos_err_m": {"ee": 0.0},
        "ori_err_rad": {"ee": 0.0},
        "joint_limit_violation": 0.0,
        "velocity_limit_violation": 0.0,
        "min_collision_distance": None,
        "com_margin": None,
        "solver_status": "ok",
        "success": True,
        "qp_solver": "none",
        "category": "qp_wbc",
        "settings_column": "recommended",
        "mode": "one_shot",
        "constraint_ignored": False,
        "peak_rss_bytes": None,
    }


def test_default_tolerances_are_1mm_and_0p01_rad() -> None:
    assert DEFAULT_POSITION_TOL_M == 0.001
    assert DEFAULT_ORIENTATION_TOL_RAD == 0.01


def test_manifest_and_row_validate() -> None:
    validate_manifest(_manifest())
    validate_row(_row())


def test_invalid_row_rejected() -> None:
    row = _row()
    del row["qp_solver"]
    with pytest.raises(Exception):
        validate_row(row)


def test_results_dir_roundtrip(tmp_path: Path) -> None:
    (tmp_path / "manifest.json").write_text(json.dumps(_manifest()))
    (tmp_path / "rows.jsonl").write_text(json.dumps(_row()) + "\n")
    counts = validate_results_dir(tmp_path)
    assert counts["rows"] == 1


class _DummyAdapter:
    name = "dummy"
    version = "0"
    device = "cpu"
    qp_solver = "none"

    def load(self, robot: RobotSpec, task: TaskSpec, config: dict) -> None:
        self.robot = robot
        self.task = task
        self.config = config

    def reset(self, q0: np.ndarray) -> None:
        self.q = np.asarray(q0, dtype=float)

    def step(self, q: np.ndarray, targets: dict[str, np.ndarray], dt: float) -> StepResult:
        return StepResult(q_next=np.asarray(q, dtype=float), solver_status="ok")

    def solve_batch(self, q0: np.ndarray, targets: dict, dt: float):
        raise NotImplementedError("CPU dummy")

    def capabilities(self) -> dict:
        return {"priorities": False, "collision": False, "limits": False, "batch": False}


def test_adapter_protocol() -> None:
    adapter = _DummyAdapter()
    assert isinstance(adapter, Adapter)
    robot = RobotSpec(
        name="panda",
        urdf_path="robots/panda/panda.urdf",
        mjcf_path="robots/panda/panda.xml",
        floating_base=False,
        ee_frames={"ee": "hand"},
        home_q=np.zeros(7),
        joint_names=[f"j{i}" for i in range(7)],
        nq=7,
        nv=7,
    )
    task = TaskSpec(
        name="t1_reach",
        robot="panda",
        category="qp_wbc",
        mode="one_shot",
        dt=0.01,
        max_steps=10,
        position_tol_m=DEFAULT_POSITION_TOL_M,
        orientation_tol_rad=DEFAULT_ORIENTATION_TOL_RAD,
        frames=["ee"],
        constraints={"joint_limits": True},
        problems=[],
    )
    adapter.load(robot, task, {"settings": "recommended"})
    adapter.reset(robot.home_q)
    result = adapter.step(robot.home_q, {"ee": np.eye(4)}, 0.01)
    assert result.solver_status == "ok"
    assert adapter.capabilities()["batch"] is False
