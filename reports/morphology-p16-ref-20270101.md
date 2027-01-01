# wbc-ik-bench report `run-20270101T030901Z`

Manifest

```json
{
  "hardware": {
    "cpu_model": "Intel(R) Core(TM) Ultra 9 275HX",
    "cpu_count": 24,
    "ram_gb": 62.22,
    "os": "Linux 7.0.0-44-generic (x86_64)",
    "python": "3.12.3",
    "cpu_governor": "powersave",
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
      "setup_time_s": 0.43097290489822626,
      "jit_compile_time_s": 33.69724907539785,
      "resolved_settings": {
        "pos_weight": 50.0,
        "ori_weight": 10.0,
        "rest_weight": 0.0,
        "posture_source": "no rest cost in the recommended PyRoki IK row",
        "floating_base": false
      },
      "jit_compile_time_by_task_s": {
        "reach/rizon-bimanual-cold-v0": 3.7658860909286886,
        "reach/rizon-bimanual-warm-v0": 3.320566425099969,
        "bimanual/rizon-carry-v0": 3.140399083029479,
        "reach/fr3-duo-cold-v0": 2.9961601379327476,
        "reach/fr3-duo-warm-v0": 2.72849450702779,
        "bimanual/fr3-carry-v0": 2.542846461990848,
        "reach/yam-cold-v0": 2.1011854361277074,
        "reach/yam-warm-v0": 1.510758665157482,
        "wholebody/rby1m-cold-v0": 3.2340851260814816,
        "wholebody/rby1m-warm-v0": 2.567826823098585,
        "wholebody/rby1a-cold-v0": 3.1320965259801596,
        "wholebody/rby1a-warm-v0": 2.6569437929429114
      }
    },
    "dls": {
      "version": "pinocchio-dls-lm",
      "commit": null,
      "qp_solver": "none",
      "category": "qp_wbc",
      "available": true,
      "unavailable_reason": null,
      "setup_time_s": 0.0012748469598591328,
      "jit_compile_time_s": null
    },
    "embodik": {
      "version": "0.26.0",
      "commit": null,
      "qp_solver": "embodik-native",
      "category": "qp_wbc",
      "available": true,
      "unavailable_reason": null,
      "setup_time_s": 0.4397584970574826,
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
      "setup_time_s": 0.03589431312866509,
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
      "setup_time_s": 0.0012067260686308146,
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
      "setup_time_s": 0.0009026499465107918,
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
  "timestamp_utc": "2027-01-01T03:13:08Z",
  "bench_git_commit": "e9053668c2529bf341442964bfa4479ecd90e8c3"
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
| dls | bimanual/fr3-carry-v0 | error p95 1.84 mm | 0.03 | 0 | 0 | 0 |
| dls | bimanual/rizon-carry-v0 | error p95 3.35 mm | 0.03 | 0 | 0 | 0 |
| dls | reach/fr3-duo-cold-v0 | success 0.33 | 0.03 | 294 | 1.122 | 2.22e-14 |
| dls | reach/fr3-duo-warm-v0 | success 1.00 | 0.03 | 0 | 0 | 2.22e-14 |
| dls | reach/rizon-bimanual-cold-v0 | error p95 121.77 mm | 0.03 | 290 | 1.435 | 2.087e-14 |
| dls | reach/rizon-bimanual-warm-v0 | success 0.67 | 0.03 | 0 | 0 | 7.55e-15 |
| dls | reach/yam-cold-v0 | success 1.00 | 0.02 | 26 | 0.2114 | 8.882e-15 |
| dls | reach/yam-warm-v0 | success 0.67 | 0.02 | 179 | 0.8577 | 8.882e-15 |
| dls | wholebody/rby1a-cold-v0 | error p95 952.52 mm | 0.04 | 600 | 1.998 | 5.329e-15 |
| dls | wholebody/rby1a-warm-v0 | error p95 0.00 mm | 0.04 | 582 | 1.254 | 5.329e-15 |
| dls | wholebody/rby1m-cold-v0 | error p95 0.00 mm | 0.03 | 600 | 1.122 | 5.329e-15 |
| dls | wholebody/rby1m-warm-v0 | success 0.33 | 0.04 | 388 | 2.814 | 5.329e-15 |
| embodik | bimanual/fr3-carry-v0 | error p95 2.46 mm | 0.26 | 0 | 0 | 0 |
| embodik | bimanual/rizon-carry-v0 | error p95 3.95 mm | 0.22 | 0 | 0 | 0 |
| embodik | reach/fr3-duo-cold-v0 | error p95 585.39 mm | 0.49 | 0 | 0 | 2.22e-14 |
| embodik | reach/fr3-duo-warm-v0 | success 0.67 | 0.23 | 0 | 0 | 2.22e-14 |
| embodik | reach/rizon-bimanual-cold-v0 | error p95 728.35 mm | 0.40 | 0 | 0 | 7.55e-15 |
| embodik | reach/rizon-bimanual-warm-v0 | success 0.67 | 1.22 | 0 | 0 | 0 |
| embodik | reach/yam-cold-v0 | success 0.67 | 0.20 | 0 | 0 | 8.882e-15 |
| embodik | reach/yam-warm-v0 | success 0.33 | 0.25 | 0 | 0 | 8.882e-15 |
| embodik | wholebody/rby1a-cold-v0 | error p95 999.87 mm | 2.00 | 0 | 0 | 5.329e-15 |
| embodik | wholebody/rby1a-warm-v0 | error p95 276.88 mm | 6.17 | 0 | 0 | 2.665e-15 |
| embodik | wholebody/rby1m-cold-v0 | success 0.67 | 2.26 | 0 | 0 | 2.665e-15 |
| embodik | wholebody/rby1m-warm-v0 | success 0.67 | 0.53 | 0 | 0 | 2.665e-15 |
| mink | bimanual/fr3-carry-v0 | success 1.00 | 0.25 | 0 | 0 | 0 |
| mink | bimanual/rizon-carry-v0 | error p95 3.04 mm | 0.11 | 0 | 0 | 0 |
| mink | reach/fr3-duo-cold-v0 | error p95 158.89 mm | 0.27 | 0 | 7.505e-14 | 2.846e-10 |
| mink | reach/fr3-duo-warm-v0 | error p95 336.14 mm | 0.26 | 0 | 0 | 2.644e-10 |
| mink | reach/rizon-bimanual-cold-v0 | success 0.33 | 0.12 | 0 | 1.603e-13 | 2.915e-10 |
| mink | reach/rizon-bimanual-warm-v0 | success 0.67 | 0.11 | 0 | 0 | 5.196e-14 |
| mink | reach/yam-cold-v0 | success 0.33 | 0.23 | 14 | 3.886e-16 | 214.1 |
| mink | reach/yam-warm-v0 | error p95 196.29 mm | 0.24 | 211 | 3.733e-16 | 282.3 |
| mink | wholebody/rby1a-cold-v0 | error p95 1714.06 mm | 0.33 | 0 | 6.275e-13 | 1.105e-09 |
| mink | wholebody/rby1a-warm-v0 | error p95 1544.20 mm | 0.34 | 0 | 4.648e-14 | 3.88e-10 |
| mink | wholebody/rby1m-cold-v0 | error p95 1436.70 mm | 0.34 | 0 | 7.975e-12 | 8.582e-10 |
| mink | wholebody/rby1m-warm-v0 | error p95 1742.46 mm | 0.33 | 0 | 3.394e-13 | 1.027e-09 |
| pink | bimanual/fr3-carry-v0 | success 1.00 | 0.12 | 0 | 0 | 0 |
| pink | bimanual/rizon-carry-v0 | error p95 1.62 mm | 0.12 | 0 | 0 | 7.55e-15 |
| pink | reach/fr3-duo-cold-v0 | error p95 158.95 mm | 0.12 | 0 | 4.441e-16 | 1.903e-11 |
| pink | reach/fr3-duo-warm-v0 | success 0.67 | 0.12 | 0 | 0 | 7.461e-12 |
| pink | reach/rizon-bimanual-cold-v0 | success 0.67 | 0.13 | 0 | 6.217e-15 | 4.714e-11 |
| pink | reach/rizon-bimanual-warm-v0 | success 1.00 | 0.13 | 0 | 0 | 4.974e-14 |
| pink | reach/yam-cold-v0 | success 1.00 | 0.09 | 0 | 1.219e-16 | 3.411e-13 |
| pink | reach/yam-warm-v0 | success 0.67 | 0.09 | 0 | 0 | 9.77e-14 |
| pink | wholebody/rby1a-cold-v0 | success 1.00 | 0.18 | 0 | 4.054e-14 | 4.748e-11 |
| pink | wholebody/rby1a-warm-v0 | success 1.00 | 0.19 | 0 | 3.965e-14 | 3.729e-11 |
| pink | wholebody/rby1m-cold-v0 | success 0.67 | 0.18 | 0 | 1.054e-13 | 4.055e-11 |
| pink | wholebody/rby1m-warm-v0 | success 1.00 | 0.18 | 0 | 0 | 2.365e-11 |
| placo | bimanual/fr3-carry-v0 | success 1.00 | 0.01 | 0 | 0 | 0 |
| placo | bimanual/rizon-carry-v0 | error p95 1.62 mm | 0.01 | 0 | 0 | 9.77e-15 |
| placo | reach/fr3-duo-cold-v0 | error p95 158.55 mm | 0.01 | 0 | 4.299e-12 | 8.607e-09 |
| placo | reach/fr3-duo-warm-v0 | success 0.67 | 0.01 | 0 | 0 | 9.465e-09 |
| placo | reach/rizon-bimanual-cold-v0 | success 1.00 | 0.01 | 0 | 1.354e-11 | 7.914e-09 |
| placo | reach/rizon-bimanual-warm-v0 | success 1.00 | 0.01 | 0 | 0 | 8.749e-14 |
| placo | reach/yam-cold-v0 | success 1.00 | 0.01 | 0 | 3.776e-15 | 8.857e-12 |
| placo | reach/yam-warm-v0 | success 0.67 | 0.01 | 0 | 7.647e-15 | 2.706e-11 |
| placo | wholebody/rby1a-cold-v0 | success 1.00 | 0.04 | 0 | 4.943e-11 | 9.224e-09 |
| placo | wholebody/rby1a-warm-v0 | success 1.00 | 0.04 | 0 | 5.156e-11 | 9.751e-09 |
| placo | wholebody/rby1m-cold-v0 | success 0.67 | 0.03 | 0 | 3.978e-11 | 9.915e-09 |
| placo | wholebody/rby1m-warm-v0 | success 1.00 | 0.04 | 0 | 3.146e-11 | 9.814e-09 |
| pyroki | bimanual/fr3-carry-v0 | success 1.00 | 3.09 | 0 | 0 | 0 |
| pyroki | bimanual/rizon-carry-v0 | success 1.00 | 7.32 | 0 | 0 | 0 |
| pyroki | reach/fr3-duo-cold-v0 | error p95 125.31 mm | 9.24 | 2 | 1.133e-06 | 0 |
| pyroki | reach/fr3-duo-warm-v0 | success 1.00 | 5.00 | 0 | 0 | 0 |
| pyroki | reach/rizon-bimanual-cold-v0 | success 0.67 | 6.31 | 1 | 1.321e-06 | 0 |
| pyroki | reach/rizon-bimanual-warm-v0 | success 1.00 | 3.84 | 0 | 0 | 0 |
| pyroki | reach/yam-cold-v0 | success 1.00 | 1.87 | 0 | 0 | 0 |
| pyroki | reach/yam-warm-v0 | success 0.67 | 2.14 | 0 | 0 | 0 |
| pyroki | wholebody/rby1a-cold-v0 | success 0.67 | 7.38 | 0 | 4.781e-08 | 0 |
| pyroki | wholebody/rby1a-warm-v0 | success 1.00 | 5.26 | 0 | 1.627e-07 | 0 |
| pyroki | wholebody/rby1m-cold-v0 | success 0.33 | 16.69 | 2 | 0.01143 | 0 |
| pyroki | wholebody/rby1m-warm-v0 | success 1.00 | 6.77 | 0 | 3.62e-07 | 0 |

`warm_panda_001` is reachable. The stored best-achievable pose error is 0.0000 mm at q = [-0.1980, 0.0610, -2.5934, -0.9428, -0.2174, 3.4715, 1.3194, 0.0400, 0.0400]. Local solvers stop in a trap near a joint limit, so every solver fails this row under the 1 mm / 0.01 rad judge.


## Appendix

## qp_wbc

| solver | task | success | pos p95 mm | pos median mm | ori p95 rad | time p95 ms | time p50 ms | joint viol |
|---|---|---|---|---|---|---|---|---|
| dls | bimanual/fr3-carry-v0 | 0.00 | 1.84 | 1.84 | 0.0003 | 0.04 | 0.03 | 0.0000 |
| dls | bimanual/rizon-carry-v0 | 0.00 | 3.35 | 3.35 | 0.0000 | 0.04 | 0.03 | 0.0000 |
| dls | reach/fr3-duo-cold-v0 | 0.33 | 0.88 | 0.00 | 0.0001 | 0.03 | 0.03 | 1.0586 |
| dls | reach/fr3-duo-warm-v0 | 1.00 | 1.00 | 0.99 | 0.0001 | 0.03 | 0.03 | 0.0000 |
| dls | reach/rizon-bimanual-cold-v0 | 0.00 | 121.77 | 0.00 | 0.0103 | 0.04 | 0.03 | 1.3970 |
| dls | reach/rizon-bimanual-warm-v0 | 0.67 | 1.90 | 0.96 | 0.0003 | 0.04 | 0.03 | 0.0000 |
| dls | reach/yam-cold-v0 | 1.00 | 0.97 | 0.96 | 0.0001 | 0.02 | 0.02 | 0.0000 |
| dls | reach/yam-warm-v0 | 0.67 | 42.67 | 0.92 | 0.0031 | 0.02 | 0.02 | 0.8577 |
| dls | wholebody/rby1a-cold-v0 | 0.00 | 952.52 | 0.00 | 2.8144 | 0.04 | 0.04 | 1.9981 |
| dls | wholebody/rby1a-warm-v0 | 0.00 | 0.00 | 0.00 | 0.0000 | 0.04 | 0.04 | 1.0770 |
| dls | wholebody/rby1m-cold-v0 | 0.00 | 0.00 | 0.00 | 0.0000 | 0.04 | 0.03 | 1.1220 |
| dls | wholebody/rby1m-warm-v0 | 0.33 | 0.48 | 0.00 | 0.0001 | 0.04 | 0.04 | 2.8137 |
| embodik | bimanual/fr3-carry-v0 | 0.00 | 2.46 | 2.46 | 0.0004 | 0.28 | 0.26 | 0.0000 |
| embodik | bimanual/rizon-carry-v0 | 0.00 | 3.95 | 3.95 | 0.0000 | 0.23 | 0.22 | 0.0000 |
| embodik | reach/fr3-duo-cold-v0 | 0.00 | 585.39 | 355.12 | 1.6853 | 2.00 | 0.49 | 0.0000 |
| embodik | reach/fr3-duo-warm-v0 | 0.67 | 49.68 | 0.95 | 0.0194 | 0.39 | 0.23 | 0.0000 |
| embodik | reach/rizon-bimanual-cold-v0 | 0.00 | 728.35 | 327.42 | 1.4559 | 2.32 | 0.40 | 0.0000 |
| embodik | reach/rizon-bimanual-warm-v0 | 0.67 | 1.91 | 0.99 | 0.0004 | 1.41 | 1.22 | 0.0000 |
| embodik | reach/yam-cold-v0 | 0.67 | 23.88 | 0.98 | 0.0008 | 0.28 | 0.20 | 0.0000 |
| embodik | reach/yam-warm-v0 | 0.33 | 84.81 | 4.96 | 0.0151 | 0.41 | 0.25 | 0.0000 |
| embodik | wholebody/rby1a-cold-v0 | 0.00 | 999.87 | 726.33 | 2.3454 | 2.83 | 2.00 | 0.0000 |
| embodik | wholebody/rby1a-warm-v0 | 0.00 | 276.88 | 65.95 | 0.4322 | 11.51 | 6.17 | 0.0000 |
| embodik | wholebody/rby1m-cold-v0 | 0.67 | 511.88 | 0.31 | 0.7663 | 3.67 | 2.26 | 0.0000 |
| embodik | wholebody/rby1m-warm-v0 | 0.67 | 455.39 | 0.32 | 0.6577 | 6.06 | 0.53 | 0.0000 |
| mink | bimanual/fr3-carry-v0 | 1.00 | 0.59 | 0.59 | 0.0001 | 0.29 | 0.25 | 0.0000 |
| mink | bimanual/rizon-carry-v0 | 0.00 | 3.04 | 3.04 | 0.0000 | 0.12 | 0.11 | 0.0000 |
| mink | reach/fr3-duo-cold-v0 | 0.00 | 158.89 | 113.58 | 0.0784 | 0.38 | 0.27 | 0.0000 |
| mink | reach/fr3-duo-warm-v0 | 0.00 | 336.14 | 3.70 | 0.0037 | 0.36 | 0.26 | 0.0000 |
| mink | reach/rizon-bimanual-cold-v0 | 0.33 | 286.63 | 1.35 | 0.1681 | 0.13 | 0.12 | 0.0000 |
| mink | reach/rizon-bimanual-warm-v0 | 0.67 | 2.68 | 0.92 | 0.0008 | 0.12 | 0.11 | 0.0000 |
| mink | reach/yam-cold-v0 | 0.33 | 14.54 | 4.86 | 0.0006 | 0.27 | 0.23 | 0.0000 |
| mink | reach/yam-warm-v0 | 0.00 | 196.29 | 6.33 | 0.0256 | 0.34 | 0.24 | 0.0000 |
| mink | wholebody/rby1a-cold-v0 | 0.00 | 1714.06 | 1440.96 | 2.0589 | 0.44 | 0.33 | 0.0000 |
| mink | wholebody/rby1a-warm-v0 | 0.00 | 1544.20 | 1310.78 | 2.6901 | 0.40 | 0.34 | 0.0000 |
| mink | wholebody/rby1m-cold-v0 | 0.00 | 1436.70 | 1155.79 | 3.0365 | 0.47 | 0.34 | 0.0000 |
| mink | wholebody/rby1m-warm-v0 | 0.00 | 1742.46 | 1036.21 | 3.1205 | 0.46 | 0.33 | 0.0000 |
| pink | bimanual/fr3-carry-v0 | 1.00 | 0.03 | 0.03 | 0.0000 | 0.14 | 0.12 | 0.0000 |
| pink | bimanual/rizon-carry-v0 | 0.00 | 1.62 | 1.62 | 0.0000 | 0.14 | 0.12 | 0.0000 |
| pink | reach/fr3-duo-cold-v0 | 0.00 | 158.95 | 113.67 | 0.0784 | 0.13 | 0.12 | 0.0000 |
| pink | reach/fr3-duo-warm-v0 | 0.67 | 335.86 | 0.20 | 0.0009 | 0.14 | 0.12 | 0.0000 |
| pink | reach/rizon-bimanual-cold-v0 | 0.67 | 286.48 | 0.22 | 0.1682 | 0.16 | 0.13 | 0.0000 |
| pink | reach/rizon-bimanual-warm-v0 | 1.00 | 0.93 | 0.89 | 0.0009 | 0.15 | 0.13 | 0.0000 |
| pink | reach/yam-cold-v0 | 1.00 | 0.53 | 0.15 | 0.0011 | 0.11 | 0.09 | 0.0000 |
| pink | reach/yam-warm-v0 | 0.67 | 4.50 | 0.70 | 0.0006 | 0.10 | 0.09 | 0.0000 |
| pink | wholebody/rby1a-cold-v0 | 1.00 | 0.90 | 0.31 | 0.0009 | 0.21 | 0.18 | 0.0000 |
| pink | wholebody/rby1a-warm-v0 | 1.00 | 0.60 | 0.48 | 0.0016 | 0.22 | 0.19 | 0.0000 |
| pink | wholebody/rby1m-cold-v0 | 0.67 | 204.54 | 0.87 | 0.1114 | 0.21 | 0.18 | 0.0000 |
| pink | wholebody/rby1m-warm-v0 | 1.00 | 0.88 | 0.69 | 0.0019 | 0.21 | 0.18 | 0.0000 |
| placo | bimanual/fr3-carry-v0 | 1.00 | 0.03 | 0.03 | 0.0000 | 0.01 | 0.01 | 0.0000 |
| placo | bimanual/rizon-carry-v0 | 0.00 | 1.62 | 1.62 | 0.0000 | 0.02 | 0.01 | 0.0000 |
| placo | reach/fr3-duo-cold-v0 | 0.00 | 158.55 | 113.65 | 0.0791 | 0.02 | 0.01 | 0.0000 |
| placo | reach/fr3-duo-warm-v0 | 0.67 | 335.79 | 0.20 | 0.0031 | 0.02 | 0.01 | 0.0000 |
| placo | reach/rizon-bimanual-cold-v0 | 1.00 | 0.51 | 0.26 | 0.0006 | 0.02 | 0.01 | 0.0000 |
| placo | reach/rizon-bimanual-warm-v0 | 1.00 | 0.93 | 0.91 | 0.0009 | 0.03 | 0.01 | 0.0000 |
| placo | reach/yam-cold-v0 | 1.00 | 0.15 | 0.13 | 0.0013 | 0.02 | 0.01 | 0.0000 |
| placo | reach/yam-warm-v0 | 0.67 | 4.49 | 0.61 | 0.0006 | 0.01 | 0.01 | 0.0000 |
| placo | wholebody/rby1a-cold-v0 | 1.00 | 0.47 | 0.36 | 0.0017 | 0.06 | 0.04 | 0.0000 |
| placo | wholebody/rby1a-warm-v0 | 1.00 | 0.55 | 0.42 | 0.0010 | 0.06 | 0.04 | 0.0000 |
| placo | wholebody/rby1m-cold-v0 | 0.67 | 204.48 | 0.81 | 0.1117 | 0.06 | 0.03 | 0.0000 |
| placo | wholebody/rby1m-warm-v0 | 1.00 | 0.67 | 0.46 | 0.0014 | 0.06 | 0.04 | 0.0000 |

## single_shot_ik

| solver | task | success | pos p95 mm | pos median mm | ori p95 rad | time p95 ms | time p50 ms | joint viol |
|---|---|---|---|---|---|---|---|---|
| pyroki | bimanual/fr3-carry-v0 | 1.00 | 0.00 | 0.00 | 0.0000 | 3.79 | 3.09 | 0.0000 |
| pyroki | bimanual/rizon-carry-v0 | 1.00 | 0.00 | 0.00 | 0.0000 | 9.89 | 7.32 | 0.0000 |
| pyroki | reach/fr3-duo-cold-v0 | 0.00 | 125.31 | 122.21 | 0.6400 | 9.47 | 9.24 | 0.0000 |
| pyroki | reach/fr3-duo-warm-v0 | 1.00 | 0.00 | 0.00 | 0.0000 | 5.94 | 5.00 | 0.0000 |
| pyroki | reach/rizon-bimanual-cold-v0 | 0.67 | 61.23 | 0.00 | 0.1093 | 8.17 | 6.31 | 0.0000 |
| pyroki | reach/rizon-bimanual-warm-v0 | 1.00 | 0.00 | 0.00 | 0.0000 | 4.57 | 3.84 | 0.0000 |
| pyroki | reach/yam-cold-v0 | 1.00 | 0.00 | 0.00 | 0.0000 | 2.32 | 1.87 | 0.0000 |
| pyroki | reach/yam-warm-v0 | 0.67 | 3.01 | 0.00 | 0.0106 | 2.49 | 2.14 | 0.0000 |
| pyroki | wholebody/rby1a-cold-v0 | 0.67 | 12.40 | 0.00 | 0.1484 | 8.42 | 7.38 | 0.0000 |
| pyroki | wholebody/rby1a-warm-v0 | 1.00 | 0.01 | 0.00 | 0.0001 | 8.43 | 5.26 | 0.0000 |
| pyroki | wholebody/rby1m-cold-v0 | 0.33 | 1088.04 | 62.68 | 0.7307 | 18.36 | 16.69 | 0.0114 |
| pyroki | wholebody/rby1m-warm-v0 | 1.00 | 0.03 | 0.00 | 0.0003 | 12.25 | 6.77 | 0.0000 |

