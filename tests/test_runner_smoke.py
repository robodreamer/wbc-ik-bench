"""Tiny CPU runner smoke: one solver, one task, schema-valid results."""

from __future__ import annotations

from pathlib import Path

import pinocchio  # noqa: F401

from wbc_ik_bench.report import write_report
from wbc_ik_bench.runner import run_benchmark
from wbc_ik_bench.schema import validate_results_dir


def test_runner_mink_reach_smoke(tmp_path: Path) -> None:
    result = run_benchmark(
        suite="mvp",
        solvers=["mink"],
        task_ids=["reach/panda-warm-v0"],
        repeats=1,
        max_problems=1,
        out_dir=str(tmp_path / "run"),
    )
    counts = validate_results_dir(result["results_dir"])
    assert counts["rows"] >= 1
    report = write_report(result["results_dir"], tmp_path / "report.md")
    text = Path(report).read_text()
    assert "qp_wbc" in text or "mink" in text
