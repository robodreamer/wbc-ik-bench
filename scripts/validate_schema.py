#!/usr/bin/env python3
"""Validate a results directory against the published schema."""

from __future__ import annotations

import argparse
import sys

from wbc_ik_bench.schema import validate_results_dir


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("results_dir")
    args = parser.parse_args()
    counts = validate_results_dir(args.results_dir)
    print(f"ok rows={counts['rows']}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
