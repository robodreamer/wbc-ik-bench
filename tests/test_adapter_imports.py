"""Every MVP adapter must import in the CPU environment."""

from __future__ import annotations

import pinocchio  # noqa: F401  # load before PlaCo if that adapter is imported

from wbc_ik_bench.adapters.registry import ADAPTER_NAMES, make_adapter


def test_every_adapter_imports() -> None:
    for name in ADAPTER_NAMES:
        adapter = make_adapter(name)
        assert adapter.name == name
        caps = adapter.capabilities()
        assert "collision" in caps
        assert "qp_solver" in caps
