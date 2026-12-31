# Fairness rules

- One shared success tolerance per task, applied by the independent judge.
  Default band: 1 mm / 0.01 rad.
- A problem succeeds only if the judge passes. Solver status flags alone are
  not enough. Zero or non-finite outputs are failures.
- Unsupported tasks are N/A. They are never counted as failures.
- Differential IK libraries share `dt`, step budget, and the convergence rule.
- One-shot cold start and tracking warm start are reported separately.
- Ranking stays inside one category: single-shot IK, QP-WBC, trajectory
  optimization, or batched GPU/learned. Batch throughput is never compared
  against single-query latency.
- JIT / compile time is reported separately and excluded from steady-state
  solve time.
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
