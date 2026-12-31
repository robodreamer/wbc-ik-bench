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


def mjcf_q_to_pin(q_mj: np.ndarray, floating_base: bool) -> np.ndarray:
    q_mj = np.asarray(q_mj, dtype=float).reshape(-1)
    if not floating_base:
        return q_mj.copy()
    q_pin = q_mj.copy()
    # MuJoCo free joint: xyz + wxyz. Pinocchio free flyer: xyz + xyzw.
    w, x, y, z = q_mj[3:7]
    q_pin[3:7] = np.array([x, y, z, w])
    return q_pin


def pin_q_to_mjcf(q_pin: np.ndarray, floating_base: bool) -> np.ndarray:
    q_pin = np.asarray(q_pin, dtype=float).reshape(-1)
    if not floating_base:
        return q_pin.copy()
    q_mj = q_pin.copy()
    x, y, z, w = q_pin[3:7]
    q_mj[3:7] = np.array([w, x, y, z])
    return q_mj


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
