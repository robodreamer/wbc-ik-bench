"""v1 problem sets keep feasible witnesses and leave frozen suites unchanged."""

from __future__ import annotations

import numpy as np

from wbc_ik_bench.judge import Judge
from wbc_ik_bench.registry import get_suite, get_task

WITNESS_VELOCITY_SCALE = 0.5
DT = 0.01


def _velocity_ratio(judge: Judge, q_prev: np.ndarray, q: np.ndarray) -> float:
    velocity = judge.pin.difference(judge.model, q_prev, q) / DT
    limits = np.asarray(judge.model.velocityLimit, dtype=float)
    start = 6 if judge.spec.get("floating_base") else 0
    ratio = 0.0
    for index in range(start, min(len(velocity), len(limits))):
        limit = float(limits[index])
        if np.isfinite(limit) and 0.0 < limit < 1e6:
            ratio = max(ratio, abs(float(velocity[index])) / limit)
    return ratio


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
            top = list((task.extra.get("priority") or {}).get("top") or [])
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
                scored_targets = (
                    {key: targets[key] for key in top} if top else targets
                )
                constraints = dict(task.constraints)
                if top:
                    constraints["com_support"] = bool(task.constraints.get("com_support"))
                scored = judge.score(
                    witness,
                    scored_targets,
                    position_tol_m=task.position_tol_m,
                    orientation_tol_rad=task.orientation_tol_rad,
                    constraints=constraints,
                    check_collision=bool(task.constraints.get("collision", False)),
                )
                assert scored.success, problem["problem_id"]
                trajectory = problem.get("witness_trajectory")
                if task.mode == "tracking":
                    assert trajectory is not None, problem["problem_id"]
                    assert len(trajectory) == len(next(iter(problem["waypoints"].values())))
                    previous = None
                    for step, q_raw in enumerate(trajectory):
                        q = np.asarray(q_raw, dtype=float)
                        step_targets = {
                            key: np.asarray(waypoints[step], dtype=float).reshape(4, 4)
                            for key, waypoints in problem["waypoints"].items()
                        }
                        step_scored_targets = (
                            {key: step_targets[key] for key in top} if top else step_targets
                        )
                        step_score = judge.score(
                            q,
                            step_scored_targets,
                            position_tol_m=task.position_tol_m,
                            orientation_tol_rad=task.orientation_tol_rad,
                            constraints=constraints,
                            check_collision=bool(task.constraints.get("collision", False)),
                        )
                        assert step_score.success, f"{problem['problem_id']} step {step}"
                        if previous is not None:
                            ratio = _velocity_ratio(judge, previous, q)
                            assert ratio <= WITNESS_VELOCITY_SCALE + 1e-9, (
                                f"{problem['problem_id']} step {step} velocity ratio {ratio}"
                            )
                        previous = q


def test_panda_tracking_paths_are_cartesian() -> None:
    circle = get_task("tracking/panda-circle-v1").problems[0]
    line = get_task("tracking/panda-line-v1").problems[0]
    figure8 = get_task("tracking/panda-figure8-v1").problems[0]
    circle_pos = np.array(
        [
            np.asarray(mat, dtype=float).reshape(4, 4)[:3, 3]
            for mat in circle["waypoints"]["ee"][: int(circle["path_steps"])]
        ]
    )
    line_pos = np.array(
        [
            np.asarray(mat, dtype=float).reshape(4, 4)[:3, 3]
            for mat in line["waypoints"]["ee"][: int(line["path_steps"])]
        ]
    )
    fig_pos = np.array(
        [
            np.asarray(mat, dtype=float).reshape(4, 4)[:3, 3]
            for mat in figure8["waypoints"]["ee"][: int(figure8["path_steps"])]
        ]
    )
    chords = np.linalg.norm(np.diff(circle_pos, axis=0), axis=1)
    assert float(chords.std()) < 1e-9
    direction = line_pos[-1] - line_pos[0]
    for point in line_pos:
        t = float(np.dot(point - line_pos[0], direction) / np.dot(direction, direction))
        assert float(np.linalg.norm(point - (line_pos[0] + t * direction))) < 1e-9
    span = fig_pos[:, :2].max(axis=0) - fig_pos[:, :2].min(axis=0)
    assert span[0] > span[1] > 0.0
    for task_id in (
        "tracking/panda-circle-v1",
        "tracking/panda-line-v1",
        "tracking/panda-figure8-v1",
    ):
        for problem in get_task(task_id).problems:
            scale = float(problem["path_scale_m"])
            assert 0.10 <= scale <= 0.30
            assert len(problem["witness_trajectory"]) == len(problem["waypoints"]["ee"])


def test_limits_witnesses_sit_near_a_joint_limit() -> None:
    task = get_task("limits/panda-v1")
    judge = Judge("panda")
    lo = np.asarray(judge.model.lowerPositionLimit, dtype=float)
    hi = np.asarray(judge.model.upperPositionLimit, dtype=float)
    for problem in task.problems:
        witness = np.asarray(problem["witness_q"], dtype=float)
        gap = min(
            min(float(witness[i] - lo[i]), float(hi[i] - witness[i])) for i in range(7)
        )
        assert gap <= 0.25 + 1e-9, problem["problem_id"]


def test_carry_appendix_keeps_waypoints() -> None:
    for task_id in ("bimanual/fr3-carry-v1", "bimanual/rizon-carry-v1"):
        appendix = get_task(task_id).extra.get("appendix_problems") or []
        assert appendix
        for problem in appendix:
            assert problem.get("waypoints"), problem["problem_id"]
            assert len(next(iter(problem["waypoints"].values()))) == 40


def test_hold_moves_pelvis_and_keeps_hands() -> None:
    problem = get_task("wholebody/g1-hold-posture-v1").problems[0]
    left0 = np.asarray(problem["waypoints"]["left_hand"][0], dtype=float)
    left1 = np.asarray(problem["waypoints"]["left_hand"][-1], dtype=float)
    pelvis0 = np.asarray(problem["waypoints"]["pelvis"][0], dtype=float).reshape(4, 4)[:3, 3]
    pelvis1 = np.asarray(problem["waypoints"]["pelvis"][-1], dtype=float).reshape(4, 4)[:3, 3]
    assert float(np.linalg.norm(left0 - left1)) < 1e-12
    assert float(np.linalg.norm(pelvis1 - pelvis0)) > 0.01


def test_conflict_top_task_is_reachable_and_lower_task_is_not() -> None:
    task = get_task("wholebody/g1-conflict-v1")
    problem = task.problems[0]
    judge = Judge("g1")
    witness = np.asarray(problem["witness_q"], dtype=float)
    targets = {
        key: np.asarray(waypoints[-1], dtype=float).reshape(4, 4)
        for key, waypoints in problem["waypoints"].items()
    }
    scored = judge.score(
        witness,
        targets,
        position_tol_m=task.position_tol_m,
        orientation_tol_rad=task.orientation_tol_rad,
        constraints={"joint_limits": True, "com_support": False},
        check_collision=False,
    )
    assert scored.pos_err_m["right_hand"] <= task.position_tol_m
    assert scored.pos_err_m["left_hand"] > 0.05
    q0 = np.asarray(problem["q0"], dtype=float)
    start = judge.score(
        q0,
        targets,
        position_tol_m=task.position_tol_m,
        orientation_tol_rad=task.orientation_tol_rad,
        constraints={"joint_limits": True, "com_support": False},
        check_collision=False,
    )
    assert start.pos_err_m["right_hand"] > 0.02


def test_warm_panda_local_trap_is_appendix_only() -> None:
    task = get_task("reach/panda-warm-v1")
    scored_ids = {problem["problem_id"] for problem in task.problems}
    appendix = task.extra.get("appendix_problems") or []
    assert "warm_panda_001" not in scored_ids
    assert any(problem["problem_id"] == "warm_panda_001" for problem in appendix)
