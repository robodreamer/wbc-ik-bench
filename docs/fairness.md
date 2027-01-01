# Fairness rules

- One shared success tolerance per task, applied by the independent judge.
  Default band: 1 mm / 0.01 rad.
- Solver output is scored raw. No adapter and not the runner clips a
  configuration to the joint limits.
- Joint-limit success uses one shared tolerance of `1e-6` rad for every solver.
  Velocity-limit success uses the same `1e-6` tolerance in the model's velocity
  units. The raw maximum joint and velocity violation is recorded on every row
  whether or not it is inside that tolerance.
- Collision checks keep the judge tolerance `1e-9` m.
- A problem succeeds only if the judge passes. Solver status flags alone are
  not enough. Zero or non-finite outputs are failures.
- Unsupported tasks are N/A. They are never counted as failures.
- Differential IK libraries share `dt`, step budget, and the convergence rule.
- One-shot cold start and tracking warm start are reported separately.
- Ranking stays inside one category: single-shot IK, QP-WBC, trajectory
  optimization, or batched GPU/learned. Batch throughput is never compared
  against single-query latency.
- JIT / compile time is reported separately and excluded from steady-state
  solve time. A compile inside a timed solve is recorded as compile time.
- Recommended settings are run first. A tuned column is published only after
  tuning on a held-out set.
- The QP solver is recorded as its own variable.
- A solver is never rewarded for ignoring a constraint that the others enforce.
  The judge still checks joint limits, velocity limits, collisions, and CoM.
- Tables lead with tail metrics: p95 time, high-percentile error, violation
  counts.
- Collision checks use MuJoCo distances on the canonical MJCF.
- Public robot models only. This repository does not redistribute LAFAN1 or
  other NC-ND data.
- EmbodiK is one adapter among others. Andy Park wrote EmbodiK; that authorship
  is disclosed in the README.
