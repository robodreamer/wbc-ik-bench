"""Adapter registry. Missing libraries raise AdapterNotAvailable."""

from __future__ import annotations

from wbc_ik_bench.adapters.base import AdapterNotAvailable
from wbc_ik_bench.adapters.dls import DlsAdapter

ADAPTER_NAMES = ("dls", "embodik", "mink", "pink", "placo", "pyroki")


def make_adapter(name: str):
    if name == "dls":
        return DlsAdapter()
    if name == "embodik":
        from wbc_ik_bench.adapters.embodik_adapter import EmbodiKAdapter

        return EmbodiKAdapter()
    if name == "mink":
        from wbc_ik_bench.adapters.mink_adapter import MinkAdapter

        return MinkAdapter()
    if name == "pink":
        from wbc_ik_bench.adapters.pink_adapter import PinkAdapter

        return PinkAdapter()
    if name == "placo":
        from wbc_ik_bench.adapters.placo_adapter import PlacoAdapter

        return PlacoAdapter()
    if name == "pyroki":
        from wbc_ik_bench.adapters.pyroki_adapter import PyrokiAdapter

        return PyrokiAdapter()
    raise AdapterNotAvailable(f"unknown adapter '{name}'")


def probe_adapters() -> dict[str, dict]:
    report = {}
    for name in ADAPTER_NAMES:
        try:
            adapter = make_adapter(name)
            report[name] = {
                "available": True,
                "version": adapter.version,
                "qp_solver": adapter.qp_solver,
                "reason": None,
            }
        except Exception as exc:  # noqa: BLE001
            report[name] = {
                "available": False,
                "version": None,
                "qp_solver": None,
                "reason": str(exc),
            }
    return report
