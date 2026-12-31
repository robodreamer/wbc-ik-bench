# Robot model notices

Public models only. Each directory keeps the upstream license file.

| Robot | MJCF source | URDF source |
|---|---|---|
| Franka Panda | MuJoCo Menagerie `franka_emika_panda` @ `75baad4273c9baa79bbafd158a96098831a96b3a` | `example-robot-data` `panda_description` @ `d0d9098d752014aec3725b07766962acf06c5418` |
| Unitree G1 29 DoF | MuJoCo Menagerie `unitree_g1/g1.xml` @ `75baad4273c9baa79bbafd158a96098831a96b3a` | `unitree_ros` `g1_description/g1_29dof_rev_1_0.urdf` @ `267182b8521c8d6a631bab1fe63836873237a525` |
| PAL Talos (optional) | MuJoCo Menagerie `pal_talos` @ `75baad4273c9baa79bbafd158a96098831a96b3a` | `talos-data` `talos_full.urdf` @ `77169405d6a48a5d3f3f75eb014209f375ff23b6` |

Local edits:
- Panda URDF mesh paths rewritten from `package://example-robot-data/robots/panda_description/` to relative paths.
- Talos URDF mesh paths rewritten from `package://talos_data/` to relative paths.
- G1 URDF floating-base joint stays commented, matching upstream. Loaders add a Pinocchio free-flyer when `floating_base` is true.

This repository does not redistribute LAFAN1 or other NC-ND motion data.
