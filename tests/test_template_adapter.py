"""Template adapter contract test."""

from __future__ import annotations

import numpy as np

from wbc_ik_bench.adapters.base import Adapter, RobotSpec, TaskSpec
from wbc_ik_bench.adapters.template import TemplateAdapter


def test_template_adapter_contract() -> None:
    adapter = TemplateAdapter()
    assert isinstance(adapter, Adapter)
    robot = RobotSpec(
        name="panda",
        urdf_path="robots/panda/urdf/panda.urdf",
        mjcf_path="robots/panda/mjcf/panda.xml",
        floating_base=False,
        ee_frames={"ee": "panda_hand"},
        home_q=np.zeros(9),
        joint_names=[],
        nq=9,
        nv=9,
    )
    task = TaskSpec(
        name="reach",
        robot="panda",
        category="qp_wbc",
        mode="one_shot",
        dt=0.01,
        max_steps=2,
        position_tol_m=0.001,
        orientation_tol_rad=0.01,
        frames=["ee"],
        constraints={},
        problems=[],
    )
    adapter.load(robot, task, {})
    adapter.reset(robot.home_q)
    result = adapter.step(robot.home_q, {"ee": np.eye(4)}, 0.01)
    assert result.q_next.shape == (9,)
    assert set(adapter.capabilities()) >= {"priorities", "collision", "limits", "batch"}
