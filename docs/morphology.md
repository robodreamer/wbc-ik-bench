# Morphology suite

`morphology-v0` reuses the mvp scoring rules: raw solver output, no configuration clipping, `1e-6` rad joint and velocity limit tolerance, violations counted over every step, and compile time kept outside timed solves.

## Consistency gate

The URDF is the source of truth for kinematics and limits. The MJCF is a cross-check.

1. Fit one constant base transform and one constant tool transform per end effector from a single configuration.
2. Require those same transforms to reproduce forward kinematics over at least 200 random configurations within `1e-6` m and `1e-6` rad. A residual that changes with the configuration fails.
3. Joint limits may differ by at most `1e-4` rad, or by the MJCF printed precision. Otherwise the URDF limits are used and the difference is recorded.
4. Joint order and zero offsets are reported as an explicit name map plus a constant offset. No other adjustment is allowed.

| Robot | Fitted transforms | Residual after the fit | Result |
|---|---|---|---|
| Franka FR3 Duo | Base translation `z = 0.030814587` m. Tool identity. Joint order matches. | `1.069e-6` m, `8.916e-7` rad | excluded, position residual is above `1e-6` m |
| YAM, cited URDF `d4efb66d` | Tool identity. Pinocchio order is `joint1`..`joint6`. | `9.221e-6` m, `2.618e-5` rad | excluded. MJCF joint2 upper limit is `3.66519` versus URDF `3.14159`; joint6 is `±2.0944` versus URDF `±3.14159` |
| YAM v1 URDF | not paired | model has `nq = 8` and no `link_6` | different model from the Menagerie source |
| Rizon4 + Rizon4R | Right arm matches mirrored Rizon4 with tool `diag(-1, 1, -1)`. Published pair residual `8.968e-16` m, `5.162e-8` rad | passes | used |
| RB-Y1 M 1.3 | Base `z = -0.0159995` m. Tool `diag(1, -1, -1)` on both hands. Gripper map `q_mj = -q_urdf`. | `1.242e-6` m, `8.650e-7` rad | excluded, position residual is above `1e-6` m |
| RB-Y1 A 1.2 | Base identity. Tool identity against `EE_BODY_L` and `EE_BODY_R`. | `1.293e-6` m, `8.648e-7` rad | excluded, position residual is above `1e-6` m |

RB-Y1 A Pinocchio error before preprocessing: `joint [right_wheel]: limit has no effort`. The fetch note records that adding `effort="0"` to the continuous wheel limits lets Pinocchio load the file. That change does not alter kinematics. The robot is still excluded by the residual.

Mount spacing for the published pair follows `config/dual_arm_mounting.yaml`: left `y = 1.0` m, right `y = 0.0` m.

## PyRoki

The two-hand failure was a target mix-up. `jaxls` can stack the two pose costs in either order. The adapter used to write the left target into whichever pose cost appeared first. When the right-hand cost was stacked first, each arm chased the other hand's target and the error exceeded 1 m. Targets are now matched by link index.

## Carry

The final carry waypoint is reachable. A stored configuration in `problems/morphology_rizon_carry.yaml` meets `1 mm / 0.01 rad` with zero joint-limit violation. The `1 mm` band is the same success rule as the mvp suite. Round-1 solvers ended about `1.6` mm from the last waypoint, outside that band.

## N/A

| Solver | Task | Reason |
|---|---|---|
| none | | PyRoki runs on the morphology reach and carry tasks. |
