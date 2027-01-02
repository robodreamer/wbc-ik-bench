"""Standard CLI: wbcbench list | run | report."""

from __future__ import annotations

import argparse
import json
import sys

from wbc_ik_bench.plugins import list_solvers
from wbc_ik_bench.registry import list_suites, list_tasks
from wbc_ik_bench.schema import validate_results_dir


def _print_table(rows: list[dict], columns: list[str]) -> None:
    if not rows:
        print("(none)")
        return
    widths = {col: max(len(col), *(len(str(row.get(col, ""))) for row in rows)) for col in columns}
    header = "  ".join(col.ljust(widths[col]) for col in columns)
    print(header)
    print("  ".join("-" * widths[col] for col in columns))
    for row in rows:
        print("  ".join(str(row.get(col, "")).ljust(widths[col]) for col in columns))


def cmd_list(args: argparse.Namespace) -> int:
    kind = args.kind
    if kind in {"tasks", "all"}:
        print("tasks")
        _print_table(list_tasks(), ["id", "robot", "suite", "category", "mode"])
        if kind == "all":
            print()
    if kind in {"suites", "all"}:
        print("suites")
        rows = [
            {
                "id": row["id"],
                "status": row["status"],
                "n_tasks": len(row["tasks"]),
            }
            for row in list_suites()
        ]
        _print_table(rows, ["id", "status", "n_tasks"])
        if kind == "all":
            print()
    if kind in {"solvers", "all"}:
        print("solvers")
        rows = []
        for row in list_solvers():
            caps = row.get("capabilities") or {}
            rows.append(
                {
                    "name": row["name"],
                    "available": row["available"],
                    "version": row.get("version") or "",
                    "qp_solver": row.get("qp_solver") or "",
                    "collision": caps.get("collision", ""),
                    "com": caps.get("com_constraint", ""),
                    "batch": caps.get("batch", ""),
                }
            )
        _print_table(
            rows, ["name", "available", "version", "qp_solver", "collision", "com", "batch"]
        )
    return 0


def cmd_run(args: argparse.Namespace) -> int:
    from wbc_ik_bench.runner import run_benchmark

    result = run_benchmark(
        suite=args.suite,
        solvers=args.solver,
        task_ids=args.task,
        settings=args.settings,
        repeats=args.repeats,
        max_problems=args.max_problems,
        out_dir=args.out,
    )
    print(json.dumps({"run_id": result["run_id"], "results_dir": result["results_dir"]}, indent=2))
    return 0


def cmd_report(args: argparse.Namespace) -> int:
    from wbc_ik_bench.report import write_report

    path = write_report(args.results_dir, args.out)
    print(path)
    return 0


def cmd_validate(args: argparse.Namespace) -> int:
    counts = validate_results_dir(args.results_dir)
    print(f"ok rows={counts['rows']}")
    return 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="wbcbench")
    sub = parser.add_subparsers(dest="cmd", required=True)

    list_parser = sub.add_parser("list", help="List tasks, suites, or solvers")
    list_parser.add_argument(
        "kind", nargs="?", default="all", choices=["all", "tasks", "suites", "solvers"]
    )
    list_parser.set_defaults(func=cmd_list)

    run_parser = sub.add_parser("run", help="Run a suite or task")
    run_parser.add_argument("--suite", default="mvp")
    run_parser.add_argument("--solver", action="append", dest="solver")
    run_parser.add_argument("--task", action="append", dest="task")
    run_parser.add_argument(
        "--settings",
        default="recommended",
        choices=["recommended", "tuned", "autotuned", "common_backend"],
    )
    run_parser.add_argument("--repeats", type=int, default=1)
    run_parser.add_argument("--max-problems", type=int, default=None)
    run_parser.add_argument("--out", default=None)
    run_parser.set_defaults(func=cmd_run)

    report_parser = sub.add_parser(
        "report", help="Write a leaderboard report from a results directory"
    )
    report_parser.add_argument("results_dir")
    report_parser.add_argument("--out", default=None)
    report_parser.set_defaults(func=cmd_report)

    validate = sub.add_parser("validate-results", help="Validate a results directory")
    validate.add_argument("results_dir")
    validate.set_defaults(func=cmd_validate)

    args = parser.parse_args(argv)
    return int(args.func(args))


if __name__ == "__main__":
    sys.exit(main())
