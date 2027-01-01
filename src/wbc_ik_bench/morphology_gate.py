"""URDF versus MJCF consistency gate for the morphology suite.

The URDF is the source of truth. One constant base transform and one constant
tool transform per end effector are fitted from the neutral configuration and
then held fixed. Joint limits are recorded and are not a pass/fail check.
"""

from __future__ import annotations

import math
import shutil
import tempfile
from pathlib import Path
from typing import Any

import numpy as np
import yaml

from wbc_ik_bench.constants import DEFAULT_ORIENTATION_TOL_RAD, DEFAULT_POSITION_TOL_M
from wbc_ik_bench.judge import geodesic_orientation_error
from wbc_ik_bench.paths import ROOT

JOINT_MAP_PATH = ROOT / "robots" / "morphology_joint_map.yaml"
GATE_SAMPLES = 250
GATE_SEED = 0
# 1% of the bench success band.
POSITION_THRESHOLD_M = 0.01 * DEFAULT_POSITION_TOL_M
ORIENTATION_THRESHOLD_RAD = 0.01 * DEFAULT_ORIENTATION_TOL_RAD
SUITE_ROBOTS = ("fr3_duo", "yam", "rizon4_bimanual", "rby1m", "rby1a")


def load_joint_map() -> dict[str, Any]:
    return yaml.safe_load(JOINT_MAP_PATH.read_text())


def _pose_from_mj(data, body_id: int) -> np.ndarray:
    pose = np.eye(4)
    pose[:3, :3] = data.xmat[body_id].reshape(3, 3)
    pose[:3, 3] = data.xpos[body_id]
    return pose


def _pin_joint_value(model, q: np.ndarray, name: str) -> float:
    joint_id = model.getJointId(name)
    joint = model.joints[joint_id]
    if joint.nq == 1:
        return float(q[joint.idx_q])
    if joint.nq == 2:
        cosine = float(q[joint.idx_q])
        sine = float(q[joint.idx_q + 1])
        return float(math.atan2(sine, cosine))
    raise ValueError(f"unsupported joint {name} with nq={joint.nq}")


def _set_pin_joint(model, q: np.ndarray, name: str, value: float) -> None:
    joint_id = model.getJointId(name)
    joint = model.joints[joint_id]
    if joint.nq == 1:
        q[joint.idx_q] = value
        return
    if joint.nq == 2:
        q[joint.idx_q] = math.cos(value)
        q[joint.idx_q + 1] = math.sin(value)
        return
    raise ValueError(f"unsupported joint {name} with nq={joint.nq}")


class _Pair:
    def __init__(self, robot: str, spec: dict[str, Any], mjcf_path: str | None = None):
        import mujoco
        import pinocchio as pin

        self.robot = robot
        self.spec = spec
        self.pin = pin
        self.mujoco = mujoco
        urdf = ROOT / spec["urdf"]
        mjcf = Path(mjcf_path) if mjcf_path else ROOT / spec["mjcf"]
        self.model = pin.buildModelFromUrdf(str(urdf))
        self.data = self.model.createData()
        self.mj_model = mujoco.MjModel.from_xml_path(str(mjcf))
        self.mj_data = mujoco.MjData(self.mj_model)
        self.mj_index = {
            mujoco.mj_id2name(self.mj_model, mujoco.mjtObj.mjOBJ_JOINT, index): index
            for index in range(self.mj_model.njnt)
        }

    def apply(self, q_pin: np.ndarray) -> None:
        self.pin.forwardKinematics(self.model, self.data, q_pin)
        self.pin.updateFramePlacements(self.model, self.data)
        q_mj = np.zeros(self.mj_model.nq)
        if self.spec.get("lock_free_base"):
            for index in range(self.mj_model.njnt):
                if self.mj_model.jnt_type[index] == self.mujoco.mjtJoint.mjJNT_FREE:
                    q_mj[self.mj_model.jnt_qposadr[index] + 3] = 1.0
        for item in self.spec["joints"]:
            value = _pin_joint_value(self.model, q_pin, item["pin"])
            mapped = float(item["sign"]) * value + float(item["offset"])
            mj_index = self.mj_index[item["mjcf"]]
            q_mj[self.mj_model.jnt_qposadr[mj_index]] = mapped
        for name, value in (self.spec.get("locked_mjcf") or {}).items():
            mj_index = self.mj_index[name]
            q_mj[self.mj_model.jnt_qposadr[mj_index]] = float(value)
        self.mj_data.qpos[:] = q_mj
        self.mujoco.mj_forward(self.mj_model, self.mj_data)

    def pin_pose(self, frame: str) -> np.ndarray:
        return self.data.oMf[self.model.getFrameId(frame)].homogeneous.copy()

    def mj_pose(self, body: str) -> np.ndarray:
        body_id = self.mujoco.mj_name2id(self.mj_model, self.mujoco.mjtObj.mjOBJ_BODY, body)
        return _pose_from_mj(self.mj_data, body_id)


def _sample(pair: _Pair, rng: np.random.Generator) -> np.ndarray:
    q = pair.pin.neutral(pair.model)
    for index in range(1, pair.model.njoints):
        joint = pair.model.joints[index]
        name = pair.model.names[index]
        if joint.nq == 2:
            _set_pin_joint(pair.model, q, name, float(rng.uniform(-math.pi, math.pi)))
            continue
        if joint.nq != 1:
            continue
        iq = int(joint.idx_q)
        lower = float(pair.model.lowerPositionLimit[iq])
        upper = float(pair.model.upperPositionLimit[iq])
        if math.isfinite(lower) and math.isfinite(upper) and upper > lower:
            q[iq] = float(rng.uniform(lower, upper))
    return q


def fit_transforms(pair: _Pair) -> tuple[np.ndarray, dict[str, np.ndarray]]:
    q0 = pair.pin.neutral(pair.model)
    pair.apply(q0)
    base_pin = pair.pin_pose(pair.spec["base_pin"])
    base_mj = pair.mj_pose(pair.spec["base_mjcf"])
    base = base_mj @ np.linalg.inv(base_pin)
    tools = {}
    for frame in pair.spec["frames"]:
        predicted = base @ pair.pin_pose(frame["pin"])
        tools[frame["pin"]] = np.linalg.inv(predicted) @ pair.mj_pose(frame["mjcf"])
    return base, tools


def measure_residual(
    robot: str,
    *,
    n_samples: int = GATE_SAMPLES,
    seed: int = GATE_SEED,
    mjcf_path: str | None = None,
) -> dict[str, Any]:
    spec = load_joint_map()["robots"][robot]
    pair = _Pair(robot, spec, mjcf_path=mjcf_path)
    base, tools = fit_transforms(pair)
    rng = np.random.default_rng(seed)
    max_pos = 0.0
    max_ori = 0.0
    for _ in range(n_samples):
        q = _sample(pair, rng)
        pair.apply(q)
        for frame in spec["frames"]:
            predicted = base @ pair.pin_pose(frame["pin"]) @ tools[frame["pin"]]
            measured = pair.mj_pose(frame["mjcf"])
            pos = float(np.linalg.norm(predicted[:3, 3] - measured[:3, 3]))
            ori = geodesic_orientation_error(predicted[:3, :3], measured[:3, :3])
            max_pos = max(max_pos, pos)
            max_ori = max(max_ori, ori)
    return {
        "robot": robot,
        "n_samples": n_samples,
        "seed": seed,
        "max_position_m": max_pos,
        "max_orientation_rad": max_ori,
        "position_threshold_m": POSITION_THRESHOLD_M,
        "orientation_threshold_rad": ORIENTATION_THRESHOLD_RAD,
        "passed": max_pos <= POSITION_THRESHOLD_M and max_ori <= ORIENTATION_THRESHOLD_RAD,
        "base_translation_m": base[:3, 3].tolist(),
        "tools": {name: tool.tolist() for name, tool in tools.items()},
    }


def limit_differences(robot: str) -> list[dict[str, Any]]:
    spec = load_joint_map()["robots"][robot]
    pair = _Pair(robot, spec)
    rows = []
    for item in spec["joints"]:
        joint_id = pair.model.getJointId(item["pin"])
        joint = pair.model.joints[joint_id]
        mj_index = pair.mj_index[item["mjcf"]]
        if joint.nq != 1 or not pair.mj_model.jnt_limited[mj_index]:
            rows.append(
                {
                    "pin": item["pin"],
                    "mjcf": item["mjcf"],
                    "urdf_lower": None,
                    "urdf_upper": None,
                    "mjcf_lower": None,
                    "mjcf_upper": None,
                    "note": "unlimited or continuous",
                }
            )
            continue
        iq = int(joint.idx_q)
        urdf_lower = float(pair.model.lowerPositionLimit[iq])
        urdf_upper = float(pair.model.upperPositionLimit[iq])
        mj_lower = float(pair.mj_model.jnt_range[mj_index, 0])
        mj_upper = float(pair.mj_model.jnt_range[mj_index, 1])
        sign = float(item["sign"])
        offset = float(item["offset"])
        mapped_lower = sign * urdf_lower + offset
        mapped_upper = sign * urdf_upper + offset
        if mapped_lower > mapped_upper:
            mapped_lower, mapped_upper = mapped_upper, mapped_lower
        rows.append(
            {
                "pin": item["pin"],
                "mjcf": item["mjcf"],
                "urdf_lower": urdf_lower,
                "urdf_upper": urdf_upper,
                "mjcf_lower": mj_lower,
                "mjcf_upper": mj_upper,
                "delta_lower": mapped_lower - mj_lower,
                "delta_upper": mapped_upper - mj_upper,
            }
        )
    return rows


def _rewrite_mjcf(robot: str, dest: Path) -> None:
    spec = load_joint_map()["robots"][robot]
    source = ROOT / spec["mjcf"]
    shutil.copytree(source.parent, dest, dirs_exist_ok=True)
    xml_path = dest / source.name
    text = xml_path.read_text()
    if robot == "fr3_duo":
        half = math.sqrt(0.5)
        text = text.replace("0.707107", repr(half))
        text = text.replace(
            'quat="0.865807 -0.436878 0.0222879 -0.242939"',
            'quat="0.865806667  -0.43687832  0.02228791  -0.24293906"',
        )
        text = text.replace(
            'quat="0.865807 0.436878 0.0222879 0.242939"',
            'quat="0.865806667  0.43687832  0.02228791  0.24293906"',
        )
    elif robot == "yam":
        text = text.replace('pos="-0.245 -0.06 0"', 'pos="-0.245 -0.0600003 0"')
        text = text.replace(
            'pos="-0.074 -0.0395 2.5e-05"',
            'pos="-0.0739968 -0.0395003 2.44738e-05"',
        )
        replacements = {
            'quat="1 0 0 1"': _rpy_quat(0.0, 0.0, 1.5708),
            'quat="1 1 1 1"': _rpy_quat(1.5708, 0.0, 1.5708),
            'quat="0 1 0 0"': _rpy_quat(-3.14159, 0.0, 0.0),
            'quat="1 -1 1 1"': _rpy_quat(-1.5708, 1.5708, 0.0),
            'quat="1 -1 0 0"': _rpy_quat(-1.5708, 0.0, 0.0),
        }
        for old, quat in replacements.items():
            text = text.replace(old, 'quat="' + " ".join(repr(v) for v in quat) + '"')
    elif robot in {"rby1m", "rby1a"}:
        text = text.replace("0.984808", repr(math.cos(math.radians(10.0))))
        text = text.replace("0.173648", repr(math.sin(math.radians(10.0))))
    xml_path.write_text(text)


def _rpy_quat(roll: float, pitch: float, yaw: float) -> tuple[float, float, float, float]:
    cr, sr = math.cos(roll / 2.0), math.sin(roll / 2.0)
    cp, sp = math.cos(pitch / 2.0), math.sin(pitch / 2.0)
    cy, sy = math.cos(yaw / 2.0), math.sin(yaw / 2.0)
    quat = np.array(
        [
            cr * cp * cy + sr * sp * sy,
            sr * cp * cy - cr * sp * sy,
            cr * sp * cy + sr * cp * sy,
            cr * cp * sy - sr * sp * cy,
        ]
    )
    quat /= np.linalg.norm(quat)
    return tuple(float(v) for v in quat)


def root_cause_residual(robot: str) -> dict[str, Any]:
    """Re-measure after restoring the rounded constants named in the docs."""
    before = measure_residual(robot)
    if robot == "rizon4_bimanual":
        return {
            "robot": robot,
            "before": before,
            "after": before,
            "dropped": False,
            "note": "residual is already at floating-point roundoff",
        }
    with tempfile.TemporaryDirectory() as tmp:
        dest = Path(tmp) / "mjcf"
        _rewrite_mjcf(robot, dest)
        spec = load_joint_map()["robots"][robot]
        after = measure_residual(robot, mjcf_path=str(dest / Path(spec["mjcf"]).name))
    dropped = (
        after["max_position_m"] < before["max_position_m"]
        or after["max_orientation_rad"] < before["max_orientation_rad"]
    )
    return {"robot": robot, "before": before, "after": after, "dropped": dropped}


def check_robot(robot: str) -> dict[str, Any]:
    residual = measure_residual(robot)
    cause = root_cause_residual(robot)
    return {
        "residual": residual,
        "root_cause": cause,
        "limit_differences": limit_differences(robot),
    }
