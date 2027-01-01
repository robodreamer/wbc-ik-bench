# Robot model notices

Public models only. Meshes are fetched by `scripts/fetch_robots.py` and are not
stored in this repository. Each fetch keeps the upstream license file.

| Robot | MJCF source | URDF source |
|---|---|---|
| Franka Panda | MuJoCo Menagerie `franka_emika_panda` @ `75baad4273c9baa79bbafd158a96098831a96b3a` (Apache-2.0, `robots/panda/mjcf/LICENSE.menagerie`) | `example-robot-data` `panda_description` @ `d0d9098d752014aec3725b07766962acf06c5418` (Apache-2.0, `robots/panda/urdf/LICENSE`) |
| Unitree G1 29 DoF | MuJoCo Menagerie `unitree_g1/g1.xml` @ `75baad4273c9baa79bbafd158a96098831a96b3a` (BSD-3-Clause, copyright HangZhou YuShu TECHNOLOGY CO.,LTD., `robots/g1/mjcf/LICENSE`) | `unitree_ros` `g1_description/g1_29dof_rev_1_0.urdf` @ `267182b8521c8d6a631bab1fe63836873237a525` (BSD-3-Clause, copyright HangZhou YuShu TECHNOLOGY CO.,LTD., `robots/g1/urdf/LICENSE`) |
| Bimanual Flexiv Rizon 4 | Menagerie `flexiv_rizon4` plus a Rizon4R MJCF exported from the vendor URDF @ `75baad4273c9baa79bbafd158a96098831a96b3a` (Apache-2.0, `robots/rizon4_bimanual/mjcf/LICENSE`) | `flexiv_description` Rizon4 and Rizon4R xacro @ `4345ffdffafdd09444564be620d6a577abf906f8` (Apache-2.0, `robots/rizon4_bimanual/urdf/LICENSE`) |
| Franka FR3 Duo | MuJoCo Menagerie `franka_fr3_duo` @ `75baad4273c9baa79bbafd158a96098831a96b3a` (Apache-2.0, `robots/fr3_duo/mjcf/LICENSE.menagerie`) | `franka_description` `fr3_duo` xacro @ `7aeeddc449edf8d62b594f9e36a81da53e7796f9` (Apache-2.0, `robots/fr3_duo/urdf/LICENSE`) |
| I2RT YAM | MuJoCo Menagerie `i2rt_yam` @ `75baad4273c9baa79bbafd158a96098831a96b3a` (MIT, `robots/yam/mjcf/LICENSE.menagerie`) | `i2rt` `robot_models/yam/yam.urdf` @ `d4efb66d81bd8bde42909880b16591d4af82e8c0` (`robots/yam/urdf/LICENSE`) |
| RB-Y1 M | MuJoCo Menagerie `rainbow_robotics_rby1/rby1m_1.3.xml` @ `75baad4273c9baa79bbafd158a96098831a96b3a` (`robots/rby1m/mjcf/LICENSE.menagerie`) | `rby1-sdk` `models/rby1m/urdf/model_v1.3.urdf` @ `dc2b2c35cfc41f9dc0a2793540e94ec25566e8a1` (`robots/rby1m/urdf/LICENSE`) |
| RB-Y1 A | MuJoCo Menagerie `rainbow_robotics_rby1/rby1a_1.2.xml` @ `75baad4273c9baa79bbafd158a96098831a96b3a` (`robots/rby1a/mjcf/LICENSE.menagerie`) | `rby1-sdk` `models/rby1a/urdf/model_v1.2.urdf` @ `dc2b2c35cfc41f9dc0a2793540e94ec25566e8a1` (`robots/rby1a/urdf/LICENSE`) |

Local edits applied by the fetch script:
- Panda URDF mesh paths rewritten from `package://example-robot-data/robots/panda_description/` to relative paths.
- G1 URDF floating-base joint stays commented, matching upstream. Loaders add a Pinocchio free-flyer when `floating_base` is true.
- Bimanual Rizon 4 prefixes each arm `left_` and `right_` and mounts them at `y = 1.0` m and `y = 0.0` m. Mesh paths are rewritten from `package://flexiv_description/` to relative paths.
- YAM mesh paths rewritten from `package://assets/` to `assets/`.
- RB-Y1 A wheel limits receive `effort="0"` so Pinocchio can parse them. Wheel joints are then fixed, capsule collision tags are rewritten as cylinders, and the nonstandard `mobile` element is removed. See `docs/morphology.md`.

Archive SHA-256 pins are in `scripts/fetch_robots.py`.

This repository does not redistribute LAFAN1 or other NC-ND motion data.
