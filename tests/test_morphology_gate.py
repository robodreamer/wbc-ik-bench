"""Morphology consistency gate: Pinocchio URDF versus MuJoCo MJCF."""

from __future__ import annotations

import numpy as np

from wbc_ik_bench.fk_parity import check_fk_parity
from wbc_ik_bench.robot import load_robot_yaml


def test_rizon4_bimanual_consistency_gate() -> None:
    spec = load_robot_yaml("rizon4_bimanual")
    report = check_fk_parity("rizon4_bimanual", n_samples=200, seed=0)
    assert report["pin_nq"] == report["mjcf_nq"] == 14
    assert report["n_samples"] == 200
    assert report["max_position_discrepancy_m_overall"] <= 1e-6
    assert report["max_orientation_discrepancy_rad_overall"] <= 1e-6

    import mujoco
    import pinocchio as pin

    model = pin.buildModelFromUrdf(spec["urdf_path"])
    mj_model = mujoco.MjModel.from_xml_path(spec["mjcf_path"])
    pin_names = [
        model.names[index]
        for index in range(1, model.njoints)
        if model.joints[index].nq == 1
    ]
    mj_names = [
        mujoco.mj_id2name(mj_model, mujoco.mjtObj.mjOBJ_JOINT, index)
        for index in range(mj_model.njnt)
    ]
    assert pin_names == mj_names == list(spec["pin_joint_names"])
    for index, name in enumerate(mj_names):
        joint_id = model.getJointId(name)
        iq = model.joints[joint_id].idx_q
        assert model.lowerPositionLimit[iq] == mj_model.jnt_range[index, 0]
        assert model.upperPositionLimit[iq] == mj_model.jnt_range[index, 1]
    assert np.isfinite(report["max_position_discrepancy_m_overall"])
