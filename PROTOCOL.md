# Protocol freeze: CPU MVP

Status: frozen for the CPU MVP. Full evaluation runs start only after this file
is in the tree. Tasks, tolerances, budgets, and metrics below are the contract.

## Robots

Panda and Unitree G1 only. Talos, H1, and mobile manipulators stay in the
registry as later slots.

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
- Hold-posture row: same T2 targets, plus an explicit posture hold scored as a
  lower-priority error.

## Tasks in `mvp`

| Id | Role |
|---|---|
| `reach/panda-cold-v0` | T1 Panda, cold start from home |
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

T2 also reports a Pareto sweep: weighted solvers sweep the top-task / lower-task
weight ratio. The plot is top-task error versus lower-task error. PlaCo's
hard/soft split is one point on that plot, not a swept weight.

## Timing

- Time the bare solve call inside the solver process.
- Report Python-binding overhead separately (`binding_overhead_s`).
- Exclude model load, first-call JIT/compile, logging, and rendering from
  steady-state solve time. JIT/compile is a manifest field.

## Headline metrics

Three headline numbers per task. Everything else goes in the appendix.

- T1 / T2: success rate (or final error if none succeed), p50 solve time,
  constraint-violation count.
- T3: mean tracking error, p95 tracking error, max tracking error. Lag versus
  path speed is reported with those three.
- T4: distance to the best achievable pose from an offline multi-seed global
  solve, plus divergence and oscillation flags.

Jerk is either normalized by `dt` or kept out of the headline. The MVP headline
omits jerk.

## Collision

One shared primitive set per robot, generated from a single source, is fed to
every library that accepts collision geometry and to the judge. The MVP
collision task is G1 self-collision only.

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
