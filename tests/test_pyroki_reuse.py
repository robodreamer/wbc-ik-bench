"""PyRoki must compile once, then reuse the analyzed problem."""

from __future__ import annotations

import logging
import time

import numpy as np
import pytest

from wbc_ik_bench.adapters.registry import make_adapter, probe_adapters
from wbc_ik_bench.robot import robot_spec_from_yaml
from wbc_ik_bench.tasks import load_task


class _CompileCounter(logging.Handler):
    def __init__(self) -> None:
        super().__init__()
        self.count = 0

    def emit(self, record: logging.LogRecord) -> None:
        message = record.getMessage()
        if message.startswith("Compiling ") or "Finished XLA compilation" in message:
            self.count += 1


def _solve_ms(adapter, q, targets, dt) -> float:
    t0 = time.perf_counter()
    adapter.step(q, targets, dt)
    return (time.perf_counter() - t0) * 1000.0


@pytest.mark.parametrize(
    "task_id",
    ["t1_panda_reach", "t1_g1_arm_reach"],
)
def test_pyroki_second_and_third_solves_do_not_compile(task_id: str) -> None:
    probe = probe_adapters()["pyroki"]
    if not probe["available"]:
        pytest.skip(f"pyroki unavailable: {probe['reason']}")

    import jax

    jax.config.update("jax_log_compiles", True)
    task = load_task(task_id)
    robot = robot_spec_from_yaml(task.robot)
    problem = task.problems[0]
    q = np.asarray(problem["q0"], dtype=float)
    targets = {
        key: np.asarray(value, dtype=float).reshape(4, 4)
        for key, value in problem["targets"].items()
    }
    adapter = make_adapter("pyroki")
    adapter.load(robot, task, {"settings": "recommended"})
    # First solve compiles.
    adapter.warmup(q, targets)

    counter = _CompileCounter()
    loggers = [
        logging.getLogger("jax._src.interpreters.pxla"),
        logging.getLogger("jax._src.dispatch"),
        logging.getLogger("jax"),
    ]
    for logger in loggers:
        logger.addHandler(counter)
        logger.setLevel(logging.WARNING)
    try:
        warm_ms = [
            _solve_ms(adapter, q, targets, task.dt),
            _solve_ms(adapter, q, targets, task.dt),
        ]
    finally:
        for logger in loggers:
            logger.removeHandler(counter)

    assert counter.count == 0, f"{task_id} recompiled {counter.count} times"
    # Warm solves must be far below the pre-cache rebuild cost.
    assert max(warm_ms) < 500.0, f"{task_id} warm solves {warm_ms} ms"
    print(f"{task_id} warm solve ms: {warm_ms[0]:.2f}, {warm_ms[1]:.2f}")


def _problem_inputs(task_id: str) -> tuple:
    task = load_task(task_id)
    robot = robot_spec_from_yaml(task.robot)
    problem = task.problems[0]
    q = np.asarray(problem["q0"], dtype=float)
    targets = {
        key: np.asarray(value, dtype=float).reshape(4, 4)
        for key, value in problem["targets"].items()
    }
    return task, robot, q, targets


def test_pyroki_g1_then_panda_timed_solves_do_not_compile() -> None:
    """Runner order reloads Panda after G1. Timed solves must not compile."""

    probe = probe_adapters()["pyroki"]
    if not probe["available"]:
        pytest.skip(f"pyroki unavailable: {probe['reason']}")

    import jax

    jax.config.update("jax_log_compiles", True)
    adapter = make_adapter("pyroki")
    counter = _CompileCounter()
    loggers = [
        logging.getLogger("jax._src.interpreters.pxla"),
        logging.getLogger("jax._src.dispatch"),
        logging.getLogger("jax"),
    ]
    for logger in loggers:
        logger.addHandler(counter)
        logger.setLevel(logging.WARNING)

    timed_compiles = 0
    timed_ms = []
    try:
        for task_id in ("t1_g1_arm_reach", "t4_panda_limits"):
            task, robot, q, targets = _problem_inputs(task_id)
            adapter.load(robot, task, {"settings": "recommended"})
            adapter.warmup(q, targets)
            before = counter.count
            t0 = time.perf_counter()
            result = adapter.step(q, targets, task.dt)
            timed_ms.append((time.perf_counter() - t0) * 1000.0)
            timed_compiles += counter.count - before
            assert result.extras.get("solve_includes_jit") is False
            assert result.extras.get("compile_time_s") == 0.0
    finally:
        for logger in loggers:
            logger.removeHandler(counter)

    assert timed_compiles == 0, f"timed solves compiled {timed_compiles} times"
    assert max(timed_ms) < 500.0, f"timed solves {timed_ms} ms"
    print(f"G1 then Panda timed solve ms: {timed_ms}")
