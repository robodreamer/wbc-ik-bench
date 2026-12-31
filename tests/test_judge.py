"""Independent judge smoke tests."""

from __future__ import annotations

from wbc_ik_bench.judge import Judge
from wbc_ik_bench.robot import home_configuration_pin, load_robot_yaml
from wbc_ik_bench.tasks import load_task


def test_panda_home_scores_zero_against_own_fk() -> None:
    judge = Judge("panda")
    q = home_configuration_pin(load_robot_yaml("panda"))
    target = judge.fk(q)["ee"]
    result = judge.score(
        q,
        {"ee": target},
        position_tol_m=0.001,
        orientation_tol_rad=0.01,
        constraints={"joint_limits": True, "collision": False},
        check_collision=False,
    )
    assert result.pos_err_m["ee"] < 1e-12
    assert result.ori_err_rad["ee"] < 1e-9
    assert result.success


def test_unreachable_target_fails() -> None:
    judge = Judge("panda")
    q = home_configuration_pin(load_robot_yaml("panda"))
    target = judge.fk(q)["ee"].copy()
    target[2, 3] += 2.0
    result = judge.score(
        q,
        {"ee": target},
        position_tol_m=0.001,
        orientation_tol_rad=0.01,
        check_collision=False,
    )
    assert not result.success
    assert result.pos_err_m["ee"] > 1.0


def test_joint_limit_violation_fails_even_if_pose_matches() -> None:
    judge = Judge("panda")
    q = home_configuration_pin(load_robot_yaml("panda"))
    q[0] = judge.model.upperPositionLimit[0] + 0.2
    target = judge.fk(q)["ee"]
    result = judge.score(
        q,
        {"ee": target},
        position_tol_m=0.001,
        orientation_tol_rad=0.01,
        constraints={"joint_limits": True},
        check_collision=False,
    )
    assert result.joint_limit_violation > 0.1
    assert not result.success


def test_home_configuration_has_no_judge_collision() -> None:
    for robot in ("panda", "g1"):
        judge = Judge(robot)
        q = home_configuration_pin(load_robot_yaml(robot))
        distance = judge._min_collision_distance(q)
        assert distance is not None
        assert distance >= -1e-9


def test_tasks_load() -> None:
    task = load_task("reach/panda-cold-v0")
    assert task.robot == "panda"
    assert task.position_tol_m == 0.001
    assert len(task.problems) >= 1
    g1 = load_task("t2_g1_wholebody")
    assert "left_foot" in g1.frames
