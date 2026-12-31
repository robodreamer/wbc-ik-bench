"""Minimal CLI used by CI and later runner/report entry points."""

from __future__ import annotations

import argparse
import sys

from wbc_ik_bench.schema import validate_results_dir


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="wbc-ik-bench")
    sub = parser.add_subparsers(dest="cmd", required=True)

    validate = sub.add_parser("validate-results", help="Validate a results directory")
    validate.add_argument("results_dir")

    args = parser.parse_args(argv)
    if args.cmd == "validate-results":
        counts = validate_results_dir(args.results_dir)
        print(f"ok rows={counts['rows']}")
        return 0
    return 1


if __name__ == "__main__":
    sys.exit(main())
