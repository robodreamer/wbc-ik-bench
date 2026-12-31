#!/usr/bin/env python3
"""Publish MJCF/URDF FK discrepancy for each canonical robot."""

from __future__ import annotations

import argparse
import json
import sys

from wbc_ik_bench.fk_parity import check_fk_parity
from wbc_ik_bench.robot import available_robots


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--robot", action="append", dest="robots")
    parser.add_argument("--samples", type=int, default=32)
    parser.add_argument("--seed", type=int, default=0)
    parser.add_argument("--include-optional", action="store_true")
    args = parser.parse_args()
    robots = args.robots or available_robots(include_optional=args.include_optional)
    report = [
        check_fk_parity(name, n_samples=args.samples, seed=args.seed) for name in robots
    ]
    json.dump(report, sys.stdout, indent=2)
    sys.stdout.write("\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
