"""Shared protocol constants for the CPU MVP."""

from __future__ import annotations

DEFAULT_POSITION_TOL_M = 0.001  # 1 mm
DEFAULT_ORIENTATION_TOL_RAD = 0.01
DEFAULT_DT = 0.01
DEFAULT_MAX_STEPS = 200
DEFAULT_WARMUP_STEPS = 5
DEFAULT_REPEATS = 3
DEFAULT_SEED = 0

RANKING_CATEGORIES = (
    "single_shot_ik",
    "qp_wbc",
    "trajectory_optimization",
    "batched_gpu_learned",
)

# Libraries in the CPU MVP and the ranking category they compete in.
# Differential QP / velocity IK libraries share qp_wbc.
# PyRoki CPU solves a nonlinear least-squares problem per query (single-shot).
# The Pinocchio DLS/LM stepper is a floor baseline, reported beside qp_wbc
# tracking and as iterated single-shot IK, never mixed into GPU batch ranks.
LIBRARY_CATEGORIES = {
    "embodik": "qp_wbc",
    "mink": "qp_wbc",
    "pink": "qp_wbc",
    "placo": "qp_wbc",
    "dls": "qp_wbc",
    "pyroki": "single_shot_ik",
}

SETTINGS_COLUMNS = ("recommended", "tuned")
