"""Morphology consistency gate for every candidate robot."""

from __future__ import annotations

import pytest

from wbc_ik_bench.morphology_gate import (
    ORIENTATION_THRESHOLD_RAD,
    POSITION_THRESHOLD_M,
    SUITE_ROBOTS,
    check_robot,
    load_joint_map,
)


def test_gate_thresholds_are_one_percent_of_the_success_band() -> None:
    assert POSITION_THRESHOLD_M == 1e-5
    assert ORIENTATION_THRESHOLD_RAD == 1e-4


def test_joint_map_covers_every_suite_robot() -> None:
    mapped = load_joint_map()["robots"]
    assert set(mapped) == set(SUITE_ROBOTS)
    for robot in SUITE_ROBOTS:
        joints = mapped[robot]["joints"]
        assert joints
        for item in joints:
            assert "sign" in item and "offset" in item


@pytest.mark.parametrize("robot", SUITE_ROBOTS)
def test_morphology_consistency_gate(robot: str) -> None:
    report = check_robot(robot)
    residual = report["residual"]
    assert residual["n_samples"] >= 250
    assert residual["max_position_m"] <= POSITION_THRESHOLD_M
    assert residual["max_orientation_rad"] <= ORIENTATION_THRESHOLD_RAD
    if robot != "rizon4_bimanual":
        assert report["root_cause"]["dropped"]
        after = report["root_cause"]["after"]
        assert after["max_position_m"] <= residual["max_position_m"]
        assert after["max_orientation_rad"] <= residual["max_orientation_rad"]
