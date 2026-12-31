"""Quaternion layout conversion between MuJoCo and Pinocchio."""

from __future__ import annotations

import numpy as np

from wbc_ik_bench.robot import mjcf_q_to_pin, pin_q_to_mjcf


def test_floating_base_quaternion_roundtrip() -> None:
    q_mj = np.array([0.1, -0.2, 0.79, 0.9238795, 0.0, 0.0, 0.3826834, 0.3, -0.1])
    q_pin = mjcf_q_to_pin(q_mj, floating_base=True)
    assert np.allclose(q_pin[3:7], [0.0, 0.0, 0.3826834, 0.9238795])
    back = pin_q_to_mjcf(q_pin, floating_base=True)
    assert np.allclose(back, q_mj)
