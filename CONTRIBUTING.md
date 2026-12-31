# Contributing

wbc-ik-bench is a community WBC/IK benchmark. Tasks, robots, and solvers are
registered declaratively so a new library or task does not require editing the
core runner.

## Add a task

1. Write a YAML spec under `tasks/<family>/` with a versioned `id`, for example
   `reach/panda-v0`.
2. Declare `robot`, `scene` if any, `targets` or a `problem_file`, `constraints`,
   tolerances, `dt`, step budget, and seeds.
3. Add the task id to a suite file under `suites/`, or create a new versioned
   suite.
4. Add a task card under `docs/tasks/`. Replace `/` in the task id with `-`,
   for example `reach/panda-cold-v0` becomes `docs/tasks/reach-panda-cold-v0.md`.
5. Generate or commit the seeded problem file under `problems/`.
6. Run `wbcbench list tasks` and `pytest`.

Required task fields: `id`, `robot`, `frames`, `constraints`, tolerances, `dt`,
`max_steps`, and either inline `problems` or `problem_file`.

## Add a solver

1. Implement the adapter protocol in `src/wbc_ik_bench/adapters/base.py`:
   `load`, `reset`, `step`, `solve_batch`, `capabilities`.
   Start from the template adapter in
   `src/wbc_ik_bench/adapters/template.py`. The contract test is
   `tests/test_template_adapter.py`.
2. Declare capabilities honestly: `priorities`, `collision`, `limits`, `batch`,
   `device`. The runner skips unsupported tasks and records them as N/A, never
   as failures.
3. Register the class:

```toml
[project.entry-points."wbcbench.solvers"]
my_solver = "my_package.adapter:MyAdapter"
```

4. Document recommended settings. Tuned settings, if any, must be chosen on a
   held-out tuning set.
5. Add a smoke test that the adapter returns a finite configuration.

Do not grade your own output. The independent judge re-scores every logged
configuration.

## Fairness

See [docs/fairness.md](docs/fairness.md).
