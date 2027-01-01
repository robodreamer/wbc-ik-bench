# Robot model notices

Public models only. Meshes are fetched by `scripts/fetch_robots.py` and are not
stored in this repository. Each fetch keeps the upstream license file.

| Robot | MJCF source | URDF source |
|---|---|---|
| Franka Panda | MuJoCo Menagerie `franka_emika_panda` @ `75baad4273c9baa79bbafd158a96098831a96b3a` (Apache-2.0, `robots/panda/mjcf/LICENSE.menagerie`) | `example-robot-data` `panda_description` @ `d0d9098d752014aec3725b07766962acf06c5418` (Apache-2.0, `robots/panda/urdf/LICENSE`) |
| Unitree G1 29 DoF | MuJoCo Menagerie `unitree_g1/g1.xml` @ `75baad4273c9baa79bbafd158a96098831a96b3a` (BSD-3-Clause, copyright HangZhou YuShu TECHNOLOGY CO.,LTD., `robots/g1/mjcf/LICENSE`) | `unitree_ros` `g1_description/g1_29dof_rev_1_0.urdf` @ `267182b8521c8d6a631bab1fe63836873237a525` (BSD-3-Clause, copyright HangZhou YuShu TECHNOLOGY CO.,LTD., `robots/g1/urdf/LICENSE`) |

Local edits applied by the fetch script:
- Panda URDF mesh paths rewritten from `package://example-robot-data/robots/panda_description/` to relative paths.
- G1 URDF floating-base joint stays commented, matching upstream. Loaders add a Pinocchio free-flyer when `floating_base` is true.

Archive SHA-256 pins are in `scripts/fetch_robots.py`.

This repository does not redistribute LAFAN1 or other NC-ND motion data.
