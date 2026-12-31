"""Solver plug-in discovery.

Third parties register an adapter class under the ``wbcbench.solvers`` entry
point group. Built-in adapters are also listed here so ``wbcbench list`` works
from a source checkout before entry points are installed.
"""

from __future__ import annotations

from importlib.metadata import entry_points
from typing import Any

from wbc_ik_bench.adapters.base import AdapterNotAvailable
from wbc_ik_bench.adapters.registry import ADAPTER_NAMES, make_adapter, probe_adapters

ENTRY_POINT_GROUP = "wbcbench.solvers"


def builtin_solvers() -> tuple[str, ...]:
    return ADAPTER_NAMES


def discover_entry_points() -> dict[str, Any]:
    found = {}
    try:
        eps = entry_points()
        if hasattr(eps, "select"):
            selected = eps.select(group=ENTRY_POINT_GROUP)
        else:
            selected = eps.get(ENTRY_POINT_GROUP, [])
    except Exception:
        selected = []
    for ep in selected:
        found[ep.name] = ep
    return found


def list_solvers() -> list[dict[str, Any]]:
    probed = probe_adapters()
    extras = discover_entry_points()
    rows = []
    names = list(ADAPTER_NAMES) + [name for name in extras if name not in ADAPTER_NAMES]
    for name in names:
        info = probed.get(
            name,
            {
                "available": name in extras,
                "version": None,
                "qp_solver": None,
                "reason": None,
            },
        )
        caps = {}
        if info.get("available") and name in ADAPTER_NAMES:
            try:
                caps = make_adapter(name).capabilities()
            except Exception as exc:  # noqa: BLE001
                info = {**info, "available": False, "reason": str(exc)}
        rows.append(
            {
                "name": name,
                "available": bool(info.get("available")),
                "version": info.get("version"),
                "qp_solver": info.get("qp_solver") or caps.get("qp_solver"),
                "capabilities": caps,
                "reason": info.get("reason"),
                "source": "builtin" if name in ADAPTER_NAMES else "entry_point",
            }
        )
    return rows


def load_solver(name: str):
    if name in ADAPTER_NAMES:
        return make_adapter(name)
    extras = discover_entry_points()
    if name not in extras:
        raise AdapterNotAvailable(f"unknown solver '{name}'")
    cls = extras[name].load()
    return cls()
