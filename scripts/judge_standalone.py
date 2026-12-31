#!/usr/bin/env python3
"""Standalone judge. Score one configuration without the runner."""

from __future__ import annotations

import argparse
import json

import numpy as np
import pinocchio as pin
import yaml


def geodesic(Ra, Rb):
    rel = Ra.T @ Rb
    return float(np.arccos(np.clip((np.trace(rel) - 1.0) * 0.5, -1.0, 1.0)))


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--urdf", required=True)
    parser.add_argument("--q", required=True, help="JSON list, Pinocchio layout")
    parser.add_argument("--targets", required=True, help="YAML/JSON {frame: 4x4 or 16 list}")
    parser.add_argument("--floating-base", action="store_true")
    parser.add_argument("--pos-tol", type=float, default=0.001)
    parser.add_argument("--ori-tol", type=float, default=0.01)
    args = parser.parse_args()
    model = (
        pin.buildModelFromUrdf(args.urdf, pin.JointModelFreeFlyer())
        if args.floating_base
        else pin.buildModelFromUrdf(args.urdf)
    )
    data = model.createData()
    q = np.asarray(json.loads(args.q), dtype=float)
    targets = yaml.safe_load(open(args.targets))
    pin.forwardKinematics(model, data, q)
    pin.updateFramePlacements(model, data)
    report = {"pos_err_m": {}, "ori_err_rad": {}, "success": True}
    for frame, target in targets.items():
        T = np.asarray(target, dtype=float).reshape(4, 4)
        pose = data.oMf[model.getFrameId(frame)]
        report["pos_err_m"][frame] = float(np.linalg.norm(pose.translation - T[:3, 3]))
        report["ori_err_rad"][frame] = geodesic(pose.rotation, T[:3, :3])
        if report["pos_err_m"][frame] > args.pos_tol or report["ori_err_rad"][frame] > args.ori_tol:
            report["success"] = False
    print(json.dumps(report, indent=2))
    return 0 if report["success"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
