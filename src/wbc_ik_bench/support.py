"""Shared G1 support-polygon helpers.

The judge scores CoM against an axis-aligned box around the two feet,
expanded by a 6 cm foot half-length. Adapters that can express a CoM
constraint use the same box.
"""

from __future__ import annotations

import numpy as np

FOOT_HALF_LENGTH_M = 0.06
FOOT_FRAMES = ("left_ankle_roll_link", "right_ankle_roll_link")


def support_box(
    pin, model, data, q: np.ndarray, margin_m: float = FOOT_HALF_LENGTH_M
) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """Return (lo_xy, hi_xy, polygon_xy) for the current foot placement."""

    q = np.asarray(q, dtype=float).reshape(-1)
    pin.forwardKinematics(model, data, q)
    pin.updateFramePlacements(model, data)
    feet = []
    for frame in FOOT_FRAMES:
        if model.existFrame(frame):
            feet.append(np.asarray(data.oMf[model.getFrameId(frame)].translation[:2], dtype=float))
    if len(feet) < 2:
        raise RuntimeError("G1 support box needs both ankle frames")
    feet_xy = np.vstack(feet)
    lo = feet_xy.min(axis=0) - float(margin_m)
    hi = feet_xy.max(axis=0) + float(margin_m)
    polygon = np.array(
        [[lo[0], lo[1]], [hi[0], lo[1]], [hi[0], hi[1]], [lo[0], hi[1]]],
        dtype=float,
    )
    return lo, hi, polygon


def project_com_target(
    com: np.ndarray, lo: np.ndarray, hi: np.ndarray
) -> np.ndarray:
    """Hold CoM when it is inside the box; otherwise project onto the box."""

    target = np.asarray(com, dtype=float).reshape(3).copy()
    target[0] = float(np.clip(target[0], lo[0], hi[0]))
    target[1] = float(np.clip(target[1], lo[1], hi[1]))
    return target


def com_outside_error(com: np.ndarray, lo: np.ndarray, hi: np.ndarray) -> np.ndarray:
    """XY error that is zero inside the box and points back in when outside."""

    com = np.asarray(com, dtype=float).reshape(-1)
    err = np.zeros(2, dtype=float)
    if com[0] < lo[0]:
        err[0] = lo[0] - com[0]
    elif com[0] > hi[0]:
        err[0] = hi[0] - com[0]
    if com[1] < lo[1]:
        err[1] = lo[1] - com[1]
    elif com[1] > hi[1]:
        err[1] = hi[1] - com[1]
    return err
