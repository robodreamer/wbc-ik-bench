# Morphology suite

`morphology-v0` reuses the mvp scoring rules: raw solver output, no configuration clipping, `1e-6` rad joint and velocity limit tolerance, violations counted over every step, and compile time kept outside timed solves.

## Gate decisions

These rules replace the round-2 gate.

1. Rizon mount spacing stays at the vendor value in `flexiv_description` `config/dual_arm_mounting.yaml`: left `y = 1.0` m, right `y = 0.0` m.
2. The URDF is the source of truth for kinematics and joint limits. The bench scores and solves against the URDF limits. MJCF limit differences are recorded and do not fail the gate.
3. Forward-kinematics agreement uses one constant base transform and one constant tool transform per end effector. Both are fitted from the neutral configuration and then held fixed. There is no per-configuration fit.
4. The success band is `1 mm` (`0.001` m) and `0.01` rad. The gate threshold is 1% of that band: `1e-5` m and `1e-4` rad. The maximum residual over 250 random in-limit configurations must stay inside those thresholds.
5. Joint order, sign, and offset are the data file `robots/morphology_joint_map.yaml`. The map is `q_mj = sign * q_pin + offset`.

## Fetch

`scripts/fetch_robots.py` calls `scripts/fetch_morphology.py`. A clean checkout plus that script rebuilds every morphology model.

- YAM comes from `i2rt-robotics/i2rt` at `d4efb66d81bd8bde42909880b16591d4af82e8c0`. The cited tree contains one arm, `robot_models/yam/yam.urdf`. Mesh paths `package://assets/` are rewritten to `assets/`.
- RB-Y1 M and RB-Y1 A come from `RainbowRobotics/rby1-sdk` at `dc2b2c35cfc41f9dc0a2793540e94ec25566e8a1`.
- RB-Y1 A wheel limits ship without `effort`. Pinocchio rejects that file with `joint [right_wheel]: limit has no effort`. The fetch script writes `effort="0"` on `left_wheel` and `right_wheel`. The patch does not change kinematics.
- After that parse check, the fetch script fixes every wheel joint. RB-Y1 M wheels are continuous and have no velocity limit, which PyRoki rejects. The scored tasks hold the base fixed, so the wheels stay at zero.
- RB-Y1 collision tags use the nonstandard `capsule` element, and the file also contains a `mobile` element. The fetch script replaces each capsule with a cylinder of the same radius and length, and drops `mobile`. yourdfpy and Pinocchio can then load the file. Joint origins and limits stay as published.
- The scored RB-Y1 model keeps the wheeled base fixed. The suite does not treat RB-Y1 A as a holonomic base.

## Residuals

Measured by `scripts/check_morphology_consistency.py` with seed 0 and 250 configurations. Thresholds: `1e-5` m and `1e-4` rad.

| Robot | Max position | Max orientation | After restoring the rounded constants | Result |
|---|---|---|---|---|
| FR3 Duo | `1.717e-6` m | `1.770e-6` rad | `2.764e-8` m, `0` rad | included |
| YAM | `9.245e-6` m | `2.618e-5` rad | `2.770e-14` m, `0` rad | included |
| Rizon4 + Rizon4R | `9.007e-16` m | `5.960e-8` rad | unchanged, already roundoff | included |
| RB-Y1 M | `1.235e-6` m | `8.653e-7` rad | `1.000e-6` m, `6.664e-8` rad | included |
| RB-Y1 A | `1.210e-6` m | `8.650e-7` rad | `9.978e-7` m, `6.989e-8` rad | included |

No candidate is excluded.

## Root causes

- FR3 Duo. Menagerie writes the mount quaternion as `0.865807 -0.436878 0.0222879 -0.242939` and the half-turn joints as `0.707107`. The URDF mount rpy is `-0.89334809 -0.17456074 -0.46334506`, whose quaternion is `0.86580667 -0.43687832 0.02228791 -0.24293906`. Replacing those MJCF quaternions, and `0.707107` with `sqrt(1/2)`, drops the residual to `2.8e-8` m.
- YAM. The URDF writes right angles as `1.5708` and ` -3.14159`. Menagerie writes the same rotations as exact normalized quaternions such as `1 0 0 1`. Menagerie also rounds `link_4` and `link_5` positions, including `-0.06` for `-0.0600003` and `-0.074` for `-0.0739968`. Rewriting the MJCF quaternions to the URDF rpy values, and restoring those two positions, drops the residual to `2.8e-14` m.
- Rizon pair. The residual is floating-point roundoff. No rounded kinematic constant remains to restore.
- RB-Y1 M. Menagerie writes the 10 degree shoulder quaternion as `0.984808` and `0.173648`. The exact values are `cos(10 deg)` and `sin(10 deg)`. Restoring them drops the orientation residual from `8.653e-7` rad to `6.664e-8` rad. The constant base fit uses `link_torso_0`, because Menagerie places that link `0.016` m below the URDF while the `base` bodies still coincide.
- RB-Y1 A. The same 10 degree quaternion rounding. Restoring `0.984808` and `0.173648` drops the orientation residual from `8.650e-7` rad to `6.989e-8` rad.

## Limit differences

The bench uses the URDF limits. Differences larger than `1e-4` rad:

| Robot | Joint | URDF | MJCF |
|---|---|---|---|
| YAM | `joint2` | `[0, 3.14159]` | `[0, 3.66519]` |
| YAM | `joint6` | `[-3.14159, 3.14159]` | `[-2.0944, 2.0944]` |
| RB-Y1 M and A | `torso_0` | `[-0.2618, 0.2618]` | `[-0.34907, 0.34907]` |
| RB-Y1 M and A | `torso_5` | `[-2.9671, 2.9671]` | `[-1.5708, 1.5708]` |
| RB-Y1 M and A | `left_arm_2`, `right_arm_2` | `[-3.1416, 3.1416]` | `[-2.0944, 2.0944]` |
| RB-Y1 M and A | `head_0` | `[-2.9671, 2.9671]` | `[-1.57, 1.57]` |
| RB-Y1 A | `left_arm_4`, `right_arm_4` | `[-3.1416, 3.1416]` | `[-6.2832, 6.2832]` |

FR3 Duo and the Rizon pair differ only inside printed precision. The full per-joint table is produced by `limit_differences()` in `wbc_ik_bench.morphology_gate`.

## PyRoki

The two-hand failure was a target mix-up. `jaxls` can stack the two pose costs in either order. Targets are matched by link index.

## Carry

The Rizon carry path is reachable. PyRoki runs on `bimanual/rizon-carry-v0` and scores 1.00 in `results/morphology-cpu-r3-20261231`.
