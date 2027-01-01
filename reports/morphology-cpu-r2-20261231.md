# wbc-ik-bench report `run-20270101T014907Z`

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
      "setup_time_s": 0.2755179150008189,
      "jit_compile_time_s": 12.043170750001082,
      "resolved_settings": {
        "pos_weight": 50.0,
        "ori_weight": 10.0,
        "rest_weight": 0.0,
        "posture_source": "no rest cost in the recommended PyRoki IK row",
        "floating_base": false
      },
      "jit_compile_time_by_task_s": {
        "reach/rizon-bimanual-cold-v0": 4.7237468940002145,
        "reach/rizon-bimanual-warm-v0": 3.6528082990007533,
        "bimanual/rizon-carry-v0": 3.6666155570001138
      }
    },
    "dls": {
      "version": "pinocchio-dls-lm",
      "commit": null,
      "qp_solver": "none",
      "category": "qp_wbc",
      "available": true,
      "unavailable_reason": null,
      "setup_time_s": 0.0011057530009566108,
      "jit_compile_time_s": null
    },
    "embodik": {
      "version": "0.26.0",
      "commit": null,
      "qp_solver": "embodik-native",
      "category": "qp_wbc",
      "available": true,
      "unavailable_reason": null,
      "setup_time_s": 0.3579474179987301,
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
      "setup_time_s": 0.014587547999326489,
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
      "setup_time_s": 0.000917710000067018,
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
      "setup_time_s": 0.004458629000509973,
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
  "timestamp_utc": "2027-01-01T01:49:25Z",
  "bench_git_commit": "8d123a126cd5bdff66c9e052a953af56b3fd4596"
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
| embodik | bimanual/rizon-carry-v0 | error p95 3.95 mm | 0.30 | 0 | 0 | 0 |
| embodik | reach/rizon-bimanual-cold-v0 | error p95 728.35 mm | 0.56 | 0 | 0 | 7.55e-15 |
| embodik | reach/rizon-bimanual-warm-v0 | success 0.67 | 1.61 | 0 | 0 | 0 |
| mink | bimanual/rizon-carry-v0 | error p95 3.04 mm | 0.13 | 0 | 0 | 0 |
| mink | reach/rizon-bimanual-cold-v0 | success 0.33 | 0.14 | 0 | 1.67e-13 | 4.278e-10 |
| mink | reach/rizon-bimanual-warm-v0 | success 0.67 | 0.13 | 0 | 0 | 7.55e-15 |
| pink | bimanual/rizon-carry-v0 | error p95 1.62 mm | 0.15 | 0 | 0 | 7.105e-15 |
| pink | reach/rizon-bimanual-cold-v0 | success 0.67 | 0.15 | 0 | 6.661e-15 | 3.02e-11 |
| pink | reach/rizon-bimanual-warm-v0 | success 1.00 | 0.15 | 0 | 0 | 1.51e-14 |
| placo | bimanual/rizon-carry-v0 | error p95 1.62 mm | 0.01 | 0 | 0 | 9.77e-15 |
| placo | reach/rizon-bimanual-cold-v0 | success 1.00 | 0.01 | 0 | 1.354e-11 | 7.914e-09 |
| placo | reach/rizon-bimanual-warm-v0 | success 1.00 | 0.01 | 0 | 0 | 8.749e-14 |
| pyroki | bimanual/rizon-carry-v0 | success 1.00 | 5.16 | 0 | 0 | 0 |
| pyroki | reach/rizon-bimanual-cold-v0 | success 0.67 | 4.06 | 1 | 1.321e-06 | 0 |
| pyroki | reach/rizon-bimanual-warm-v0 | success 1.00 | 3.93 | 0 | 0 | 0 |

`warm_panda_001` is reachable. The stored best-achievable pose error is 0.0000 mm at q = [-0.1980, 0.0610, -2.5934, -0.9428, -0.2174, 3.4715, 1.3194, 0.0400, 0.0400]. Local solvers stop in a trap near a joint limit, so every solver fails this row under the 1 mm / 0.01 rad judge.


## Appendix

## qp_wbc

| solver | task | success | pos p95 mm | pos median mm | ori p95 rad | time p95 ms | time p50 ms | joint viol |
|---|---|---|---|---|---|---|---|---|
| dls | bimanual/rizon-carry-v0 | 0.00 | 3.35 | 3.35 | 0.0000 | 0.04 | 0.03 | 0.0000 |
| dls | reach/rizon-bimanual-cold-v0 | 0.00 | 121.77 | 0.00 | 0.0103 | 0.04 | 0.03 | 1.3970 |
| dls | reach/rizon-bimanual-warm-v0 | 0.67 | 1.90 | 0.96 | 0.0003 | 0.04 | 0.03 | 0.0000 |
| embodik | bimanual/rizon-carry-v0 | 0.00 | 3.95 | 3.95 | 0.0000 | 0.33 | 0.30 | 0.0000 |
| embodik | reach/rizon-bimanual-cold-v0 | 0.00 | 728.35 | 327.42 | 1.4559 | 3.09 | 0.56 | 0.0000 |
| embodik | reach/rizon-bimanual-warm-v0 | 0.67 | 1.91 | 0.99 | 0.0004 | 1.88 | 1.61 | 0.0000 |
| mink | bimanual/rizon-carry-v0 | 0.00 | 3.04 | 3.04 | 0.0000 | 0.14 | 0.13 | 0.0000 |
| mink | reach/rizon-bimanual-cold-v0 | 0.33 | 286.63 | 1.35 | 0.1681 | 0.15 | 0.14 | 0.0000 |
| mink | reach/rizon-bimanual-warm-v0 | 0.67 | 2.68 | 0.92 | 0.0008 | 0.15 | 0.13 | 0.0000 |
| pink | bimanual/rizon-carry-v0 | 0.00 | 1.62 | 1.62 | 0.0000 | 0.16 | 0.15 | 0.0000 |
| pink | reach/rizon-bimanual-cold-v0 | 0.67 | 286.48 | 0.22 | 0.1682 | 0.17 | 0.15 | 0.0000 |
| pink | reach/rizon-bimanual-warm-v0 | 1.00 | 0.93 | 0.89 | 0.0009 | 0.17 | 0.15 | 0.0000 |
| placo | bimanual/rizon-carry-v0 | 0.00 | 1.62 | 1.62 | 0.0000 | 0.02 | 0.01 | 0.0000 |
| placo | reach/rizon-bimanual-cold-v0 | 1.00 | 0.51 | 0.26 | 0.0006 | 0.02 | 0.01 | 0.0000 |
| placo | reach/rizon-bimanual-warm-v0 | 1.00 | 0.93 | 0.91 | 0.0009 | 0.04 | 0.01 | 0.0000 |

## single_shot_ik

| solver | task | success | pos p95 mm | pos median mm | ori p95 rad | time p95 ms | time p50 ms | joint viol |
|---|---|---|---|---|---|---|---|---|
| pyroki | bimanual/rizon-carry-v0 | 1.00 | 0.00 | 0.00 | 0.0000 | 7.16 | 5.16 | 0.0000 |
| pyroki | reach/rizon-bimanual-cold-v0 | 0.67 | 61.23 | 0.00 | 0.1093 | 4.81 | 4.06 | 0.0000 |
| pyroki | reach/rizon-bimanual-warm-v0 | 1.00 | 0.00 | 0.00 | 0.0000 | 4.47 | 3.93 | 0.0000 |


## Round 2 notes

- Scored commit: `8d123a126cd5bdff66c9e052a953af56b3fd4596`
- Two clean runs agreed on every scored field: 3608 rows, 0 mismatches.
- pytest: 32 passed. ruff: clean.
- Gate table, fitted transforms, PyRoki root cause, and carry feasibility are in `docs/morphology.md`.
- Round-1 results remain in `results/morphology-cpu-20261231`.
