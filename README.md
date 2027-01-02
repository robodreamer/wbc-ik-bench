# wbc-ik-bench

Community benchmark for whole-body control and inverse kinematics. Tasks,
robots, and solvers are registered declaratively, in the same spirit as
LIBERO, SimplerEnv, RoboArena, and LeRobot-style evaluation tools: named
versioned tasks, suites, a small solver protocol, and a standard CLI.

**EmbodiK is one adapter.** Andy Park wrote EmbodiK. That authorship is
disclosed here. EmbodiK is not the organizing subject of the benchmark.

## Quick start

```bash
python -m pip install -e ".[dev,judge,report]"
python -m pip install -r envs/cpu/requirements.txt
python -m pip install "jax==0.6.2" "jaxlib==0.6.2" jaxlie yourdfpy jaxtyping
python -m pip install "jaxls @ git+https://github.com/brentyi/jaxls.git@50a58be88c5ef74532f09e3f55268b4f02c490e3"
python -m pip install --no-deps "pyroki @ git+https://github.com/chungmin99/pyroki.git@388e43e1fc0d0ee382968d3dd72970fd62a0450c"
python -m pip install xacro
python scripts/fetch_robots.py
wbcbench list
wbc-ik-bench run --suite mvp
wbc-ik-bench report results/<run_id>
```

## Tasks and suites

Tasks have versioned ids such as `reach/panda-cold-v0` and `wholebody/g1-bimanual-v0`.
Each task is a declarative YAML spec: robot, scene, targets, constraints,
tolerances, and seeds.

| Suite | Status | Contents |
|---|---|---|
| `mvp` | active | `reach/panda-cold-v0`, `reach/panda-warm-v0`, `reach/g1-left-arm-cold-v0`, `reach/g1-left-arm-warm-v0`, `wholebody/g1-bimanual-v0`, `wholebody/g1-conflict-v0`, `wholebody/g1-hold-posture-v0`, `tracking/panda-circle-v0`, `tracking/panda-line-v0`, `tracking/panda-figure8-v0`, `limits/panda-v0`, `collision/g1-self-v0` |
| `tracking-v0` | active | `tracking/panda-circle-v0`, `tracking/panda-line-v0`, `tracking/panda-figure8-v0` |
| `collision-v0` | planned | `collision/g1-self-v0` |
| `morphology-v0` | active | Rizon, FR3 Duo, YAM, RB-Y1 M, and RB-Y1 A tasks listed in `suites/morphology-v0.yaml` |
| `mvp-v1` | active | Scaled MVP tasks listed in `suites/mvp-v1.yaml`. The frozen `mvp` suite is unchanged. |
| `morphology-v1` | active | Scaled morphology tasks listed in `suites/morphology-v1.yaml`. |
| `gpu-batch-v0` | planned | GPU / JAX batch track |
| `retarget-v0` | planned | Motion tracking and retargeting |

`reach/panda-warm-v0` keeps full-suite scoring. Every solver fails
`warm_panda_001`. The target is reachable, and the stored best-achievable
configuration in `problems/t1_panda_warm.yaml` is a local trap near a joint
limit.

## Results

| Run | Report |
|---|---|
| first | [reports/mvp-cpu-first-20261231.md](reports/mvp-cpu-first-20261231.md) |
| fixed | [reports/mvp-cpu-fixed-20261231.md](reports/mvp-cpu-fixed-20261231.md) |
| round 3 | [reports/mvp-cpu-round3-20261231.md](reports/mvp-cpu-round3-20261231.md) |
| round 4 | [reports/mvp-cpu-round4-20261231.md](reports/mvp-cpu-round4-20261231.md) (superseded: stale PyRoki rows) |
| round 5 | [reports/mvp-cpu-round5-20261231.md](reports/mvp-cpu-round5-20261231.md) |
| morphology round 1 | [reports/morphology-cpu-20261231.md](reports/morphology-cpu-20261231.md) |
| morphology round 2 | [reports/morphology-cpu-r2-20261231.md](reports/morphology-cpu-r2-20261231.md) |
| morphology round 3 | [reports/morphology-cpu-r3-20261231.md](reports/morphology-cpu-r3-20261231.md) (superseded by the P16 reference run) |
| morphology P16 reference | [reports/morphology-p16-ref-20270101.md](reports/morphology-p16-ref-20270101.md) |
| mvp-v1 round 1 | [reports/mvp-v1-cpu-r1-20270101.md](reports/mvp-v1-cpu-r1-20270101.md) |
| morphology-v1 round 1 | [reports/morphology-v1-cpu-r1-20270101.md](reports/morphology-v1-cpu-r1-20270101.md) |
| mvp-v1 round 2 | [reports/mvp-v1-cpu-r2-20270102.md](reports/mvp-v1-cpu-r2-20270102.md) |
| morphology-v1 round 2 | [reports/morphology-v1-cpu-r2-20270102.md](reports/morphology-v1-cpu-r2-20270102.md) |
| mvp-v1 round 3 | [reports/mvp-v1-cpu-r3-20270102.md](reports/mvp-v1-cpu-r3-20270102.md) |
| morphology-v1 round 3 | [reports/morphology-v1-cpu-r3-20270102.md](reports/morphology-v1-cpu-r3-20270102.md) |

Task cards live in `docs/tasks/`. How to add a task or solver is in
[CONTRIBUTING.md](CONTRIBUTING.md). Fairness rules are in
[docs/fairness.md](docs/fairness.md).

## Solvers

Built-in CPU adapters: DLS/LM floor, EmbodiK, mink, pink, PlaCo, PyRoki.
Third parties register a class under the `wbcbench.solvers` entry-point group.
Each adapter declares capabilities. The runner skips unsupported tasks and
reports them as N/A, never as failures.

Ranking categories stay separate: single-shot IK, QP-WBC, trajectory
optimization, and batched GPU/learned. Batch throughput is never compared
against single-query latency. The QP solver is its own column. JIT/compile
time is reported separately. Recommended settings are the default; a tuned
column is published only after held-out tuning.

## Robots

Canonical models are public URDF + MJCF pairs from MuJoCo Menagerie, 
example-robot-data, and unitree_ros. `scripts/fetch_robots.py` downloads the
pinned commits and checks SHA-256. Meshes are not stored in git. FK consistency
between MJCF and URDF is published in `robots/fk_parity.json`. Panda and G1 are
the CPU MVP robots. The morphology suite adds a bimanual Rizon 4. Model sources
and the consistency gate are in [docs/morphology.md](docs/morphology.md).

Success thresholds default to **1 mm** and **0.01 rad**. The independent judge
re-scores every logged configuration.

## CPU MVP libraries

| Solver | Category | QP solver |
|---|---|---|
| DLS/LM on Pinocchio | QP-WBC floor | none |
| EmbodiK 0.26.0 | QP-WBC | native |
| mink 1.5.0 | QP-WBC | daqp |
| pink 4.4.0 | QP-WBC | quadprog |
| PlaCo 0.13.0 | QP-WBC | qpmad |
| PyRoki (git pin) | single-shot IK | jaxls |

## License

Apache-2.0. Copyright 2026 Andy Park. See [LICENSE](LICENSE).
