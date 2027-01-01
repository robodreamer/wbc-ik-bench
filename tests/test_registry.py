"""Task, suite, and solver registry tests."""

from __future__ import annotations

from wbc_ik_bench.cli import main
from wbc_ik_bench.plugins import list_solvers
from wbc_ik_bench.registry import get_suite, get_task, list_suites, list_tasks, solver_supports
from wbc_ik_bench.tasks import load_task


def test_versioned_task_ids_resolve() -> None:
    spec = get_task("reach/panda-v0")
    assert spec.robot == "panda"
    assert spec.extra["id"] == "reach/panda-cold-v0"
    legacy = load_task("reach/panda-cold-v0")
    assert legacy.extra["id"] == "reach/panda-cold-v0"


def test_core_suite_lists_mvp_tasks() -> None:
    suite = get_suite("mvp")
    assert "reach/panda-cold-v0" in suite["tasks"]
    assert "reach/panda-warm-v0" in suite["tasks"]
    assert "wholebody/g1-hold-posture-v0" in suite["tasks"]
    assert "collision/g1-self-v0" in suite["tasks"]
    assert "collision/panda-boxes-v0" not in suite["tasks"]
    ids = {row["id"] for row in list_tasks()}
    assert "limits/panda-v0" in ids
    suite_ids = {row["id"] for row in list_suites()}
    assert {"mvp", "deferred-v0", "gpu-batch-v0", "retarget-v0"} <= suite_ids


def test_unsupported_collision_is_not_a_capability_match() -> None:
    ok, reason = solver_supports({"collision": False, "batch": False}, {"collision": True})
    assert ok is False
    assert reason is not None


def test_cli_list_tasks(capsys) -> None:
    assert main(["list", "tasks"]) == 0
    out = capsys.readouterr().out
    assert "reach/panda-cold-v0" in out


def test_builtin_solvers_are_listed() -> None:
    names = {row["name"] for row in list_solvers()}
    assert {"dls", "embodik", "mink", "pink", "placo", "pyroki"} <= names
