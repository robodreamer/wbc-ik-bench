#!/usr/bin/env python3
"""Generate one shared collision-primitive set per robot from the canonical MJCF."""

from __future__ import annotations

import json

import mujoco
import yaml

from wbc_ik_bench.paths import ROBOTS_DIR
from wbc_ik_bench.robot import load_robot_yaml


def primitives_for(robot_name: str) -> dict:
    spec = load_robot_yaml(robot_name)
    model = mujoco.MjModel.from_xml_path(spec["mjcf_path"])
    data = mujoco.MjData(model)
    mujoco.mj_forward(model, data)
    bodies = []
    for body_id in range(1, model.nbody):
        name = mujoco.mj_id2name(model, mujoco.mjtObj.mjOBJ_BODY, body_id)
        geom_ids = [i for i in range(model.ngeom) if model.geom_bodyid[i] == body_id]
        radius = 0.04
        if geom_ids:
            radius = float(max(model.geom_rbound[i] for i in geom_ids))
            radius = min(max(radius, 0.02), 0.12)
        bodies.append({"body": name, "type": "sphere", "radius_m": radius})
    return {
        "robot": robot_name,
        "source": "canonical MJCF geom_rbound, clamped to [0.02, 0.12] m",
        "primitives": bodies,
    }


def main() -> int:
    for robot in ("panda", "g1"):
        payload = primitives_for(robot)
        path = ROBOTS_DIR / robot / "collision_primitives.yaml"
        path.write_text(yaml.safe_dump(payload, sort_keys=False))
        print(robot, "primitives", len(payload["primitives"]), "->", path)
    (ROBOTS_DIR / "collision_primitives.json").write_text(
        json.dumps({name: primitives_for(name) for name in ("panda", "g1")}, indent=2)
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
