"""Results schema, manifest schema, and validation helpers."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from jsonschema import Draft202012Validator

from wbc_ik_bench.constants import (
    DEFAULT_ORIENTATION_TOL_RAD,
    DEFAULT_POSITION_TOL_M,
    RANKING_CATEGORIES,
)

RESULTS_SCHEMA_VERSION = "1.0.0"

MANIFEST_SCHEMA: dict[str, Any] = {
    "$schema": "https://json-schema.org/draft/2020-12/schema",
    "title": "wbc-ik-bench run manifest",
    "type": "object",
    "required": [
        "schema_version",
        "run_id",
        "timestamp_utc",
        "bench_git_commit",
        "libraries",
        "hardware",
        "thread_settings",
        "seeds",
        "tolerances",
        "budgets",
        "settings_column",
    ],
    "properties": {
        "schema_version": {"type": "string"},
        "run_id": {"type": "string", "minLength": 1},
        "timestamp_utc": {"type": "string"},
        "bench_git_commit": {"type": "string"},
        "libraries": {
            "type": "object",
            "additionalProperties": {
                "type": "object",
                "required": ["version", "qp_solver", "category", "available"],
                "properties": {
                    "version": {"type": "string"},
                    "commit": {"type": ["string", "null"]},
                    "qp_solver": {"type": "string"},
                    "category": {"enum": list(RANKING_CATEGORIES)},
                    "available": {"type": "boolean"},
                    "unavailable_reason": {"type": ["string", "null"]},
                    "setup_time_s": {"type": ["number", "null"]},
                    "jit_compile_time_s": {
                        "type": ["number", "object", "null"],
                    },
                    "jit_compile_time_by_task_s": {"type": ["object", "null"]},
                    "resolved_settings": {"type": ["object", "null"]},
                },
            },
        },
        "hardware": {
            "type": "object",
            "required": ["cpu_model", "cpu_count", "ram_gb", "os", "python"],
            "properties": {
                "cpu_model": {"type": "string"},
                "cpu_count": {"type": "integer"},
                "ram_gb": {"type": "number"},
                "os": {"type": "string"},
                "python": {"type": "string"},
                "gpu": {"type": ["string", "null"]},
                "cuda": {"type": ["string", "null"]},
                "driver": {"type": ["string", "null"]},
            },
        },
        "thread_settings": {
            "type": "object",
            "required": ["OMP_NUM_THREADS", "MKL_NUM_THREADS"],
            "additionalProperties": {"type": ["string", "integer", "null"]},
        },
        "seeds": {"type": "array", "items": {"type": "integer"}},
        "tolerances": {
            "type": "object",
            "required": ["position_m", "orientation_rad"],
            "properties": {
                "position_m": {"type": "number"},
                "orientation_rad": {"type": "number"},
            },
        },
        "budgets": {
            "type": "object",
            "required": ["dt", "max_steps", "repeats"],
            "properties": {
                "dt": {"type": "number"},
                "max_steps": {"type": "integer"},
                "repeats": {"type": "integer"},
                "warmup_steps": {"type": "integer"},
            },
        },
        "settings_column": {"enum": ["recommended", "tuned", "autotuned", "common_backend"]},
        "notes": {"type": "string"},
        "fk_parity": {"type": "object"},
    },
}

ROW_SCHEMA: dict[str, Any] = {
    "$schema": "https://json-schema.org/draft/2020-12/schema",
    "title": "wbc-ik-bench result row",
    "type": "object",
    "required": [
        "library",
        "robot",
        "task",
        "problem_id",
        "repeat",
        "step",
        "batch_size",
        "solve_time_s",
        "pos_err_m",
        "ori_err_rad",
        "joint_limit_violation",
        "velocity_limit_violation",
        "min_collision_distance",
        "com_margin",
        "solver_status",
        "success",
        "qp_solver",
        "category",
        "settings_column",
        "mode",
    ],
    "properties": {
        "library": {"type": "string"},
        "robot": {"type": "string"},
        "task": {"type": "string"},
        "problem_id": {"type": "string"},
        "repeat": {"type": "integer", "minimum": 0},
        "step": {"type": "integer", "minimum": 0},
        "batch_size": {"type": "integer", "minimum": 1},
        "solve_time_s": {"type": "number", "minimum": 0},
        "pos_err_m": {
            "type": "object",
            "additionalProperties": {"type": "number"},
        },
        "ori_err_rad": {
            "type": "object",
            "additionalProperties": {"type": "number"},
        },
        "joint_limit_violation": {"type": "number"},
        "velocity_limit_violation": {"type": "number"},
        "min_collision_distance": {"type": ["number", "null"]},
        "com_margin": {"type": ["number", "null"]},
        "solver_status": {"type": "string"},
        "success": {"type": "boolean"},
        "pose_success": {"type": "boolean"},
        "balance_success": {"type": ["boolean", "null"]},
        "qp_solver": {"type": "string"},
        "category": {"enum": list(RANKING_CATEGORIES)},
        "settings_column": {"enum": ["recommended", "tuned", "autotuned", "common_backend"]},
        "mode": {"enum": ["one_shot", "tracking"]},
        "binding_overhead_s": {"type": ["number", "null"]},
        "constraint_ignored": {"type": "boolean"},
        "peak_rss_bytes": {"type": ["integer", "null"]},
        "suite": {"type": "string"},
        "problem_split": {"enum": ["scored", "appendix"]},
    },
}


def _validator(schema: dict[str, Any]) -> Draft202012Validator:
    return Draft202012Validator(schema)


def _open_rows(root: Path):
    import gzip

    plain = root / "rows.jsonl"
    if plain.is_file():
        return plain.open()
    return gzip.open(root / "rows.jsonl.gz", "rt")


def validate_manifest(manifest: dict[str, Any]) -> None:
    _validator(MANIFEST_SCHEMA).validate(manifest)


def validate_row(row: dict[str, Any]) -> None:
    _validator(ROW_SCHEMA).validate(row)


def validate_results_dir(results_dir: str | Path) -> dict[str, int]:
    """Validate manifest.json and rows.jsonl. Returns counts."""

    root = Path(results_dir)
    manifest_path = root / "manifest.json"
    rows_path = root / "rows.jsonl"
    rows_gz = root / "rows.jsonl.gz"
    if not manifest_path.is_file():
        raise FileNotFoundError(f"missing manifest: {manifest_path}")
    if not rows_path.is_file() and not rows_gz.is_file():
        raise FileNotFoundError(f"missing rows: {rows_path} or {rows_gz}")

    manifest = json.loads(manifest_path.read_text())
    validate_manifest(manifest)

    n_rows = 0
    opener = _open_rows(root)
    with opener as handle:
        for line_no, line in enumerate(handle, start=1):
            line = line.strip()
            if not line:
                continue
            try:
                row = json.loads(line)
            except json.JSONDecodeError as exc:
                raise ValueError(f"{rows_path}:{line_no}: invalid JSON") from exc
            try:
                validate_row(row)
            except Exception as exc:
                raise ValueError(f"{rows_path}:{line_no}: {exc}") from exc
            n_rows += 1
    return {"rows": n_rows}


def default_tolerances() -> dict[str, float]:
    return {
        "position_m": DEFAULT_POSITION_TOL_M,
        "orientation_rad": DEFAULT_ORIENTATION_TOL_RAD,
    }
