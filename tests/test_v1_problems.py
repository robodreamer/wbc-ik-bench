"""v1 problem sets keep feasible witnesses and leave frozen suites unchanged."""

from __future__ import annotations

import numpy as np

from wbc_ik_bench.judge import Judge
from wbc_ik_bench.registry import get_suite, get_task


def test_frozen_suites_keep_their_task_ids() -> None:
    assert "reach/panda-cold-v0" in get_suite("mvp")["tasks"]
    assert "reach/rizon-bimanual-cold-v0" in get_suite("morphology-v0")["tasks"]
    assert "reach/panda-cold-v1" in get_suite("mvp-v1")["tasks"]
    assert "reach/rizon-bimanual-cold-v1" in get_suite("morphology-v1")["tasks"]


def test_v1_scored_witnesses_pass_the_judge() -> None:
    for suite_id in ("mvp-v1", "morphology-v1"):
        for task_id in get_suite(suite_id)["tasks"]:
            task = get_task(task_id)
            if task_id.startswith("tracking/") or task_id.startswith("bimanual/"):
                assert len(task.problems) == 10
            else:
                assert len(task.problems) == 20
            judge = Judge(task.robot)
            for problem in task.problems:
                witness = np.asarray(problem["witness_q"], dtype=float)
                if task.mode == "tracking":
                    targets = {
                        key: np.asarray(waypoints[-1], dtype=float).reshape(4, 4)
                        for key, waypoints in problem["waypoints"].items()
                    }
                else:
                    targets = {
                        key: np.asarray(value, dtype=float).reshape(4, 4)
                        for key, value in problem["targets"].items()
                    }
                scored = judge.score(
                    witness,
                    targets,
                    position_tol_m=task.position_tol_m,
                    orientation_tol_rad=task.orientation_tol_rad,
                    constraints=task.constraints,
                    check_collision=bool(task.constraints.get("collision", False)),
                )
                assert scored.success, problem["problem_id"]


def test_warm_panda_local_trap_is_appendix_only() -> None:
    task = get_task("reach/panda-warm-v1")
    scored_ids = {problem["problem_id"] for problem in task.problems}
    appendix = task.extra.get("appendix_problems") or []
    assert "warm_panda_001" not in scored_ids
    assert any(problem["problem_id"] == "warm_panda_001" for problem in appendix)
