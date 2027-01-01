# wbc-ik-bench report `run-20270101T013217Z`

Manifest

```json
{
  "hardware": {
    "cpu_model": "Intel(R) Xeon(R) Processor",
    "cpu_count": 4,
    "ram_gb": 15.63,
    "os": "Linux 6.12.120+ (x86_64)",
    "python": "3.12.3",
    "cpu_governor": null,
    "gpu": null,
    "cuda": null,
    "driver": null
  },
  "libraries": {
    "pyroki": {
      "version": "0.0.0",
      "commit": null,
      "qp_solver": "jaxls-dense_cholesky",
      "category": "single_shot_ik",
      "available": true,
      "unavailable_reason": null,
      "setup_time_s": null,
      "jit_compile_time_s": null
    },
    "dls": {
      "version": "pinocchio-dls-lm",
      "commit": null,
      "qp_solver": "none",
      "category": "qp_wbc",
      "available": true,
      "unavailable_reason": null,
      "setup_time_s": 0.000890310000613681,
      "jit_compile_time_s": null
    },
    "embodik": {
      "version": "0.26.0",
      "commit": null,
      "qp_solver": "embodik-native",
      "category": "qp_wbc",
      "available": true,
      "unavailable_reason": null,
      "setup_time_s": 0.33686580399989907,
      "jit_compile_time_s": null,
      "resolved_settings": {
        "position_gain": 100.0,
        "orientation_gain": 100.0,
        "gain_units": "1/s; velocity = gain * error",
        "gain_source": "per-step convention: gain = 1/dt so one step closes the error",
        "posture_weight": 0.1,
        "posture_source": "EmbodiK IK.posture weight; recommended 0.1",
        "velocity_limits": "URDF, enable_velocity_limits(True)"
      }
    },
    "mink": {
      "version": "1.5.0",
      "commit": null,
      "qp_solver": "daqp",
      "category": "qp_wbc",
      "available": true,
      "unavailable_reason": null,
      "setup_time_s": 0.008139982999637141,
      "jit_compile_time_s": null,
      "resolved_settings": {
        "posture_cost": 0.01,
        "posture_source": "https://github.com/kevinzakka/mink/blob/main/examples/arm_panda.py",
        "velocity_limits": "URDF velocity limits, not a uniform 10 rad/s"
      }
    },
    "pink": {
      "version": "4.4.0",
      "commit": null,
      "qp_solver": "quadprog",
      "category": "qp_wbc",
      "available": true,
      "unavailable_reason": null,
      "setup_time_s": 0.0008567129989387468,
      "jit_compile_time_s": null,
      "resolved_settings": {
        "posture_cost": 0.001,
        "posture_source": "https://github.com/stephane-caron/pink/blob/main/examples/arm_ur3.py",
        "velocity_limits": "URDF, pink.solve_ik default ConfigurationLimit and VelocityLimit"
      }
    },
    "placo": {
      "version": "0.13.0",
      "commit": null,
      "qp_solver": "qpmad",
      "category": "qp_wbc",
      "available": true,
      "unavailable_reason": null,
      "setup_time_s": 0.0029132049985491903,
      "jit_compile_time_s": null,
      "resolved_settings": {
        "frame_weight": 1.0,
        "posture_weight": 1e-06,
        "posture_source": "https://placo.readthedocs.io/en/stable/kinematics/regularization.html posture joints task weight 1e-6",
        "velocity_limits": "URDF, solver.enable_velocity_limits(True)"
      }
    }
  },
  "tolerances": {
    "position_m": 0.001,
    "orientation_rad": 0.01
  },
  "settings_column": "recommended",
  "suite": "morphology-v0",
  "timestamp_utc": "2027-01-01T01:32:22Z",
  "bench_git_commit": "4ca4975a1f6fd631c19dee18e4e21dfe2e9acbd1"
}
```

Headline metrics follow PROTOCOL.md. Appendix tables keep the rest.
Unsupported solver/task pairs are N/A and are listed separately.
Solver output is scored raw. Joint and velocity success use 1e-6.
Raw max joint and velocity violations are listed even inside tolerance.

Every solver fails `warm_panda_001` on `reach/panda-warm-v0`. The target
is reachable, and the stored best-achievable configuration is a local
trap near a joint limit. See the note under the headline table.

## Headline

| solver | task | headline | p50 time ms | violating steps | max joint viol | max vel viol |
|---|---|---|---|---|---|---|
| dls | bimanual/rizon-carry-v0 | error p95 3.35 mm | 0.03 | 0 | 0 | 0 |
| dls | reach/rizon-bimanual-cold-v0 | error p95 121.77 mm | 0.03 | 290 | 1.435 | 2.087e-14 |
| dls | reach/rizon-bimanual-warm-v0 | success 0.67 | 0.03 | 0 | 0 | 7.55e-15 |
| embodik | bimanual/rizon-carry-v0 | error p95 3.95 mm | 0.28 | 0 | 0 | 0 |
| embodik | reach/rizon-bimanual-cold-v0 | error p95 720.76 mm | 0.53 | 0 | 0 | 7.55e-15 |
| embodik | reach/rizon-bimanual-warm-v0 | success 0.67 | 1.56 | 0 | 0 | 0 |
| mink | bimanual/rizon-carry-v0 | error p95 3.04 mm | 0.12 | 0 | 0 | 0 |
| mink | reach/rizon-bimanual-cold-v0 | success 0.33 | 0.13 | 0 | 1.963e-13 | 3.482e-10 |
| mink | reach/rizon-bimanual-warm-v0 | success 0.67 | 0.13 | 0 | 0 | 4.308e-14 |
| pink | bimanual/rizon-carry-v0 | error p95 1.62 mm | 0.15 | 0 | 0 | 7.105e-15 |
| pink | reach/rizon-bimanual-cold-v0 | success 0.67 | 0.15 | 0 | 4.441e-15 | 4.08e-11 |
| pink | reach/rizon-bimanual-warm-v0 | success 1.00 | 0.15 | 0 | 0 | 1.51e-14 |
| placo | bimanual/rizon-carry-v0 | error p95 1.62 mm | 0.01 | 0 | 0 | 7.55e-15 |
| placo | reach/rizon-bimanual-cold-v0 | success 1.00 | 0.01 | 0 | 5.977e-12 | 9.857e-09 |
| placo | reach/rizon-bimanual-warm-v0 | success 1.00 | 0.01 | 0 | 0 | 8.749e-14 |

`warm_panda_001` is reachable. The stored best-achievable pose error is 0.0000 mm at q = [-0.1980, 0.0610, -2.5934, -0.9428, -0.2174, 3.4715, 1.3194, 0.0400, 0.0400]. Local solvers stop in a trap near a joint limit, so every solver fails this row under the 1 mm / 0.01 rad judge.


## Appendix

## qp_wbc

| solver | task | success | pos p95 mm | pos median mm | ori p95 rad | time p95 ms | time p50 ms | joint viol |
|---|---|---|---|---|---|---|---|---|
| dls | bimanual/rizon-carry-v0 | 0.00 | 3.35 | 3.35 | 0.0000 | 0.04 | 0.03 | 0.0000 |
| dls | reach/rizon-bimanual-cold-v0 | 0.00 | 121.77 | 0.00 | 0.0103 | 0.04 | 0.03 | 1.3970 |
| dls | reach/rizon-bimanual-warm-v0 | 0.67 | 1.90 | 0.96 | 0.0003 | 0.04 | 0.03 | 0.0000 |
| embodik | bimanual/rizon-carry-v0 | 0.00 | 3.95 | 3.95 | 0.0000 | 0.31 | 0.28 | 0.0000 |
| embodik | reach/rizon-bimanual-cold-v0 | 0.00 | 720.76 | 251.57 | 1.4262 | 3.53 | 0.53 | 0.0000 |
| embodik | reach/rizon-bimanual-warm-v0 | 0.67 | 1.91 | 0.99 | 0.0004 | 1.82 | 1.56 | 0.0000 |
| mink | bimanual/rizon-carry-v0 | 0.00 | 3.04 | 3.04 | 0.0000 | 0.14 | 0.12 | 0.0000 |
| mink | reach/rizon-bimanual-cold-v0 | 0.33 | 286.63 | 1.35 | 0.1681 | 0.15 | 0.13 | 0.0000 |
| mink | reach/rizon-bimanual-warm-v0 | 0.67 | 2.68 | 0.92 | 0.0008 | 0.14 | 0.13 | 0.0000 |
| pink | bimanual/rizon-carry-v0 | 0.00 | 1.62 | 1.62 | 0.0000 | 0.16 | 0.15 | 0.0000 |
| pink | reach/rizon-bimanual-cold-v0 | 0.67 | 286.48 | 0.22 | 0.1682 | 0.17 | 0.15 | 0.0000 |
| pink | reach/rizon-bimanual-warm-v0 | 1.00 | 0.93 | 0.89 | 0.0009 | 0.17 | 0.15 | 0.0000 |
| placo | bimanual/rizon-carry-v0 | 0.00 | 1.62 | 1.62 | 0.0000 | 0.02 | 0.01 | 0.0000 |
| placo | reach/rizon-bimanual-cold-v0 | 1.00 | 0.51 | 0.26 | 0.0006 | 0.02 | 0.01 | 0.0000 |
| placo | reach/rizon-bimanual-warm-v0 | 1.00 | 0.93 | 0.91 | 0.0009 | 0.04 | 0.01 | 0.0000 |

## N/A (unsupported, not failures)

- pyroki / reach/rizon-bimanual-cold-v0: two-hand PyRoki solve is not repeatable across processes on this robot
- pyroki / reach/rizon-bimanual-warm-v0: two-hand PyRoki solve is not repeatable across processes on this robot
- pyroki / bimanual/rizon-carry-v0: two-hand PyRoki solve is not repeatable across processes on this robot


## Morphology run notes

- Branch: `cursor/morphology-suite`
- Scored commit: `4ca4975a1f6fd631c19dee18e4e21dfe2e9acbd1`
- Two clean runs agreed on every scored field: 3562 rows, 0 success flips, 0 position or violation mismatches. Solve times differ.
- pytest: 32 passed. ruff: clean.
- `robots/.cache` after fetch: 4.0K.

### Consistency gate

| Robot | Max position diff | Max orientation diff | Used |
|---|---|---|---|
| Franka FR3 Duo | 3.081e-2 m | 8.916e-7 rad | no |
| Bimanual YAM source arm | 6.877e-1 m | 3.133 rad | no |
| Flexiv Rizon 4 source pair | 4.653e-16 m | 5.162e-8 rad | source only |
| Bimanual Rizon 4 | 8.968e-16 m | 5.162e-8 rad | yes |
| Flexiv Rizon 4R versus Rizon 4 MJCF | 1.708 m | 3.142 rad | no |
| RB-Y1 M 1.3 | 1.600e-2 m | 3.142 rad | no |
| RB-Y1 A 1.2 | not scored | not scored | no |

Details are in `docs/morphology.md`.
