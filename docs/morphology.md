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

The bench uses the URDF limits. The table below is the full per-joint output of `limit_differences()` in `wbc_ik_bench.morphology_gate` for all five robots (86 mapped joints). URDF limits are shown after the joint-map sign and offset, `sign * limit + offset`, so a joint with sign -1 has its bounds swapped. Max difference is the larger absolute difference of the two bounds, in rad.

| Robot | Joint | URDF | MJCF | Max difference |
|---|---|---|---|---|
| `fr3_duo` | `left_fr3v2_joint1` | [-2.90074, 2.90074] | [-2.90074, 2.90074] | 1.67e-08 |
| `fr3_duo` | `left_fr3v2_joint2` | [-1.83609, 1.83609] | [-1.83609, 1.83609] | 1.67e-08 |
| `fr3_duo` | `left_fr3v2_joint3` | [-2.90074, 2.90074] | [-2.90074, 2.90074] | 1.67e-08 |
| `fr3_duo` | `left_fr3v2_joint4` | [-3.07702, -0.116937] | [-3.07702, -0.116937] | 8.33e-08 |
| `fr3_duo` | `left_fr3v2_joint5` | [-2.8763, 2.8763] | [-2.8763, 2.8763] | 3.35e-06 |
| `fr3_duo` | `left_fr3v2_joint6` | [0.439823, 4.62163] | [0.439823, 4.62163] | 3.35e-06 |
| `fr3_duo` | `left_fr3v2_joint7` | [-3.05083, 3.05083] | [-3.05083, 3.05083] | 3.35e-06 |
| `fr3_duo` | `right_fr3v2_joint1` | [-2.90074, 2.90074] | [-2.90074, 2.90074] | 1.67e-08 |
| `fr3_duo` | `right_fr3v2_joint2` | [-1.83609, 1.83609] | [-1.83609, 1.83609] | 1.67e-08 |
| `fr3_duo` | `right_fr3v2_joint3` | [-2.90074, 2.90074] | [-2.90074, 2.90074] | 1.67e-08 |
| `fr3_duo` | `right_fr3v2_joint4` | [-3.07702, -0.116937] | [-3.07702, -0.116937] | 8.33e-08 |
| `fr3_duo` | `right_fr3v2_joint5` | [-2.8763, 2.8763] | [-2.8763, 2.8763] | 3.35e-06 |
| `fr3_duo` | `right_fr3v2_joint6` | [0.439823, 4.62163] | [0.439823, 4.62163] | 3.35e-06 |
| `fr3_duo` | `right_fr3v2_joint7` | [-3.05083, 3.05083] | [-3.05083, 3.05083] | 3.35e-06 |
| `yam` | `joint1` | [-2.61799, 3.05433] | [-2.61799, 3.05433] | 0 |
| `yam` | `joint2` | [0, 3.14159] | [0, 3.66519] | 0.524 |
| `yam` | `joint3` | [0, 3.66519] | [0, 3.66519] | 0 |
| `yam` | `joint4` | [-1.5708, 1.5708] | [-1.5708, 1.5708] | 0 |
| `yam` | `joint5` | [-1.5708, 1.5708] | [-1.5708, 1.5708] | 0 |
| `yam` | `joint6` | [-3.14159, 3.14159] | [-2.0944, 2.0944] | 1.05 |
| `rizon4_bimanual` | `left_joint1` | [-2.8798, 2.8798] | [-2.8798, 2.8798] | 0 |
| `rizon4_bimanual` | `left_joint2` | [-2.3562, 2.3562] | [-2.3562, 2.3562] | 0 |
| `rizon4_bimanual` | `left_joint3` | [-3.0543, 3.0543] | [-3.0543, 3.0543] | 0 |
| `rizon4_bimanual` | `left_joint4` | [-1.9548, 2.7751] | [-1.9548, 2.7751] | 0 |
| `rizon4_bimanual` | `left_joint5` | [-3.0543, 3.0543] | [-3.0543, 3.0543] | 0 |
| `rizon4_bimanual` | `left_joint6` | [-1.4835, 4.6251] | [-1.4835, 4.6251] | 0 |
| `rizon4_bimanual` | `left_joint7` | [-3.0543, 3.0543] | [-3.0543, 3.0543] | 0 |
| `rizon4_bimanual` | `right_joint1` | [-2.8798, 2.8798] | [-2.8798, 2.8798] | 0 |
| `rizon4_bimanual` | `right_joint2` | [-2.3562, 2.3562] | [-2.3562, 2.3562] | 0 |
| `rizon4_bimanual` | `right_joint3` | [-3.0543, 3.0543] | [-3.0543, 3.0543] | 0 |
| `rizon4_bimanual` | `right_joint4` | [-1.9548, 2.7751] | [-1.9548, 2.7751] | 0 |
| `rizon4_bimanual` | `right_joint5` | [-3.0543, 3.0543] | [-3.0543, 3.0543] | 0 |
| `rizon4_bimanual` | `right_joint6` | [-1.4835, 4.6251] | [-1.4835, 4.6251] | 0 |
| `rizon4_bimanual` | `right_joint7` | [-3.0543, 3.0543] | [-3.0543, 3.0543] | 0 |
| `rby1m` | `torso_0` | [-0.261799, 0.261799] | [-0.349066, 0.349066] | 0.0873 |
| `rby1m` | `torso_1` | [-0.523599, 1.5708] | [-1.0472, 1.52173] | 0.524 |
| `rby1m` | `torso_2` | [-2.44346, 1.39626] | [-2.47837, 1.5708] | 0.175 |
| `rby1m` | `torso_3` | [-0.785398, 1.5708] | [-0.785398, 1.5708] | 3.67e-06 |
| `rby1m` | `torso_4` | [-0.523599, 0.523599] | [-0.523599, 0.523599] | 2.24e-07 |
| `rby1m` | `torso_5` | [-2.96706, 2.96706] | [-1.5708, 1.5708] | 1.4 |
| `rby1m` | `right_arm_0` | [-3.14159, 3.14159] | [-2.35619, 2.35619] | 0.785 |
| `rby1m` | `right_arm_1` | [-3.14159, 0.0174533] | [-3.14159, 0.05] | 0.0325 |
| `rby1m` | `right_arm_2` | [-3.14159, 3.14159] | [-2.0944, 2.0944] | 1.05 |
| `rby1m` | `right_arm_3` | [-2.61799, 0.0174533] | [-2.61799, 0.01] | 0.00745 |
| `rby1m` | `right_arm_4` | [-3.14159, 3.14159] | [-3.14159, 3.14159] | 2.65e-06 |
| `rby1m` | `right_arm_5` | [-0.872665, 0.872665] | [-0.872665, 0.872665] | 3.74e-07 |
| `rby1m` | `right_arm_6` | [-1.5708, 1.5708] | [-1.5708, 1.5708] | 3.67e-06 |
| `rby1m` | `gripper_finger_r1 (sign -1)` | [-0.05, 0] | [-0.05, 0] | 0 |
| `rby1m` | `gripper_finger_r2` | [-0.05, 0] | [-0.05, 0] | 0 |
| `rby1m` | `left_arm_0` | [-3.14159, 3.14159] | [-2.35619, 2.35619] | 0.785 |
| `rby1m` | `left_arm_1` | [-0.0174533, 3.14159] | [-0.05, 3.14159] | 0.0325 |
| `rby1m` | `left_arm_2` | [-3.14159, 3.14159] | [-2.0944, 2.0944] | 1.05 |
| `rby1m` | `left_arm_3` | [-2.61799, 0.0174533] | [-2.61799, 0.01] | 0.00745 |
| `rby1m` | `left_arm_4` | [-3.14159, 3.14159] | [-3.14159, 3.14159] | 2.65e-06 |
| `rby1m` | `left_arm_5` | [-0.872665, 0.872665] | [-0.872665, 0.872665] | 3.74e-07 |
| `rby1m` | `left_arm_6` | [-1.5708, 1.5708] | [-1.5708, 1.5708] | 3.67e-06 |
| `rby1m` | `gripper_finger_l1 (sign -1)` | [-0.05, 0] | [-0.05, 0] | 0 |
| `rby1m` | `gripper_finger_l2` | [-0.05, 0] | [-0.05, 0] | 0 |
| `rby1m` | `head_0` | [-2.96706, 2.96706] | [-1.57, 1.57] | 1.4 |
| `rby1m` | `head_1` | [-2.0944, 2.0944] | [-1.57, 1.57] | 0.524 |
| `rby1a` | `torso_0` | [-0.261799, 0.261799] | [-0.349066, 0.349066] | 0.0873 |
| `rby1a` | `torso_1` | [-0.523599, 1.5708] | [-1.0472, 1.52173] | 0.524 |
| `rby1a` | `torso_2` | [-2.44346, 1.39626] | [-2.47837, 1.5708] | 0.175 |
| `rby1a` | `torso_3` | [-0.785398, 1.5708] | [-0.785398, 1.5708] | 3.67e-06 |
| `rby1a` | `torso_4` | [-0.523599, 0.523599] | [-0.523599, 0.523599] | 2.24e-07 |
| `rby1a` | `torso_5` | [-2.96706, 2.96706] | [-1.5708, 1.5708] | 1.4 |
| `rby1a` | `right_arm_0` | [-3.14159, 3.14159] | [-2.35619, 2.35619] | 0.785 |
| `rby1a` | `right_arm_1` | [-3.14159, 0.0174533] | [-3.14159, 0.05] | 0.0325 |
| `rby1a` | `right_arm_2` | [-3.14159, 3.14159] | [-2.0944, 2.0944] | 1.05 |
| `rby1a` | `right_arm_3` | [-2.61799, 0.0174533] | [-2.61799, 0.01] | 0.00745 |
| `rby1a` | `right_arm_4` | [-3.14159, 3.14159] | [-6.28319, 6.28319] | 3.14 |
| `rby1a` | `right_arm_5` | [-1.5708, 1.91986] | [-1.74533, 2.00713] | 0.175 |
| `rby1a` | `right_arm_6` | [-2.96706, 2.96706] | [-2.96706, 2.96706] | 2.72e-07 |
| `rby1a` | `gripper_finger_r1` | [-0.05, 0] | [-0.05, 0] | 0 |
| `rby1a` | `gripper_finger_r2 (sign -1)` | [-0.05, 0] | [-0.05, 0] | 0 |
| `rby1a` | `left_arm_0` | [-3.14159, 3.14159] | [-2.35619, 2.35619] | 0.785 |
| `rby1a` | `left_arm_1` | [-0.0174533, 3.14159] | [-0.05, 3.14159] | 0.0325 |
| `rby1a` | `left_arm_2` | [-3.14159, 3.14159] | [-2.0944, 2.0944] | 1.05 |
| `rby1a` | `left_arm_3` | [-2.61799, 0.0174533] | [-2.61799, 0.01] | 0.00745 |
| `rby1a` | `left_arm_4` | [-3.14159, 3.14159] | [-6.28319, 6.28319] | 3.14 |
| `rby1a` | `left_arm_5` | [-1.5708, 1.91986] | [-1.74533, 2.00713] | 0.175 |
| `rby1a` | `left_arm_6` | [-2.96706, 2.96706] | [-2.96706, 2.96706] | 2.72e-07 |
| `rby1a` | `gripper_finger_l1` | [-0.05, 0] | [-0.05, 0] | 0 |
| `rby1a` | `gripper_finger_l2 (sign -1)` | [-0.05, 0] | [-0.05, 0] | 0 |
| `rby1a` | `head_0` | [-2.96706, 2.96706] | [-1.57, 1.57] | 1.4 |
| `rby1a` | `head_1` | [-2.0944, 2.0944] | [-1.57, 1.57] | 0.524 |

## PyRoki

The two-hand failure was a target mix-up. `jaxls` can stack the two pose costs in either order. Targets are matched by link index.

## Carry

The Rizon carry path is reachable. PyRoki runs on `bimanual/rizon-carry-v0` and scores 1.00 in `results/morphology-p16-ref-20270101`.

## Reference machine

P16 is the declared reference machine for `morphology-v0`: Intel Core Ultra 9 275HX, Ubuntu 24.04.5 LTS (Linux 7.0.0-44-generic, x86_64), Python 3.12.3. The reference rows are `results/morphology-p16-ref-20270101` (run `run-20270101T030901Z`, scored at `e9053668`), with the report in `reports/morphology-p16-ref-20270101.md`. A second separate process on P16 produced identical scored fields on all 20407 rows. `results/morphology-cpu-r3-20261231` was recorded on an Intel Xeon and is superseded. The manifest of the reference run records the machine and solver versions under `reference_machine`.

## Machine-sensitive PyRoki problems

PyRoki is flagged machine-sensitive on two problems. The flag is the `machine_sensitive` list in `results/morphology-p16-ref-20270101/manifest.json`.

| Solver | Task | Problem | Xeon (round 3) | P16 (reference) |
|---|---|---|---|---|
| PyRoki | `bimanual/fr3-carry-v0` | `fr3_carry_000` | failure | success |
| PyRoki | `wholebody/rby1m-cold-v0` | `rby1m_cold_001` | success | failure |

- `fr3_carry_000`: on the Xeon, success is False on steps 22-39. The Xeon run diverges at step 22, with right position error 116.569 mm and joint-limit violation 2.879. On P16 the right error stays near 0.0002 mm and the problem succeeds.
- `rby1m_cold_001`: the flip goes the other way. The Xeon succeeds (left 0.005 mm, right 0.002 mm). P16 fails (left 1201.969 mm, right 331.021 mm).
- On the same machine, scored fields are bitwise identical across two separate processes, on both the Xeon round 3 run and the P16 rerun.
- PyRoki totals 24/32 on both machines only because the two flips cancel.
- Mink position error differs by up to 0.042 m between the two machines, with no success flips.
- The cause is not established beyond a sensitive initial divergence.

Success counts on the P16 reference run, out of 32 problems: PlaCo 25, Pink 24, PyRoki 24, DLS 12, EmbodiK 11, Mink 5.
