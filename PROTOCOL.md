# Protocol freeze: CPU MVP

## Morphology gate

The morphology suite keeps the MVP scoring tolerances. Its model gate is separate. The URDF is the kinematic and limit source. The MJCF is a cross-check. One constant base transform and one constant tool transform per end effector may be fitted from a single configuration. Those transforms must then reproduce forward kinematics over at least 200 configurations within `1e-6` m and `1e-6` rad. Limit differences within `1e-4` rad are recorded. Larger differences keep the URDF limits. Joint maps are an explicit permutation plus a constant offset. Details are in `docs/morphology.md`.

Reference machine: P16 (Intel Core Ultra 9 275HX) is the declared reference machine for the morphology suite. The reference rows are `results/morphology-p16-ref-20270101`. PyRoki is flagged machine-sensitive on `fr3_carry_000` and `rby1m_cold_001`; see `docs/morphology.md`.

Status: frozen for the CPU MVP. Full evaluation runs start only after this file
is in the tree. Tasks, tolerances, budgets, and metrics below are the contract.

## Robots

Panda and Unitree G1 only. H1 and mobile manipulators stay in the registry as
later slots. Talos assets are not part of the MVP.

G1 specification:

- Base: free floating. Pinocchio `nq=36`, `nv=35`. MuJoCo `nq=36`, `nv=35`.
- Quaternion: Pinocchio free-flyer is `xyz + xyzw`. MuJoCo free joint is
  `xyz + wxyz`. Adapters convert; the judge scores Pinocchio configurations.
- Active joints: all 29 actuated joints. No locked waist.
- Scoring frames: `left_wrist_yaw_link`, `right_wrist_yaw_link`,
  `left_ankle_roll_link`, `right_ankle_roll_link`.
- Feet on T2: high-weight pose tasks for weighted solvers (mink, pink, PyRoki,
  EmbodiK, DLS). PlaCo uses its hard/soft split: feet hard, hands and posture
  soft. That split is reported as PlaCo's recommended setting, not hidden.
- PyRoki on G1 optimizes the floating-base pose and starts from the problem
  `q0`. A row that cannot do both is marked not comparable.
- Hold-posture row: same T2 targets, plus an explicit posture hold scored as a
  lower-priority error.

## Tasks in `mvp`

| Id | Role |
|---|---|
| `reach/panda-cold-v0` | T1 Panda basin test, cold start from home |
| `reach/panda-warm-v0` | T1 Panda, warm start near the sample |
| `reach/g1-left-arm-cold-v0` | T1 G1 left arm, cold start from stand |
| `reach/g1-left-arm-warm-v0` | T1 G1 left arm, warm start |
| `wholebody/g1-bimanual-v0` | T2 hold both hands and feet |
| `wholebody/g1-conflict-v0` | T2 conflicting hand target |
| `wholebody/g1-hold-posture-v0` | T2 plus posture hold |
| `tracking/panda-circle-v0` | T3 circle |
| `tracking/panda-line-v0` | T3 line |
| `tracking/panda-figure8-v0` | T3 figure-eight |
| `limits/panda-v0` | T4 limits, singularities, unreachable |
| `collision/g1-self-v0` | G1 self-collision only |

Deferred, registry slots only: world-collision scenes, Cartesian path planning,
CppFlow/TORM, H1, mobile manipulators, TSID, TRAC-IK, IKFlow, GPU/JAX batches,
and retargeting.

## Tolerances and budgets

- Success: 1 mm position and 0.01 rad orientation on every scored frame, plus
  required constraint checks by the independent judge.
- Solver output is scored raw. No adapter and not the runner clips a
  configuration to the joint limits. DLS limits each step by URDF velocity
  times `dt` and returns the integrated configuration unchanged.
- Joint-limit success uses one shared tolerance of `1e-6` rad for every solver.
  Velocity-limit success uses the same `1e-6` tolerance in the model's velocity
  units. The raw maximum joint and velocity violation is recorded on every row
  whether or not it is inside that tolerance.
- Collision violations keep the judge tolerance `1e-9` m.
  Counts cover every logged step: the report gives the number of violating
  steps and the raw maximum violation on the trajectory.
- `single_shot_ik` rows are scored without the per-step velocity check. One
  configuration jump is not a velocity command. Differential solvers still
  enforce the URDF velocity limits.
- `dt = 0.01` s. Differential IK budget: 200 steps. PyRoki is one-shot.
- Threads pinned: `OMP_NUM_THREADS=1`, `MKL_NUM_THREADS=1`,
  `OPENBLAS_NUM_THREADS=1`, `NUMEXPR_NUM_THREADS=1`.
- CPU governor is recorded in the manifest. If it cannot be pinned, the
  manifest says so.

## Settings rows

1. **Default**: each library's recommended settings and recommended QP backend.
2. **Common backend**: same recommended weights, QP backend `daqp` where the
   library can use it, otherwise `proxqp`. Libraries that cannot switch report
   N/A for this row.
3. **Auto-tuned**: same number of Optuna trials per library on a held-out
   tuning set. No hand-tuning of competitors. Default and auto-tuned rows stay
   separate.

Recommended posture and gain settings, recorded on the adapter:

- EmbodiK: `solve_position_step` gains are rates (`velocity = gain * error`).
  Recommended position and orientation gains are `1/dt` (100 at `dt=0.01`),
  so one step closes the pose error. Posture weight 0.1.
- mink: posture cost `1e-2`, from the Panda and iiwa examples. Velocity limits
  come from the URDF.
- pink: posture cost `1e-3`, from the UR3 example and the biped README.
  `solve_ik` uses the model velocity limits.
- PlaCo: posture joints-task weight `1e-6`, from the PlaCo regularization
  documentation. The earlier `1e-2` value stays available as
  `placo_posture=legacy` and is not the default.
- PyRoki: pose weights 50 / 10, no rest cost.
- DLS: gain 1.0 on the configuration increment. Each step is limited by URDF
  velocity times `dt`. The integrated configuration is not clipped to joint limits.

T2 also reports a Pareto sweep: weighted solvers sweep the top-task / lower-task
weight ratio. The plot is top-task error versus lower-task error. PlaCo's
hard/soft split is one point on that plot, not a swept weight.

## Timing

- Time the bare solve call inside the solver process.
- Report Python-binding overhead separately (`binding_overhead_s`) for every
  adapter.
- Exclude model load, first-call JIT/compile, logging, and rendering from
  steady-state solve time. PyRoki warms up once per robot and target shape
  outside the timed solve, including after the runner reloads a robot.
  `jit_compile_time_by_task_s` records each task. A compile inside a timed
  solve is added to compile time and is never hidden.

## Headline metrics

Three headline numbers per task. Everything else goes in the appendix.

- T1 / T2: success rate (or final error if none succeed), p50 solve time,
  constraint-violation count. `reach/panda-cold-v0` labels a row `basin` only
  when that row misses the success tolerance. Aggregate tables show the count,
  for example `basin 1/3`. Best-achievable configurations exist for this task
  and are stored in the problem file.
- `reach/panda-warm-v0` keeps full-suite scoring. Every solver fails
  `warm_panda_001`: the target is reachable, and the stored best-achievable
  configuration is a local trap near a joint limit.
- T3: mean tracking error, p95 tracking error, max tracking error. Lag versus
  path speed is reported with those three.
- T4: distance to the best achievable pose from an offline multi-seed global
  solve, plus divergence and oscillation flags.

Jerk is either normalized by `dt` or kept out of the headline. The MVP headline
omits jerk.

## Collision

One shared primitive set per robot, generated from a single source, is fed to
every library that accepts collision geometry and to the judge. The MVP
collision task is G1 self-collision only. The judge skips parent-child pairs
and every pair whose bounding spheres overlap at `q_home`, including
pelvis-torso. Those home overlaps come from sphere padding. `q_home` must
report no judge collision. mink and pink do not claim collision support
unless the adapter adds the constraint. PlaCo can load a URDF that contains
the judge spheres. Its collision distances still did not match the judge, so
the PlaCo collision row stays labeled solver-native collision geometry, not
comparable.

## Leaderboard

A static report regenerated from raw logs. New results are submitted by pull
request with a run manifest. No live leaderboard service in the MVP.

## Usability

- One Python 3.12 CPU environment covering the MVP libraries.
- One-line run: `wbc-ik-bench run --suite mvp`.
- Tasks are YAML plus NPZ/YAML problem files.
- A standalone judge scores a configuration without the runner.
- Adapter contract: `load`, `reset`, `step`, `capabilities`.

## Authorship

EmbodiK is one adapter. Andy Park wrote EmbodiK. Library maintainers are not
contacted from this repository; Andy decides that.
