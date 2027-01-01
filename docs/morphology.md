# Morphology suite

`morphology-v0` reuses the mvp protocol: raw solver output, no configuration clipping, `1e-6` rad joint and velocity limit tolerance, violations counted over every step, and compile time kept outside timed solves.

## Consistency gate

For every candidate robot, Pinocchio forward kinematics of the upstream URDF is compared with MuJoCo forward kinematics of the Menagerie MJCF over 200 random in-limit configurations. A robot is used only when the maximum position difference is at most `1e-6` m, the maximum orientation difference is at most `1e-6` rad, and the joint limits are identical.

| Robot | Result | Max position diff | Max orientation diff | Why |
|---|---|---|---|---|
| Franka FR3 Duo | excluded | 3.081e-2 m | 8.916e-7 rad | World-frame FK differs by the Menagerie base offset `z = 0.030814` m. Joint limits also differ: URDF values keep extra digits, for example left joint5 `2.87630335` versus MJCF `2.8763`. |
| Bimanual YAM | excluded | 6.877e-1 m | 3.133 rad | Menagerie `yam.xml` is one arm with finger joints. URDF joint2 upper limit is `3.14159` and MJCF is `3.66519`. URDF joint6 range is `±3.14159` and MJCF is `±2.0944`. |
| Flexiv Rizon 4 | source pair passes | 4.653e-16 m | 5.162e-8 rad | Limits match exactly. The published bimanual model repeats this pair. |
| Bimanual Rizon 4 | used | 8.968e-16 m | 5.162e-8 rad | Two copies of the passing Rizon 4 pair. Left mount `y = 1.0` m, right mount `y = 0.0` m. |
| Flexiv Rizon 4R | excluded | 1.708 m | 3.142 rad | Menagerie has no Rizon4R MJCF. The Rizon4R URDF does not match the Rizon4 MJCF. |
| RB-Y1 M 1.3 | excluded | 1.600e-2 m | 3.142 rad | Joint limits differ, including torso_5 URDF `±2.967` versus MJCF `±1.5708`, and right_arm_0 URDF `±3.14159` versus MJCF `±2.35619`. The URDF also has collision parse errors in Pinocchio. |
| RB-Y1 A 1.2 | excluded | not scored | not scored | Pinocchio rejects the URDF: wheel joint `right_wheel` has a limit with no effort. The Menagerie model uses a free base and two wheel joints, which is not the same configuration space. |

The excluded robots are not given tasks. No limit or frame was edited to force a pass.

## Published robot

| Robot | MJCF | URDF |
|---|---|---|
| `rizon4_bimanual` | Two copies of Menagerie `flexiv_rizon4/flexiv_rizon4.xml` at commit `75baad4273c9baa79bbafd158a96098831a96b3a` | `flexiv_description` `urdf/flexiv.urdf.xacro` with `robot_type:=Rizon4` and `load_gripper:=false` at commit `4345ffdffafdd09444564be620d6a577abf906f8` |

Mount spacing follows `config/dual_arm_mounting.yaml`: left `y = 1.0` m, right `y = 0.0` m.

## N/A

| Solver | Task | Reason |
|---|---|---|
| PyRoki | `bimanual/rizon-carry-v0` | Single-shot solver is not ranked on path tracking. |
| PyRoki | all `rizon4_bimanual` tasks | The two-hand solve is not repeatable across processes. One process reaches the target; another stops more than 1 m away. The row is N/A so the published suite stays repeatable. |

The runner scores PyRoki before any adapter imports MuJoCo. Importing MuJoCo first changes the bimanual two-hand solve. PyRoki's recommended bimanual setting locks the opposite arm in each pose cost. The two Rizon arms do not share joints, and an unmasked two-hand solve left a 2 cm warm start more than 1 m from the targets. The mask is the same rule for both arms.
