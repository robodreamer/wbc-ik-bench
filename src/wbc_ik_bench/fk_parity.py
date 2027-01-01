"""FK consistency between the canonical URDF (Pinocchio) and MJCF (MuJoCo)."""

from __future__ import annotations

from typing import Any

import numpy as np

from wbc_ik_bench.judge import geodesic_orientation_error
from wbc_ik_bench.robot import load_robot_yaml, pin_q_to_mjcf


def _load_models(robot_name: str):
    import mujoco
    import pinocchio as pin

    spec = load_robot_yaml(robot_name)
    if spec.get("urdf_needs_freeflyer"):
        model = pin.buildModelFromUrdf(spec["urdf_path"], pin.JointModelFreeFlyer())
    else:
        model = pin.buildModelFromUrdf(spec["urdf_path"])
    data = model.createData()
    mj_model = mujoco.MjModel.from_xml_path(spec["mjcf_path"])
    mj_data = mujoco.MjData(mj_model)
    return spec, pin, model, data, mujoco, mj_model, mj_data


def sample_configuration(spec, model, rng: np.random.Generator) -> np.ndarray:
    import pinocchio as pin

    q = pin.neutral(model)
    if spec["floating_base"]:
        q[0:3] = rng.normal(scale=0.02, size=3)
        q[2] += 0.79 if spec["name"] == "g1" else 1.0
        yaw = float(rng.uniform(-0.2, 0.2))
        q[3:7] = np.array([0.0, 0.0, np.sin(yaw / 2.0), np.cos(yaw / 2.0)])
        start = 7
    else:
        start = 0
    lo = np.asarray(model.lowerPositionLimit, dtype=float)
    hi = np.asarray(model.upperPositionLimit, dtype=float)
    locked = spec.get("locked_joints") or {}
    for i in range(start, model.nq):
        if np.isfinite(lo[i]) and np.isfinite(hi[i]) and hi[i] > lo[i]:
            q[i] = float(rng.uniform(lo[i], hi[i]))
    # Apply locked joints by Pinocchio joint name when present.
    for joint_name, value in locked.items():
        if model.existJointName(joint_name):
            jid = model.getJointId(joint_name)
            q[model.joints[jid].idx_q] = float(value)
    return q


def check_fk_parity(
    robot_name: str,
    *,
    n_samples: int = 32,
    seed: int = 0,
) -> dict[str, Any]:
    spec, pin, model, data, mujoco, mj_model, mj_data = _load_models(robot_name)
    rng = np.random.default_rng(seed)
    frames = spec.get("fk_check_frames") or []
    max_pos = {item["pin"]: 0.0 for item in frames}
    max_ori = {item["pin"]: 0.0 for item in frames}

    for _ in range(n_samples):
        q_pin = sample_configuration(spec, model, rng)
        pin.forwardKinematics(model, data, q_pin)
        pin.updateFramePlacements(model, data)
        q_mj = pin_q_to_mjcf(q_pin, bool(spec["floating_base"]), spec)
        mj_data.qpos[:] = q_mj
        mujoco.mj_forward(mj_model, mj_data)
        for item in frames:
            frame = item["pin"]
            body = item["mjcf_body"]
            placement = data.oMf[model.getFrameId(frame)]
            body_id = mujoco.mj_name2id(mj_model, mujoco.mjtObj.mjOBJ_BODY, body)
            pos_err = float(np.linalg.norm(placement.translation - mj_data.xpos[body_id]))
            rot_mj = mj_data.xmat[body_id].reshape(3, 3)
            ori_err = geodesic_orientation_error(placement.rotation, rot_mj)
            max_pos[frame] = max(max_pos[frame], pos_err)
            max_ori[frame] = max(max_ori[frame], ori_err)

    return {
        "robot": robot_name,
        "n_samples": n_samples,
        "seed": seed,
        "pin_nq": int(model.nq),
        "pin_nv": int(model.nv),
        "mjcf_nq": int(mj_model.nq),
        "mjcf_nv": int(mj_model.nv),
        "max_position_discrepancy_m": max_pos,
        "max_orientation_discrepancy_rad": max_ori,
        "max_position_discrepancy_m_overall": max(max_pos.values()) if max_pos else 0.0,
        "max_orientation_discrepancy_rad_overall": max(max_ori.values()) if max_ori else 0.0,
    }
