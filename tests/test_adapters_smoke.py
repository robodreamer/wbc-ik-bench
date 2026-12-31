"""Tiny T1 Panda smoke for every available CPU adapter."""

from __future__ import annotations

import numpy as np
import pinocchio  # noqa: F401  # load before PlaCo if that adapter is imported
import pytest

from wbc_ik_bench.adapters.registry import ADAPTER_NAMES, make_adapter, probe_adapters
from wbc_ik_bench.judge import Judge
from wbc_ik_bench.robot import robot_spec_from_yaml
from wbc_ik_bench.tasks import load_task


def test_probe_lists_every_mvp_adapter() -> None:
    report = probe_adapters()
    assert set(report) == set(ADAPTER_NAMES)
    assert report["dls"]["available"] is True


@pytest.mark.parametrize("name", ADAPTER_NAMES)
def test_adapter_panda_t1_smoke(name: str) -> None:
    probe = probe_adapters()[name]
    if not probe["available"]:
        pytest.skip(f"{name} unavailable: {probe['reason']}")

    robot = robot_spec_from_yaml("panda")
    task = load_task("t1_panda_reach")
    problem = task.problems[0]
    adapter = make_adapter(name)
    adapter.load(robot, task, {"settings": "recommended"})
    q = np.asarray(problem["q0"], dtype=float)
    adapter.reset(q)
    target = np.asarray(problem["targets"]["ee"], dtype=float).reshape(4, 4)

    steps = 1 if name == "pyroki" else 40
    status = "ok"
    for _ in range(steps):
        result = adapter.step(q, {"ee": target}, task.dt)
        q = np.asarray(result.q_next, dtype=float)
        status = result.solver_status
        if q.size == 0 or not np.all(np.isfinite(q)):
            pytest.fail(f"{name} returned an invalid configuration")

    judge = Judge("panda")
    scored = judge.score(
        q,
        {"ee": target},
        position_tol_m=task.position_tol_m,
        orientation_tol_rad=task.orientation_tol_rad,
        constraints={"joint_limits": True, "collision": False},
        check_collision=False,
    )
    # Smoke only requires a finite judged configuration. Success is not required.
    assert np.isfinite(scored.pos_err_m["ee"])
    assert status
    assert adapter.capabilities()["qp_solver"]
