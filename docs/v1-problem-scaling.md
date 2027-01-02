# v1 problem scaling

The frozen `mvp` and `morphology-v0` suites and their published results are unchanged. The v1 suites are `mvp-v1` and `morphology-v1`. Task ids end in `-v1`.

The frozen `t2_conflict` label "unreachable" is wrong. Mink and PyRoki solve that frozen row within 0.62 mm, and 42 judge-passing configurations exist. The frozen `t2_hold` row is trivial: its targets equal the start pose. Those frozen problem files are unchanged.

## Generator

`scripts/generate_v1_problems.py` writes `problems/v1_*.yaml`.

Scored counts:

- Reach, whole-body, limits, and collision tasks: 20 problems. A 25-problem `mvp-v1` run was still going at 31 minutes, so the scored count was reduced to 20.
- Tracking and carry tasks: 10 trajectories.
- Tracking and carry trajectories have 40 waypoints. The runner step budget matches that length.

Each scored problem stores `witness_q`. Tracking, carry, hold, conflict, and whole-body problems also store `witness_trajectory` for every waypoint. The generator accepts a trajectory only when the independent judge scores every witness inside 1 mm / 0.01 rad, inside the URDF joint limits, and, where the task scores them, inside the collision and center-of-mass checks. Consecutive witnesses must also stay within 0.5x of the URDF velocity limits.

Reach targets are forward kinematics of the witness. Panda reach and limits use the r1 full-range sample. Limits witnesses put one joint within 0.25 rad of a limit. Panda tracking waypoints are seeded Cartesian circles, lines, and figure-8s with radius or length between 0.1 m and 0.3 m. The step count is set by the 0.5x URDF velocity limit. Carry waypoints translate both hand targets along world x, and every intermediate carry witness is stored. Carry appendix rejects keep those waypoints. Whole-body hands follow a Cartesian interpolation from the start pose while the feet stay planted. Hold keeps the hand and foot targets fixed and moves the pelvis target. Conflict pulls the left-hand target until both hands cannot be met together. Conflict headline metrics are continuous top-task and lower-task errors. Pass/fail is secondary. Solvers run recommended settings; weights are not tuned per task.

The r2 generator narrowed Panda sampling to +/-0.35 rad around home and used 0.008 m to 0.030 m tracking paths. Those changes are disclosed in `PROTOCOL.md`. r3 restores the r1 sampling and the realistic tracking sizes.

## Seeds

Frozen problem seeds are 0 through 9. The tuning helper uses seed 1. Those seeds are held out from v1 generation.

| Suite | Scored seeds |
|---|---|
| `mvp-v1` | 11001 through 11012, one seed per task file in sorted order |
| `morphology-v1` | 12001 through 12012, one seed per task file in sorted order |

## Trap rule

A generated candidate is an appendix problem when its stored witness misses the judge tolerance. Appendix problems are run and reported. They are not counted in success or rank.

The generator keeps at most three witness-miss candidates per task, plus the intentional appendix rows:

- `limits/panda-v1` stores three unreachable targets whose home witness misses the tolerance.
- `reach/panda-warm-v1` stores the frozen `warm_panda_001` row. Every solver failed that frozen row. Its stored best-achievable configuration meets the tolerance, and the failure is a local trap near a joint limit.

## Leaderboards

PyRoki is reported on a one-shot leaderboard. DLS, EmbodiK, Mink, Pink, and PlaCo are reported on a differential leaderboard. The budgets differ: PyRoki gets one solve and is not scored on per-step velocity, while the differential solvers get the task step budget and the velocity check. A matched one-step budget would change the frozen protocol, so the boards stay separate.

PyRoki rows published from this VM are machine-sensitive. The P16 reference rows are regenerated separately.

Success is k/n with a 95% Wilson interval. Whole-body tables report pose success and balance success separately. Category totals pool the scored problems in reach, wholebody, tracking, limits, collision, bimanual, or morphology task groups. Mean rank is printed only in the appendix and is not a headline metric.

## Runtime

A 25-problem `mvp-v1` run was still going at 31 minutes, so the scored count was reduced to 20. The published r3 runs were pinned with `taskset -c 0`. `mvp-v1` took about 83 minutes and `morphology-v1` took about 40 minutes on this VM. The two pinned `mvp-v1` processes matched on every non-PyRoki scored field. PyRoki rows differed, including success flips, while headline k/n matched. The two pinned `morphology-v1` processes matched on success. One PyRoki position error differed and that row still passed. PyRoki rows from this VM are machine-sensitive.

## Auto-tuned row

PROTOCOL describes an auto-tuned row with the same number of Optuna trials per library on a held-out set. `src/wbc_ik_bench/tune.py` contains that helper, and the CLI accepts `--settings autotuned`. The runner does not load tuned parameters, and no published result uses the auto-tuned row. This round does not build that row.
