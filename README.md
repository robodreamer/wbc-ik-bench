# wbc-ik-bench

Reproducible, fair benchmark of whole-body control and inverse kinematics libraries on shared public robots and tasks.

**EmbodiK is the author's library.** Andy Park wrote EmbodiK. This benchmark includes EmbodiK as a subject under test, publishes every config, and invites maintainers of the other libraries to review their adapters.

## Scope of the CPU MVP

CPU only. Libraries:

| Library | Role | Ranking category |
|---|---|---|
| EmbodiK 0.26.0 | Prioritized whole-body IK | QP-WBC |
| mink 1.5.0 | Differential IK on MuJoCo | QP-WBC |
| pink 4.4.0 (`pin-pink`) | Differential IK on Pinocchio | QP-WBC |
| PlaCo 0.13.0 | QP kinematics | QP-WBC |
| PyRoki (git pin) | Nonlinear least-squares IK | Single-shot IK |
| DLS / LM on Pinocchio | Floor baseline, no QP | QP-WBC floor, also iterated single-shot |

Robots: Franka Panda and Unitree G1. Run `python scripts/fetch_robots.py` before tests.

Success thresholds default to **1 mm** position and **0.01 rad** orientation. The independent judge re-scores every logged configuration with Pinocchio FK, MuJoCo collision distances, and the shared tolerances. A library never grades its own output.

## Ranking rules

Results are ranked only inside one category:

1. Single-shot IK
2. QP-WBC
3. Trajectory optimization
4. Batched GPU / learned

Batch throughput is never compared against single-query latency. JIT / compile time is reported separately and excluded from steady-state solve time. Each library is first run with recommended settings; a tuned column is published beside it after a held-out tuning set, never on the evaluation set. A solver is never rewarded for ignoring a constraint that the others enforce: the judge still checks joint limits, velocity limits, collisions, and CoM. Tables lead with tail metrics (p95 time, high-percentile error, violation counts), then medians.

The QP solver is recorded as its own variable (`daqp`, `quadprog`, `qpmad`, `osqp`, `proxqp`, `none`, …).

## Layout

```text
wbc-ik-bench/
|-- LICENSE, NOTICE, CITATION.cff
|-- pyproject.toml, pixi.toml
|-- envs/cpu, envs/gpu-jax, envs/gpu-curobo, envs/gpu-embodik
|-- robots/          canonical URDF + MJCF, source commits, frame map
|-- tasks/           YAML task specs
|-- problems/        seeded target sets
|-- src/wbc_ik_bench/
|   |-- adapters/    one adapter per library
|   |-- judge.py     independent FK, limits, collision, CoM
|   |-- runner.py    timing, warm-up, repeats
|   |-- schema.py    results schema + validation
|   `-- report.py    tables and figures
|-- results/<run_id>/
|-- reports/
|-- scripts/
`-- tests/
```

## Adapter interface

```python
class Adapter(Protocol):
    name: str
    version: str
    device: str                      # "cpu" | "cuda"
    qp_solver: str
    def load(self, robot: RobotSpec, task: TaskSpec, config: dict) -> None: ...
    def reset(self, q0: np.ndarray) -> None: ...
    def step(self, q: np.ndarray, targets: dict[str, np.ndarray], dt: float) -> StepResult: ...
    def solve_batch(self, q0: np.ndarray, targets: dict, dt: float) -> BatchResult: ...
    def capabilities(self) -> dict: ...
```

The runner owns timing, warm-up, and logging. Adapters only translate targets and call the library. One process per library environment is supported so dependency clashes stay isolated.

## Install (CPU)

Python 3.11 or 3.12.

```bash
python -m venv .venv
source .venv/bin/activate
python -m pip install -U pip
python -m pip install -e ".[dev,judge,report]"
python -m pip install -r envs/cpu/requirements.txt
```

PyRoki is not on PyPI. Install it in the isolated JAX env and pin both commits:

```bash
python -m pip install -r envs/gpu-jax/requirements.txt
python -m pip install "jaxls @ git+https://github.com/brentyi/jaxls.git@50a58be88c5ef74532f09e3f55268b4f02c490e3"
python -m pip install "pyroki @ git+https://github.com/chungmin99/pyroki.git@388e43e1fc0d0ee382968d3dd72970fd62a0450c"
```

## Fairness protocol

- One shared success tolerance per task, applied by the judge. Default band: 1 mm / 0.01 rad.
- Differential IK libraries share `dt`, step budget, and the convergence rule.
- Warm-start tracking and cold-start one-shot are reported separately.
- Time the solve call plus minimal input conversion. Exclude rendering, logging, and first-call JIT/compile.
- Pin CPU threads (`OMP_NUM_THREADS`, `MKL_NUM_THREADS`, and library pools).
- Lock every dependency and record library versions and commits in the run manifest.
- Collision checks use one shared geometry: MuJoCo distances on the canonical MJCF.
- Public robot models only. This repo does not redistribute LAFAN1 or other NC-ND data.
- MJCF/URDF FK discrepancy is published in `robots/fk_parity.json` before any timing run.

## CI

GitHub Actions runs CPU smoke tests only: lint, schema checks, FK parity, a tiny T1 Panda set, judge execution, and results validation. GPU jobs are out of MVP CI.

## License

Apache-2.0. Copyright 2026 Andy Park. See [LICENSE](LICENSE).
