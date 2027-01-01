#!/usr/bin/env python3
"""Run the morphology URDF versus MJCF consistency gate."""

from __future__ import annotations

import argparse
import json

from wbc_ik_bench.morphology_gate import SUITE_ROBOTS, check_robot


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--robot", choices=SUITE_ROBOTS)
    args = parser.parse_args()
    robots = [args.robot] if args.robot else list(SUITE_ROBOTS)
    failed = False
    for robot in robots:
        report = check_robot(robot)
        residual = report["residual"]
        print(
            f"{robot}: pos {residual['max_position_m']:.6e} m "
            f"(limit {residual['position_threshold_m']:.6e}) "
            f"ori {residual['max_orientation_rad']:.6e} rad "
            f"(limit {residual['orientation_threshold_rad']:.6e}) "
            f"{'PASS' if residual['passed'] else 'FAIL'}"
        )
        cause = report["root_cause"]
        after = cause["after"]
        print(
            f"  root-cause residual after restoring rounded constants: "
            f"{after['max_position_m']:.6e} m, {after['max_orientation_rad']:.6e} rad"
        )
        if not residual["passed"]:
            failed = True
        if robot != "rizon4_bimanual" and not cause["dropped"]:
            print("  root-cause rewrite did not lower the residual")
            failed = True
    if failed:
        raise SystemExit(1)
    print(json.dumps({"robots": robots, "status": "pass"}))


if __name__ == "__main__":
    main()
