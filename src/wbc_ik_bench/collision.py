"""Shared collision primitives used by adapters and the judge."""

from __future__ import annotations

from typing import Any

import numpy as np
import yaml

from wbc_ik_bench.paths import ROBOTS_DIR


def load_collision_spec(robot_name: str) -> dict[str, Any]:
    path = ROBOTS_DIR / robot_name / "collision_primitives.yaml"
    if not path.is_file():
        return {}
    data = yaml.safe_load(path.read_text()) or {}
    return data


def load_primitives(robot_name: str) -> list[dict[str, Any]]:
    return list(load_collision_spec(robot_name).get("primitives") or [])


def load_allowed_pairs(robot_name: str) -> set[tuple[str, str]]:
    """Pairs excluded from the judge distance, stored undirected."""

    pairs = set()
    for item in load_collision_spec(robot_name).get("allowed_pairs") or []:
        a, b = str(item[0]), str(item[1])
        pairs.add(tuple(sorted((a, b))))
    return pairs


def min_sphere_distance(
    centers: dict[str, np.ndarray], primitives: list[dict[str, Any]]
) -> float | None:
    radii = {item["body"]: float(item["radius_m"]) for item in primitives}
    names = [name for name in centers if name in radii]
    if len(names) < 2:
        return None
    min_dist = np.inf
    for i, a in enumerate(names):
        for b in names[i + 1 :]:
            dist = float(np.linalg.norm(centers[a] - centers[b]) - radii[a] - radii[b])
            if dist < min_dist:
                min_dist = dist
    return float(min_dist)
