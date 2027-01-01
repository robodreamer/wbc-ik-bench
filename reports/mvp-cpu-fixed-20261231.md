# wbc-ik-bench report `run-20261231T183451Z`

Labeled CPU run after the adapter and judge fixes. Scored commit `a89bfab5f816794eaf499dc9514acb771a39674d`. One problem per `mvp` task, recommended settings, one repeat. The earlier run `mvp-cpu-first-20261231` is unchanged except that its row log is now gzipped.

`reach/panda-cold-v0` is a basin test. Headline distance is to the offline best achievable pose. Single-shot PyRoki rows are scored without the per-step velocity check. mink, pink, DLS, and PyRoki do not declare collision support, so `collision/g1-self-v0` is N/A for those solvers.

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
    "dls": {
      "version": "pinocchio-dls-lm",
      "commit": null,
      "qp_solver": "none",
      "category": "qp_wbc",
      "available": true,
      "unavailable_reason": null,
      "setup_time_s": 0.0005479460000969993,
      "jit_compile_time_s": null
    },
    "embodik": {
      "version": "0.26.0",
      "commit": null,
      "qp_solver": "embodik-native",
      "category": "qp_wbc",
      "available": true,
      "unavailable_reason": null,
      "setup_time_s": 2.023031085999719,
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
      "setup_time_s": 0.020490180000251712,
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
      "setup_time_s": 0.0005787929999314656,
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
      "setup_time_s": 0.7530689879999954,
      "jit_compile_time_s": null,
      "resolved_settings": {
        "frame_weight": 1.0,
        "posture_weight": 1e-06,
        "posture_source": "https://placo.readthedocs.io/en/stable/kinematics/regularization.html posture joints task weight 1e-6",
        "velocity_limits": "URDF, solver.enable_velocity_limits(True)"
      }
    },
    "pyroki": {
      "version": "0.0.0",
      "commit": null,
      "qp_solver": "jaxls-dense_cholesky",
      "category": "single_shot_ik",
      "available": true,
      "unavailable_reason": null,
      "setup_time_s": 0.4257262040000569,
      "jit_compile_time_s": 19.550760804000674,
      "resolved_settings": {
        "pos_weight": 50.0,
        "ori_weight": 10.0,
        "rest_weight": 0.0,
        "posture_source": "no rest cost in the recommended PyRoki IK row",
        "floating_base": false
      },
      "jit_compile_time_by_task_s": {
        "reach/panda-cold-v0": 3.47672254400004,
        "reach/panda-warm-v0": 0.0,
        "reach/g1-left-arm-cold-v0": 8.067336649000026,
        "reach/g1-left-arm-warm-v0": 0.0,
        "wholebody/g1-bimanual-v0": 8.006701611000608,
        "wholebody/g1-conflict-v0": 0.0,
        "wholebody/g1-hold-posture-v0": 0.0,
        "limits/panda-v0": 0.0
      }
    }
  },
  "tolerances": {
    "position_m": 0.001,
    "orientation_rad": 0.01
  },
  "settings_column": "recommended",
  "suite": "mvp",
  "timestamp_utc": "2026-12-31T18:37:45Z",
  "bench_git_commit": "a89bfab5f816794eaf499dc9514acb771a39674d"
}
```

Headline metrics follow PROTOCOL.md. Appendix tables keep the rest.
Unsupported solver/task pairs are N/A and are listed separately.

## Headline

| solver | task | headline | p50 time ms | violating steps | max viol |
|---|---|---|---|---|---|
| dls | limits/panda-v0 | limits; dist-to-best p95 0.94 mm; final err p95 0.94 mm | 0.06 | 0 | 4.885e-15 |
| dls | reach/g1-left-arm-cold-v0 | success 1.00 | 0.17 | 0 | 7.105e-15 |
| dls | reach/g1-left-arm-warm-v0 | success 1.00 | 0.17 | 0 | 0 |
| dls | reach/panda-cold-v0 | basin; dist-to-best p95 83.45 mm; final err p95 83.45 mm | 0.06 | 0 | 1.599e-14 |
| dls | reach/panda-warm-v0 | success 1.00 | 0.06 | 0 | 4.885e-15 |
| dls | tracking/panda-circle-v0 | mean 3.22 mm; p95 25.15 mm; max 74.89 mm | 0.06 | 0 | 8.882e-16 |
| dls | tracking/panda-figure8-v0 | mean 0.44 mm; p95 1.43 mm; max 1.47 mm | 0.06 | 0 | 0 |
| dls | tracking/panda-line-v0 | mean 1.80 mm; p95 3.19 mm; max 54.42 mm | 0.06 | 0 | 8.882e-16 |
| dls | wholebody/g1-bimanual-v0 | success 1.00 | 0.17 | 0 | 0 |
| dls | wholebody/g1-conflict-v0 | success 1.00 | 0.17 | 0 | 7.105e-15 |
| dls | wholebody/g1-hold-posture-v0 | success 1.00 | 0.17 | 0 | 0 |
| embodik | collision/g1-self-v0 | success 1.00 | 72.32 | 0 | 0 |
| embodik | limits/panda-v0 | limits; dist-to-best p95 1.21 mm; final err p95 1.21 mm | 0.17 | 0 | 4.885e-15 |
| embodik | reach/g1-left-arm-cold-v0 | success 1.00 | 0.93 | 0 | 0 |
| embodik | reach/g1-left-arm-warm-v0 | success 1.00 | 0.94 | 0 | 0 |
| embodik | reach/panda-cold-v0 | basin; dist-to-best p95 409.09 mm; final err p95 409.09 mm | 0.45 | 0 | 1.599e-14 |
| embodik | reach/panda-warm-v0 | success 1.00 | 0.17 | 0 | 0 |
| embodik | tracking/panda-circle-v0 | mean 2.94 mm; p95 20.52 mm; max 74.37 mm | 0.18 | 0 | 0 |
| embodik | tracking/panda-figure8-v0 | mean 0.18 mm; p95 0.71 mm; max 0.75 mm | 0.16 | 0 | 0 |
| embodik | tracking/panda-line-v0 | mean 1.70 mm; p95 2.63 mm; max 54.34 mm | 0.16 | 0 | 0 |
| embodik | wholebody/g1-bimanual-v0 | success 1.00 | 1.05 | 0 | 0 |
| embodik | wholebody/g1-conflict-v0 | error p95 13.92 mm | 1.71 | 0 | 0 |
| embodik | wholebody/g1-hold-posture-v0 | success 1.00 | 1.06 | 0 | 0 |
| mink | limits/panda-v0 | limits; dist-to-best p95 0.90 mm; final err p95 0.90 mm | 0.12 | 0 | 6.416e-11 |
| mink | reach/g1-left-arm-cold-v0 | success 1.00 | 0.18 | 0 | 0 |
| mink | reach/g1-left-arm-warm-v0 | success 1.00 | 0.15 | 0 | 0 |
| mink | reach/panda-cold-v0 | basin; dist-to-best p95 38.67 mm; final err p95 38.67 mm | 0.12 | 0 | 1.741e-10 |
| mink | reach/panda-warm-v0 | success 1.00 | 0.13 | 0 | 4.885e-15 |
| mink | tracking/panda-circle-v0 | mean 2.70 mm; p95 15.35 mm; max 71.49 mm | 0.11 | 0 | 2.22e-15 |
| mink | tracking/panda-figure8-v0 | mean 0.08 mm; p95 0.29 mm; max 0.31 mm | 0.11 | 0 | 0 |
| mink | tracking/panda-line-v0 | mean 1.67 mm; p95 5.27 mm; max 51.56 mm | 0.11 | 0 | 4.441e-15 |
| mink | wholebody/g1-bimanual-v0 | success 1.00 | 0.18 | 0 | 0 |
| mink | wholebody/g1-conflict-v0 | success 1.00 | 0.18 | 0 | 6.395e-14 |
| mink | wholebody/g1-hold-posture-v0 | success 1.00 | 0.18 | 0 | 0 |
| pink | limits/panda-v0 | limits; dist-to-best p95 0.05 mm; final err p95 0.05 mm | 0.12 | 0 | 4.121e-13 |
| pink | reach/g1-left-arm-cold-v0 | success 1.00 | 0.25 | 0 | 0 |
| pink | reach/g1-left-arm-warm-v0 | success 1.00 | 0.24 | 0 | 0 |
| pink | reach/panda-cold-v0 | basin; dist-to-best p95 38.65 mm; final err p95 38.65 mm | 0.11 | 0 | 3.507e-12 |
| pink | reach/panda-warm-v0 | success 1.00 | 0.12 | 0 | 2.709e-14 |
| pink | tracking/panda-circle-v0 | mean 2.39 mm; p95 15.35 mm; max 71.49 mm | 0.11 | 0 | 1.332e-15 |
| pink | tracking/panda-figure8-v0 | mean 0.01 mm; p95 0.03 mm; max 0.04 mm | 0.11 | 0 | 0 |
| pink | tracking/panda-line-v0 | mean 1.51 mm; p95 5.27 mm; max 51.56 mm | 0.11 | 0 | 1.332e-15 |
| pink | wholebody/g1-bimanual-v0 | success 1.00 | 0.27 | 0 | 0 |
| pink | wholebody/g1-conflict-v0 | error p95 32.59 mm | 0.30 | 0 | 3.446e-13 |
| pink | wholebody/g1-hold-posture-v0 | success 1.00 | 0.26 | 0 | 0 |
| placo | collision/g1-self-v0 | error p95 20.71 mm | 313.02 | 250 | 0.09997 |
| placo | limits/panda-v0 | limits; dist-to-best p95 0.05 mm; final err p95 0.05 mm | 0.01 | 4 | 3.468e-09 |
| placo | reach/g1-left-arm-cold-v0 | success 1.00 | 0.03 | 0 | 0 |
| placo | reach/g1-left-arm-warm-v0 | success 1.00 | 0.02 | 0 | 0 |
| placo | reach/panda-cold-v0 | basin; dist-to-best p95 38.65 mm; final err p95 38.65 mm | 0.01 | 8 | 9.777e-09 |
| placo | reach/panda-warm-v0 | success 1.00 | 0.01 | 0 | 2.533e-12 |
| placo | tracking/panda-circle-v0 | mean 2.38 mm; p95 15.31 mm; max 71.51 mm | 0.01 | 0 | 1.332e-15 |
| placo | tracking/panda-figure8-v0 | mean 0.01 mm; p95 0.03 mm; max 0.04 mm | 0.01 | 0 | 0 |
| placo | tracking/panda-line-v0 | mean 1.51 mm; p95 5.24 mm; max 51.54 mm | 0.01 | 0 | 1.332e-15 |
| placo | wholebody/g1-bimanual-v0 | success 1.00 | 0.04 | 0 | 0 |
| placo | wholebody/g1-conflict-v0 | error p95 39.97 mm | 0.07 | 0 | 2.818e-11 |
| placo | wholebody/g1-hold-posture-v0 | success 1.00 | 0.04 | 0 | 0 |
| pyroki | limits/panda-v0 | limits; dist-to-best p95 0.00 mm; final err p95 0.00 mm | 2173.90 | 0 | 0 |
| pyroki | reach/g1-left-arm-cold-v0 | success 1.00; G1 floating base optimized from q0 | 5665.39 | 0 | 0 |
| pyroki | reach/g1-left-arm-warm-v0 | success 1.00; G1 floating base optimized from q0 | 6177.71 | 0 | 0 |
| pyroki | reach/panda-cold-v0 | basin; dist-to-best p95 0.00 mm; final err p95 0.00 mm | 2108.73 | 0 | 0 |
| pyroki | reach/panda-warm-v0 | success 1.00 | 2110.48 | 0 | 0 |
| pyroki | wholebody/g1-bimanual-v0 | success 1.00; G1 floating base optimized from q0 | 6998.27 | 0 | 0 |
| pyroki | wholebody/g1-conflict-v0 | success 1.00; G1 floating base optimized from q0 | 6822.51 | 0 | 0 |
| pyroki | wholebody/g1-hold-posture-v0 | success 1.00; G1 floating base optimized from q0 | 7128.63 | 0 | 0 |

## Appendix

## qp_wbc

| solver | task | success | pos p95 mm | pos median mm | ori p95 rad | time p95 ms | time p50 ms | joint viol |
|---|---|---|---|---|---|---|---|---|
| dls | limits/panda-v0 | 1.00 | 0.94 | 0.94 | 0.0001 | 0.07 | 0.06 | 0.0000 |
| dls | reach/g1-left-arm-cold-v0 | 1.00 | 0.39 | 0.39 | 0.0009 | 0.19 | 0.17 | 0.0000 |
| dls | reach/g1-left-arm-warm-v0 | 1.00 | 0.19 | 0.19 | 0.0000 | 0.17 | 0.17 | 0.0000 |
| dls | reach/panda-cold-v0 | 0.00 | 83.45 | 83.45 | 0.1547 | 0.07 | 0.06 | 0.0000 |
| dls | reach/panda-warm-v0 | 1.00 | 0.91 | 0.91 | 0.0002 | 0.07 | 0.06 | 0.0000 |
| dls | tracking/panda-circle-v0 | 1.00 | 0.00 | 0.00 | 0.0000 | 0.07 | 0.06 | 0.0000 |
| dls | tracking/panda-figure8-v0 | 1.00 | 0.00 | 0.00 | 0.0000 | 0.07 | 0.06 | 0.0000 |
| dls | tracking/panda-line-v0 | 1.00 | 0.00 | 0.00 | 0.0000 | 0.07 | 0.06 | 0.0000 |
| dls | wholebody/g1-bimanual-v0 | 1.00 | 0.00 | 0.00 | 0.0000 | 0.19 | 0.17 | 0.0000 |
| dls | wholebody/g1-conflict-v0 | 1.00 | 0.00 | 0.00 | 0.0000 | 0.22 | 0.17 | 0.0000 |
| dls | wholebody/g1-hold-posture-v0 | 1.00 | 0.00 | 0.00 | 0.0000 | 0.22 | 0.17 | 0.0000 |
| embodik | collision/g1-self-v0 | 1.00 | 0.03 | 0.03 | 0.0001 | 91.65 | 72.32 | 0.0000 |
| embodik | limits/panda-v0 | 0.00 | 1.21 | 1.21 | 0.0002 | 0.20 | 0.17 | 0.0000 |
| embodik | reach/g1-left-arm-cold-v0 | 1.00 | 0.51 | 0.51 | 0.0003 | 1.03 | 0.93 | 0.0000 |
| embodik | reach/g1-left-arm-warm-v0 | 1.00 | 0.03 | 0.03 | 0.0000 | 0.94 | 0.94 | 0.0000 |
| embodik | reach/panda-cold-v0 | 0.00 | 409.09 | 409.09 | 0.1888 | 0.78 | 0.45 | 0.0000 |
| embodik | reach/panda-warm-v0 | 1.00 | 1.00 | 1.00 | 0.0002 | 0.21 | 0.17 | 0.0000 |
| embodik | tracking/panda-circle-v0 | 1.00 | 0.00 | 0.00 | 0.0000 | 0.22 | 0.18 | 0.0000 |
| embodik | tracking/panda-figure8-v0 | 1.00 | 0.00 | 0.00 | 0.0000 | 0.21 | 0.16 | 0.0000 |
| embodik | tracking/panda-line-v0 | 1.00 | 0.00 | 0.00 | 0.0000 | 0.20 | 0.16 | 0.0000 |
| embodik | wholebody/g1-bimanual-v0 | 1.00 | 0.00 | 0.00 | 0.0000 | 1.09 | 1.05 | 0.0000 |
| embodik | wholebody/g1-conflict-v0 | 0.00 | 13.92 | 13.92 | 0.0021 | 1.75 | 1.71 | 0.0000 |
| embodik | wholebody/g1-hold-posture-v0 | 1.00 | 0.00 | 0.00 | 0.0000 | 1.15 | 1.06 | 0.0000 |
| mink | limits/panda-v0 | 1.00 | 0.90 | 0.90 | 0.0001 | 0.14 | 0.12 | 0.0000 |
| mink | reach/g1-left-arm-cold-v0 | 1.00 | 0.00 | 0.00 | 0.0000 | 0.18 | 0.18 | 0.0000 |
| mink | reach/g1-left-arm-warm-v0 | 1.00 | 0.00 | 0.00 | 0.0000 | 0.15 | 0.15 | 0.0000 |
| mink | reach/panda-cold-v0 | 0.00 | 38.67 | 38.67 | 0.0105 | 0.16 | 0.12 | 0.0000 |
| mink | reach/panda-warm-v0 | 1.00 | 0.64 | 0.64 | 0.0003 | 0.14 | 0.13 | 0.0000 |
| mink | tracking/panda-circle-v0 | 1.00 | 0.50 | 0.50 | 0.0001 | 0.12 | 0.11 | 0.0000 |
| mink | tracking/panda-figure8-v0 | 1.00 | 0.01 | 0.01 | 0.0000 | 0.12 | 0.11 | 0.0000 |
| mink | tracking/panda-line-v0 | 1.00 | 0.30 | 0.30 | 0.0000 | 0.13 | 0.11 | 0.0000 |
| mink | wholebody/g1-bimanual-v0 | 1.00 | 0.00 | 0.00 | 0.0000 | 0.21 | 0.18 | 0.0000 |
| mink | wholebody/g1-conflict-v0 | 1.00 | 0.62 | 0.62 | 0.0000 | 0.24 | 0.18 | 0.0000 |
| mink | wholebody/g1-hold-posture-v0 | 1.00 | 0.00 | 0.00 | 0.0000 | 0.22 | 0.18 | 0.0000 |
| pink | limits/panda-v0 | 1.00 | 0.05 | 0.05 | 0.0001 | 0.14 | 0.12 | 0.0000 |
| pink | reach/g1-left-arm-cold-v0 | 1.00 | 0.00 | 0.00 | 0.0000 | 0.25 | 0.25 | 0.0000 |
| pink | reach/g1-left-arm-warm-v0 | 1.00 | 0.00 | 0.00 | 0.0000 | 0.24 | 0.24 | 0.0000 |
| pink | reach/panda-cold-v0 | 0.00 | 38.65 | 38.65 | 0.0105 | 0.13 | 0.11 | 0.0000 |
| pink | reach/panda-warm-v0 | 1.00 | 0.02 | 0.02 | 0.0002 | 0.15 | 0.12 | 0.0000 |
| pink | tracking/panda-circle-v0 | 1.00 | 0.01 | 0.01 | 0.0000 | 0.12 | 0.11 | 0.0000 |
| pink | tracking/panda-figure8-v0 | 1.00 | 0.00 | 0.00 | 0.0000 | 0.12 | 0.11 | 0.0000 |
| pink | tracking/panda-line-v0 | 1.00 | 0.00 | 0.00 | 0.0000 | 0.12 | 0.11 | 0.0000 |
| pink | wholebody/g1-bimanual-v0 | 1.00 | 0.00 | 0.00 | 0.0000 | 0.30 | 0.27 | 0.0000 |
| pink | wholebody/g1-conflict-v0 | 0.00 | 32.59 | 32.59 | 0.1025 | 0.33 | 0.30 | 0.0000 |
| pink | wholebody/g1-hold-posture-v0 | 1.00 | 0.00 | 0.00 | 0.0000 | 0.28 | 0.26 | 0.0000 |
| placo | collision/g1-self-v0 | 0.00 | 20.71 | 20.71 | 0.1134 | 331.13 | 313.02 | 0.0000 |
| placo | limits/panda-v0 | 1.00 | 0.05 | 0.05 | 0.0002 | 0.01 | 0.01 | 0.0000 |
| placo | reach/g1-left-arm-cold-v0 | 1.00 | 0.06 | 0.06 | 0.0000 | 0.03 | 0.03 | 0.0000 |
| placo | reach/g1-left-arm-warm-v0 | 1.00 | 0.00 | 0.00 | 0.0000 | 0.02 | 0.02 | 0.0000 |
| placo | reach/panda-cold-v0 | 0.00 | 38.65 | 38.65 | 0.0105 | 0.01 | 0.01 | 0.0000 |
| placo | reach/panda-warm-v0 | 1.00 | 0.02 | 0.02 | 0.0002 | 0.02 | 0.01 | 0.0000 |
| placo | tracking/panda-circle-v0 | 1.00 | 0.01 | 0.01 | 0.0000 | 0.01 | 0.01 | 0.0000 |
| placo | tracking/panda-figure8-v0 | 1.00 | 0.00 | 0.00 | 0.0000 | 0.01 | 0.01 | 0.0000 |
| placo | tracking/panda-line-v0 | 1.00 | 0.00 | 0.00 | 0.0000 | 0.01 | 0.01 | 0.0000 |
| placo | wholebody/g1-bimanual-v0 | 1.00 | 0.00 | 0.00 | 0.0000 | 0.05 | 0.04 | 0.0000 |
| placo | wholebody/g1-conflict-v0 | 0.00 | 39.97 | 39.97 | 0.1129 | 0.07 | 0.07 | 0.0000 |
| placo | wholebody/g1-hold-posture-v0 | 1.00 | 0.00 | 0.00 | 0.0000 | 0.05 | 0.04 | 0.0000 |

## single_shot_ik

| solver | task | success | pos p95 mm | pos median mm | ori p95 rad | time p95 ms | time p50 ms | joint viol |
|---|---|---|---|---|---|---|---|---|
| pyroki | limits/panda-v0 | 1.00 | 0.00 | 0.00 | 0.0000 | 2173.90 | 2173.90 | 0.0000 |
| pyroki | reach/g1-left-arm-cold-v0 | 1.00 | 0.00 | 0.00 | 0.0004 | 5665.39 | 5665.39 | 0.0000 |
| pyroki | reach/g1-left-arm-warm-v0 | 1.00 | 0.00 | 0.00 | 0.0000 | 6177.71 | 6177.71 | 0.0000 |
| pyroki | reach/panda-cold-v0 | 1.00 | 0.00 | 0.00 | 0.0000 | 2108.73 | 2108.73 | 0.0000 |
| pyroki | reach/panda-warm-v0 | 1.00 | 0.00 | 0.00 | 0.0000 | 2110.48 | 2110.48 | 0.0000 |
| pyroki | wholebody/g1-bimanual-v0 | 1.00 | 0.00 | 0.00 | 0.0000 | 6998.27 | 6998.27 | 0.0000 |
| pyroki | wholebody/g1-conflict-v0 | 1.00 | 0.00 | 0.00 | 0.0000 | 6822.51 | 6822.51 | 0.0000 |
| pyroki | wholebody/g1-hold-posture-v0 | 1.00 | 0.00 | 0.00 | 0.0000 | 7128.63 | 7128.63 | 0.0000 |

## N/A (unsupported, not failures)

- dls / collision/g1-self-v0: solver does not declare collision support
- mink / collision/g1-self-v0: solver does not declare collision support
- pink / collision/g1-self-v0: solver does not declare collision support
- pyroki / tracking/panda-circle-v0: single-shot solver is not ranked on path tracking
- pyroki / tracking/panda-line-v0: single-shot solver is not ranked on path tracking
- pyroki / tracking/panda-figure8-v0: single-shot solver is not ranked on path tracking
- pyroki / collision/g1-self-v0: solver does not declare collision support

