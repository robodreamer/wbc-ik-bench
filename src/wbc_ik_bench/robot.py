"""Load canonical robot specs and convert configuration layouts."""

from __future__ import annotations

from pathlib import Path
from typing import Any

import numpy as np
import yaml

from wbc_ik_bench.adapters.base import RobotSpec
from wbc_ik_bench.paths import ROBOTS_DIR


def load_robot_yaml(name: str) -> dict[str, Any]:
    path = ROBOTS_DIR / name / "robot.yaml"
    if not path.is_file():
        raise FileNotFoundError(f"unknown robot '{name}': {path}")
    with path.open() as handle:
        spec = yaml.safe_load(handle)
    spec["_dir"] = str(path.parent)
    spec["urdf_path"] = str((path.parent / spec["urdf"]).resolve())
    spec["mjcf_path"] = str((path.parent / spec["mjcf"]).resolve())
    return spec


def _morphology_map(spec: dict[str, Any] | None) -> dict[str, Any] | None:
    if not spec or not spec.get("use_morphology_joint_map"):
        return None
    from wbc_ik_bench.morphology_gate import load_joint_map

    return load_joint_map()["robots"][spec["name"]]


def mjcf_q_to_pin(
    q_mj: np.ndarray,
    floating_base: bool,
    spec: dict[str, Any] | None = None,
) -> np.ndarray:
    q_mj = np.asarray(q_mj, dtype=float).reshape(-1)
    mapped = _morphology_map(spec)
    if mapped is not None:
        return _mjcf_q_to_pin_mapped(q_mj, spec, mapped)
    if not floating_base:
        return q_mj.copy()
    q_pin = q_mj.copy()
    # MuJoCo free joint: xyz + wxyz. Pinocchio free flyer: xyz + xyzw.
    w, x, y, z = q_mj[3:7]
    q_pin[3:7] = np.array([x, y, z, w])
    return q_pin


def pin_q_to_mjcf(
    q_pin: np.ndarray,
    floating_base: bool,
    spec: dict[str, Any] | None = None,
) -> np.ndarray:
    q_pin = np.asarray(q_pin, dtype=float).reshape(-1)
    mapped = _morphology_map(spec)
    if mapped is not None:
        return _pin_q_to_mjcf_mapped(q_pin, spec, mapped)
    if not floating_base:
        return q_pin.copy()
    q_mj = q_pin.copy()
    x, y, z, w = q_pin[3:7]
    q_mj[3:7] = np.array([w, x, y, z])
    return q_mj


_MAP_MODEL_CACHE: dict[str, tuple[Any, Any]] = {}


def _mapped_models(spec: dict[str, Any]) -> tuple[Any, Any]:
    cached = _MAP_MODEL_CACHE.get(spec["name"])
    if cached is not None:
        return cached
    import mujoco
    import pinocchio as pin

    models = (
        pin.buildModelFromUrdf(spec["urdf_path"]),
        mujoco.MjModel.from_xml_path(spec["mjcf_path"]),
    )
    _MAP_MODEL_CACHE[spec["name"]] = models
    return models


def _pin_q_to_mjcf_mapped(
    q_pin: np.ndarray, spec: dict[str, Any], mapped: dict[str, Any]
) -> np.ndarray:
    import math

    import mujoco

    model, mj_model = _mapped_models(spec)
    q_mj = np.zeros(mj_model.nq)
    if mapped.get("lock_free_base"):
        for index in range(mj_model.njnt):
            if mj_model.jnt_type[index] == mujoco.mjtJoint.mjJNT_FREE:
                q_mj[mj_model.jnt_qposadr[index] + 3] = 1.0
    mj_index = {
        mujoco.mj_id2name(mj_model, mujoco.mjtObj.mjOBJ_JOINT, index): index
        for index in range(mj_model.njnt)
    }
    for item in mapped["joints"]:
        joint = model.joints[model.getJointId(item["pin"])]
        if joint.nq == 1:
            value = float(q_pin[joint.idx_q])
        else:
            value = math.atan2(float(q_pin[joint.idx_q + 1]), float(q_pin[joint.idx_q]))
        mj_i = mj_index[item["mjcf"]]
        q_mj[mj_model.jnt_qposadr[mj_i]] = float(item["sign"]) * value + float(item["offset"])
    for name, value in (mapped.get("locked_mjcf") or {}).items():
        mj_i = mj_index[name]
        q_mj[mj_model.jnt_qposadr[mj_i]] = float(value)
    return q_mj


def _mjcf_q_to_pin_mapped(
    q_mj: np.ndarray, spec: dict[str, Any], mapped: dict[str, Any]
) -> np.ndarray:
    import math

    import mujoco
    import pinocchio as pin

    model, mj_model = _mapped_models(spec)
    q_pin = pin.neutral(model)
    mj_index = {
        mujoco.mj_id2name(mj_model, mujoco.mjtObj.mjOBJ_JOINT, index): index
        for index in range(mj_model.njnt)
    }
    for item in mapped["joints"]:
        mj_i = mj_index[item["mjcf"]]
        value = (float(q_mj[mj_model.jnt_qposadr[mj_i]]) - float(item["offset"])) / float(
            item["sign"]
        )
        joint = model.joints[model.getJointId(item["pin"])]
        if joint.nq == 1:
            q_pin[joint.idx_q] = value
        else:
            q_pin[joint.idx_q] = math.cos(value)
            q_pin[joint.idx_q + 1] = math.sin(value)
    return q_pin


def home_configuration_mjcf(spec: dict[str, Any]) -> np.ndarray:
    if "home_q_mjcf" in spec:
        return np.asarray(spec["home_q_mjcf"], dtype=float)
    if "home_q" in spec:
        return np.asarray(spec["home_q"], dtype=float)
    raise KeyError(f"robot {spec['name']} has no home configuration")


def home_configuration_pin(spec: dict[str, Any]) -> np.ndarray:
    return mjcf_q_to_pin(home_configuration_mjcf(spec), bool(spec["floating_base"]))


def robot_spec_from_yaml(name: str) -> RobotSpec:
    spec = load_robot_yaml(name)
    home = home_configuration_pin(spec)
    joint_names = list(spec.get("pin_joint_names") or spec.get("mjcf_joint_names") or [])
    return RobotSpec(
        name=spec["name"],
        urdf_path=spec["urdf_path"],
        mjcf_path=spec["mjcf_path"],
        floating_base=bool(spec["floating_base"]),
        ee_frames=dict(spec["ee_frames"]),
        home_q=home,
        joint_names=joint_names,
        nq=int(spec.get("nq", home.size)),
        nv=int(spec.get("nv", home.size)),
        extra=spec,
    )


def available_robots(include_optional: bool = False) -> list[str]:
    names = []
    for path in sorted(ROBOTS_DIR.glob("*/robot.yaml")):
        spec = yaml.safe_load(path.read_text())
        if spec.get("optional") and not include_optional:
            continue
        names.append(spec["name"])
    return names


def resolve_model_path(path: str | Path) -> Path:
    return Path(path).expanduser().resolve()
