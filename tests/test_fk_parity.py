"""FK parity between canonical MJCF and URDF models."""

from __future__ import annotations

from wbc_ik_bench.fk_parity import check_fk_parity


def test_panda_fk_parity() -> None:
    report = check_fk_parity("panda", n_samples=16, seed=0)
    assert report["pin_nq"] == report["mjcf_nq"] == 9
    # Models agree well below the 1 mm success band.
    assert report["max_position_discrepancy_m_overall"] < 1e-4
    assert report["max_orientation_discrepancy_rad_overall"] < 1e-3


def test_g1_fk_parity() -> None:
    report = check_fk_parity("g1", n_samples=16, seed=1)
    assert report["pin_nq"] == report["mjcf_nq"] == 36
    assert report["pin_nv"] == report["mjcf_nv"] == 35
    assert report["max_position_discrepancy_m_overall"] < 1e-4
    assert report["max_orientation_discrepancy_rad_overall"] < 1e-3
