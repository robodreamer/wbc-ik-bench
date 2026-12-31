# wbc-ik-bench report `run-20261231T221851Z`

Round 3 labeled CPU run. Scored commit `5b9bc66fbe530da814c125cbf7952b15d40bcea7`. Full `mvp` suite, every problem, recommended settings, one repeat. Earlier result directories were not overwritten.

Every adapter output is clipped to the URDF joint limits before scoring. The judge tolerance stays `1e-9` for every solver. `reach/panda-cold-v0` is labeled basin only when the row misses success; best-achievable configurations exist in the problem file. The PlaCo collision row uses PlaCo's native collision geometry and is not comparable to the judge spheres. PyRoki warm solves reuse one analyzed problem per task shape.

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
      "setup_time_s": 0.0005441250004878384,
      "jit_compile_time_s": null
    },
    "embodik": {
      "version": "0.26.0",
      "commit": null,
      "qp_solver": "embodik-native",
      "category": "qp_wbc",
      "available": true,
      "unavailable_reason": null,
      "setup_time_s": 2.0000168380001924,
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
      "setup_time_s": 0.02038213400010136,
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
      "setup_time_s": 0.0006232140003703535,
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
      "setup_time_s": 0.740664998000284,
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
      "setup_time_s": 0.2785160690000339,
      "jit_compile_time_s": 17.066716675999487,
      "resolved_settings": {
        "pos_weight": 50.0,
        "ori_weight": 10.0,
        "rest_weight": 0.0,
        "posture_source": "no rest cost in the recommended PyRoki IK row",
        "floating_base": false
      },
      "jit_compile_time_by_task_s": {
        "reach/panda-cold-v0": 3.2511931639992326,
        "reach/panda-warm-v0": 0.0,
        "reach/g1-left-arm-cold-v0": 6.850914413000282,
        "reach/g1-left-arm-warm-v0": 0.0,
        "wholebody/g1-bimanual-v0": 6.964609098999972,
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
  "timestamp_utc": "2026-12-31T22:21:17Z",
  "bench_git_commit": "5b9bc66fbe530da814c125cbf7952b15d40bcea7"
}
```

Headline metrics follow PROTOCOL.md. Appendix tables keep the rest.
Unsupported solver/task pairs are N/A and are listed separately.

## Headline

| solver | task | headline | p50 time ms | violating steps | max viol |
|---|---|---|---|---|---|
| dls | limits/panda-v0 | limits; dist-to-best p95 168.10 mm; final err p95 1450.22 mm | 0.06 | 0 | 4.885e-15 |
| dls | reach/g1-left-arm-cold-v0 | success 1.00 | 0.16 | 0 | 7.105e-15 |
| dls | reach/g1-left-arm-warm-v0 | success 1.00 | 0.16 | 0 | 0 |
| dls | reach/panda-cold-v0 | basin; dist-to-best p95 75.20 mm; final err p95 75.20 mm | 0.06 | 0 | 1.599e-14 |
| dls | reach/panda-warm-v0 | success 0.67 | 0.06 | 0 | 4.885e-15 |
| dls | tracking/panda-circle-v0 | mean 3.22 mm; p95 25.15 mm; max 74.89 mm | 0.06 | 0 | 8.882e-16 |
| dls | tracking/panda-figure8-v0 | mean 0.44 mm; p95 1.43 mm; max 1.47 mm | 0.06 | 0 | 0 |
| dls | tracking/panda-line-v0 | mean 1.80 mm; p95 3.19 mm; max 54.42 mm | 0.06 | 0 | 8.882e-16 |
| dls | wholebody/g1-bimanual-v0 | success 1.00 | 0.17 | 0 | 0 |
| dls | wholebody/g1-conflict-v0 | success 1.00 | 0.17 | 0 | 7.105e-15 |
| dls | wholebody/g1-hold-posture-v0 | success 1.00 | 0.17 | 0 | 0 |
| embodik | collision/g1-self-v0 | success 1.00 | 71.82 | 0 | 0 |
| embodik | limits/panda-v0 | limits; dist-to-best p95 163.39 mm; final err p95 1445.51 mm | 0.17 | 0 | 4.885e-15 |
| embodik | reach/g1-left-arm-cold-v0 | success 1.00 | 0.94 | 0 | 0 |
| embodik | reach/g1-left-arm-warm-v0 | success 1.00 | 0.88 | 0 | 0 |
| embodik | reach/panda-cold-v0 | basin; dist-to-best p95 631.50 mm; final err p95 631.50 mm | 0.42 | 0 | 1.599e-14 |
| embodik | reach/panda-warm-v0 | success 0.67 | 0.19 | 0 | 0 |
| embodik | tracking/panda-circle-v0 | mean 2.94 mm; p95 20.52 mm; max 74.37 mm | 0.18 | 0 | 0 |
| embodik | tracking/panda-figure8-v0 | mean 0.18 mm; p95 0.71 mm; max 0.75 mm | 0.16 | 0 | 0 |
| embodik | tracking/panda-line-v0 | mean 1.70 mm; p95 2.63 mm; max 54.34 mm | 0.15 | 0 | 0 |
| embodik | wholebody/g1-bimanual-v0 | success 1.00 | 1.05 | 0 | 0 |
| embodik | wholebody/g1-conflict-v0 | error p95 13.92 mm | 1.71 | 0 | 0 |
| embodik | wholebody/g1-hold-posture-v0 | success 1.00 | 1.05 | 0 | 0 |
| mink | limits/panda-v0 | limits; dist-to-best p95 168.24 mm; final err p95 1450.36 mm | 0.12 | 0 | 3.895e-10 |
| mink | reach/g1-left-arm-cold-v0 | success 1.00 | 0.16 | 0 | 0 |
| mink | reach/g1-left-arm-warm-v0 | success 1.00 | 0.15 | 0 | 0 |
| mink | reach/panda-cold-v0 | basin; dist-to-best p95 35.08 mm; final err p95 35.08 mm | 0.12 | 0 | 1.741e-10 |
| mink | reach/panda-warm-v0 | success 0.67 | 0.11 | 0 | 3.819e-14 |
| mink | tracking/panda-circle-v0 | mean 2.70 mm; p95 15.35 mm; max 71.49 mm | 0.11 | 0 | 2.22e-15 |
| mink | tracking/panda-figure8-v0 | mean 0.08 mm; p95 0.29 mm; max 0.31 mm | 0.11 | 0 | 0 |
| mink | tracking/panda-line-v0 | mean 1.67 mm; p95 5.27 mm; max 51.56 mm | 0.11 | 0 | 4.441e-15 |
| mink | wholebody/g1-bimanual-v0 | success 1.00 | 0.18 | 0 | 0 |
| mink | wholebody/g1-conflict-v0 | success 1.00 | 0.19 | 0 | 6.395e-14 |
| mink | wholebody/g1-hold-posture-v0 | success 1.00 | 0.19 | 0 | 0 |
| pink | limits/panda-v0 | limits; dist-to-best p95 167.61 mm; final err p95 1449.73 mm | 0.11 | 0 | 6.839e-12 |
| pink | reach/g1-left-arm-cold-v0 | success 1.00 | 0.25 | 0 | 0 |
| pink | reach/g1-left-arm-warm-v0 | success 1.00 | 0.24 | 0 | 0 |
| pink | reach/panda-cold-v0 | basin; dist-to-best p95 34.95 mm; final err p95 34.95 mm | 0.12 | 0 | 1.993e-11 |
| pink | reach/panda-warm-v0 | success 0.67 | 0.11 | 0 | 8.26e-14 |
| pink | tracking/panda-circle-v0 | mean 2.39 mm; p95 15.35 mm; max 71.49 mm | 0.11 | 0 | 1.332e-15 |
| pink | tracking/panda-figure8-v0 | mean 0.01 mm; p95 0.03 mm; max 0.04 mm | 0.11 | 0 | 0 |
| pink | tracking/panda-line-v0 | mean 1.51 mm; p95 5.27 mm; max 51.56 mm | 0.11 | 0 | 1.332e-15 |
| pink | wholebody/g1-bimanual-v0 | success 1.00 | 0.27 | 0 | 0 |
| pink | wholebody/g1-conflict-v0 | error p95 32.59 mm | 0.30 | 0 | 3.446e-13 |
| pink | wholebody/g1-hold-posture-v0 | success 1.00 | 0.27 | 0 | 0 |
| placo | collision/g1-self-v0 | error p95 19.79 mm; solver-native collision geometry, not comparable | 312.35 | 250 | 0.1483 |
| placo | limits/panda-v0 | limits; dist-to-best p95 164.18 mm; final err p95 1446.30 mm | 0.01 | 22 | 8.948e-09 |
| placo | reach/g1-left-arm-cold-v0 | success 1.00 | 0.03 | 0 | 0 |
| placo | reach/g1-left-arm-warm-v0 | success 1.00 | 0.08 | 0 | 0 |
| placo | reach/panda-cold-v0 | basin; dist-to-best p95 34.95 mm; final err p95 34.95 mm | 0.01 | 39 | 7.001e-09 |
| placo | reach/panda-warm-v0 | success 0.67 | 0.01 | 0 | 1.137e-12 |
| placo | tracking/panda-circle-v0 | mean 2.38 mm; p95 15.31 mm; max 71.51 mm | 0.01 | 0 | 1.332e-15 |
| placo | tracking/panda-figure8-v0 | mean 0.01 mm; p95 0.03 mm; max 0.04 mm | 0.01 | 0 | 0 |
| placo | tracking/panda-line-v0 | mean 1.51 mm; p95 5.24 mm; max 51.54 mm | 0.01 | 0 | 1.332e-15 |
| placo | wholebody/g1-bimanual-v0 | success 1.00 | 0.04 | 0 | 0 |
| placo | wholebody/g1-conflict-v0 | error p95 39.97 mm | 0.07 | 0 | 7.141e-13 |
| placo | wholebody/g1-hold-posture-v0 | success 1.00 | 0.04 | 0 | 0 |
| pyroki | limits/panda-v0 | limits; dist-to-best p95 89.79 mm; final err p95 1371.91 mm | 2.70 | 0 | 0 |
| pyroki | reach/g1-left-arm-cold-v0 | success 1.00; G1 floating base optimized from q0 | 6.24 | 0 | 0 |
| pyroki | reach/g1-left-arm-warm-v0 | success 1.00; G1 floating base optimized from q0 | 5.43 | 0 | 0 |
| pyroki | reach/panda-cold-v0 | success 1.00; best-achievable configs exist; dist-to-best p95 0.00 mm | 3.33 | 0 | 0 |
| pyroki | reach/panda-warm-v0 | success 0.67 | 2.54 | 0 | 0 |
| pyroki | wholebody/g1-bimanual-v0 | success 1.00; G1 floating base optimized from q0 | 10.34 | 0 | 0 |
| pyroki | wholebody/g1-conflict-v0 | success 1.00; G1 floating base optimized from q0 | 13.37 | 0 | 0 |
| pyroki | wholebody/g1-hold-posture-v0 | success 1.00; G1 floating base optimized from q0 | 9.84 | 0 | 0 |

## Appendix

## qp_wbc

| solver | task | success | pos p95 mm | pos median mm | ori p95 rad | time p95 ms | time p50 ms | joint viol |
|---|---|---|---|---|---|---|---|---|
| dls | limits/panda-v0 | 0.75 | 1450.22 | 0.65 | 0.1539 | 0.07 | 0.06 | 0.0000 |
| dls | reach/g1-left-arm-cold-v0 | 1.00 | 0.46 | 0.39 | 0.0008 | 0.18 | 0.16 | 0.0000 |
| dls | reach/g1-left-arm-warm-v0 | 1.00 | 0.19 | 0.19 | 0.0000 | 0.16 | 0.16 | 0.0000 |
| dls | reach/panda-cold-v0 | 0.67 | 75.20 | 0.97 | 0.1402 | 0.07 | 0.06 | 0.0000 |
| dls | reach/panda-warm-v0 | 0.67 | 12.36 | 0.91 | 0.0132 | 0.07 | 0.06 | 0.0000 |
| dls | tracking/panda-circle-v0 | 1.00 | 0.00 | 0.00 | 0.0000 | 0.07 | 0.06 | 0.0000 |
| dls | tracking/panda-figure8-v0 | 1.00 | 0.00 | 0.00 | 0.0000 | 0.07 | 0.06 | 0.0000 |
| dls | tracking/panda-line-v0 | 1.00 | 0.00 | 0.00 | 0.0000 | 0.07 | 0.06 | 0.0000 |
| dls | wholebody/g1-bimanual-v0 | 1.00 | 0.00 | 0.00 | 0.0000 | 0.18 | 0.17 | 0.0000 |
| dls | wholebody/g1-conflict-v0 | 1.00 | 0.00 | 0.00 | 0.0000 | 0.18 | 0.17 | 0.0000 |
| dls | wholebody/g1-hold-posture-v0 | 1.00 | 0.00 | 0.00 | 0.0000 | 0.18 | 0.17 | 0.0000 |
| embodik | collision/g1-self-v0 | 1.00 | 0.03 | 0.03 | 0.0001 | 91.22 | 71.82 | 0.0000 |
| embodik | limits/panda-v0 | 0.50 | 1445.51 | 0.82 | 0.1760 | 0.19 | 0.17 | 0.0000 |
| embodik | reach/g1-left-arm-cold-v0 | 1.00 | 0.74 | 0.51 | 0.0006 | 1.08 | 0.94 | 0.0000 |
| embodik | reach/g1-left-arm-warm-v0 | 1.00 | 0.03 | 0.03 | 0.0000 | 0.90 | 0.88 | 0.0000 |
| embodik | reach/panda-cold-v0 | 0.00 | 631.50 | 409.09 | 0.4965 | 0.74 | 0.42 | 0.0000 |
| embodik | reach/panda-warm-v0 | 0.67 | 15.68 | 1.00 | 0.0019 | 0.22 | 0.19 | 0.0000 |
| embodik | tracking/panda-circle-v0 | 1.00 | 0.00 | 0.00 | 0.0000 | 0.21 | 0.18 | 0.0000 |
| embodik | tracking/panda-figure8-v0 | 1.00 | 0.00 | 0.00 | 0.0000 | 0.19 | 0.16 | 0.0000 |
| embodik | tracking/panda-line-v0 | 1.00 | 0.00 | 0.00 | 0.0000 | 0.18 | 0.15 | 0.0000 |
| embodik | wholebody/g1-bimanual-v0 | 1.00 | 0.00 | 0.00 | 0.0000 | 1.08 | 1.05 | 0.0000 |
| embodik | wholebody/g1-conflict-v0 | 0.00 | 13.92 | 13.92 | 0.0021 | 1.91 | 1.71 | 0.0000 |
| embodik | wholebody/g1-hold-posture-v0 | 1.00 | 0.00 | 0.00 | 0.0000 | 1.49 | 1.05 | 0.0000 |
| mink | limits/panda-v0 | 0.75 | 1450.36 | 0.95 | 0.1358 | 0.13 | 0.12 | 0.0000 |
| mink | reach/g1-left-arm-cold-v0 | 1.00 | 0.00 | 0.00 | 0.0000 | 0.17 | 0.16 | 0.0000 |
| mink | reach/g1-left-arm-warm-v0 | 1.00 | 0.00 | 0.00 | 0.0000 | 0.16 | 0.15 | 0.0000 |
| mink | reach/panda-cold-v0 | 0.00 | 35.08 | 2.75 | 0.0095 | 0.13 | 0.12 | 0.0000 |
| mink | reach/panda-warm-v0 | 0.67 | 13.08 | 0.64 | 0.0015 | 0.13 | 0.11 | 0.0000 |
| mink | tracking/panda-circle-v0 | 1.00 | 0.50 | 0.50 | 0.0001 | 0.13 | 0.11 | 0.0000 |
| mink | tracking/panda-figure8-v0 | 1.00 | 0.01 | 0.01 | 0.0000 | 0.13 | 0.11 | 0.0000 |
| mink | tracking/panda-line-v0 | 1.00 | 0.30 | 0.30 | 0.0000 | 0.13 | 0.11 | 0.0000 |
| mink | wholebody/g1-bimanual-v0 | 1.00 | 0.00 | 0.00 | 0.0000 | 0.20 | 0.18 | 0.0000 |
| mink | wholebody/g1-conflict-v0 | 1.00 | 0.62 | 0.62 | 0.0000 | 0.21 | 0.19 | 0.0000 |
| mink | wholebody/g1-hold-posture-v0 | 1.00 | 0.00 | 0.00 | 0.0000 | 0.21 | 0.19 | 0.0000 |
| pink | limits/panda-v0 | 0.75 | 1449.73 | 0.14 | 0.1399 | 0.13 | 0.11 | 0.0000 |
| pink | reach/g1-left-arm-cold-v0 | 1.00 | 0.00 | 0.00 | 0.0000 | 0.28 | 0.25 | 0.0000 |
| pink | reach/g1-left-arm-warm-v0 | 1.00 | 0.00 | 0.00 | 0.0000 | 0.24 | 0.24 | 0.0000 |
| pink | reach/panda-cold-v0 | 0.33 | 34.95 | 1.61 | 0.0095 | 0.13 | 0.12 | 0.0000 |
| pink | reach/panda-warm-v0 | 0.67 | 12.29 | 0.60 | 0.0015 | 0.13 | 0.11 | 0.0000 |
| pink | tracking/panda-circle-v0 | 1.00 | 0.01 | 0.01 | 0.0000 | 0.13 | 0.11 | 0.0000 |
| pink | tracking/panda-figure8-v0 | 1.00 | 0.00 | 0.00 | 0.0000 | 0.13 | 0.11 | 0.0000 |
| pink | tracking/panda-line-v0 | 1.00 | 0.00 | 0.00 | 0.0000 | 0.12 | 0.11 | 0.0000 |
| pink | wholebody/g1-bimanual-v0 | 1.00 | 0.00 | 0.00 | 0.0000 | 0.29 | 0.27 | 0.0000 |
| pink | wholebody/g1-conflict-v0 | 0.00 | 32.59 | 32.59 | 0.1025 | 0.33 | 0.30 | 0.0000 |
| pink | wholebody/g1-hold-posture-v0 | 1.00 | 0.00 | 0.00 | 0.0000 | 0.29 | 0.27 | 0.0000 |
| placo | collision/g1-self-v0 | 0.00 | 19.79 | 19.79 | 0.1259 | 323.16 | 312.35 | 0.0000 |
| placo | limits/panda-v0 | 0.75 | 1446.30 | 0.16 | 0.1691 | 0.01 | 0.01 | 0.0000 |
| placo | reach/g1-left-arm-cold-v0 | 1.00 | 0.05 | 0.02 | 0.0000 | 0.08 | 0.03 | 0.0000 |
| placo | reach/g1-left-arm-warm-v0 | 1.00 | 0.00 | 0.00 | 0.0000 | 0.08 | 0.08 | 0.0000 |
| placo | reach/panda-cold-v0 | 0.33 | 34.95 | 1.62 | 0.0095 | 0.01 | 0.01 | 0.0000 |
| placo | reach/panda-warm-v0 | 0.67 | 12.29 | 0.60 | 0.0015 | 0.01 | 0.01 | 0.0000 |
| placo | tracking/panda-circle-v0 | 1.00 | 0.01 | 0.01 | 0.0000 | 0.01 | 0.01 | 0.0000 |
| placo | tracking/panda-figure8-v0 | 1.00 | 0.00 | 0.00 | 0.0000 | 0.01 | 0.01 | 0.0000 |
| placo | tracking/panda-line-v0 | 1.00 | 0.00 | 0.00 | 0.0000 | 0.01 | 0.01 | 0.0000 |
| placo | wholebody/g1-bimanual-v0 | 1.00 | 0.00 | 0.00 | 0.0000 | 0.05 | 0.04 | 0.0000 |
| placo | wholebody/g1-conflict-v0 | 0.00 | 39.97 | 39.97 | 0.1129 | 0.08 | 0.07 | 0.0000 |
| placo | wholebody/g1-hold-posture-v0 | 1.00 | 0.00 | 0.00 | 0.0000 | 0.05 | 0.04 | 0.0000 |

## single_shot_ik

| solver | task | success | pos p95 mm | pos median mm | ori p95 rad | time p95 ms | time p50 ms | joint viol |
|---|---|---|---|---|---|---|---|---|
| pyroki | limits/panda-v0 | 0.75 | 1371.91 | 0.00 | 0.7227 | 1970.48 | 2.70 | 0.0000 |
| pyroki | reach/g1-left-arm-cold-v0 | 1.00 | 0.00 | 0.00 | 0.0004 | 6.63 | 6.24 | 0.0000 |
| pyroki | reach/g1-left-arm-warm-v0 | 1.00 | 0.00 | 0.00 | 0.0000 | 5.46 | 5.43 | 0.0000 |
| pyroki | reach/panda-cold-v0 | 1.00 | 0.00 | 0.00 | 0.0000 | 5.09 | 3.33 | 0.0000 |
| pyroki | reach/panda-warm-v0 | 0.67 | 9.28 | 0.00 | 0.0273 | 2.79 | 2.54 | 0.0000 |
| pyroki | wholebody/g1-bimanual-v0 | 1.00 | 0.00 | 0.00 | 0.0000 | 10.34 | 10.34 | 0.0000 |
| pyroki | wholebody/g1-conflict-v0 | 1.00 | 0.00 | 0.00 | 0.0000 | 13.37 | 13.37 | 0.0000 |
| pyroki | wholebody/g1-hold-posture-v0 | 1.00 | 0.00 | 0.00 | 0.0000 | 9.84 | 9.84 | 0.0000 |

## N/A (unsupported, not failures)

- dls / collision/g1-self-v0: solver does not declare collision support
- mink / collision/g1-self-v0: solver does not declare collision support
- pink / collision/g1-self-v0: solver does not declare collision support
- pyroki / tracking/panda-circle-v0: single-shot solver is not ranked on path tracking
- pyroki / tracking/panda-line-v0: single-shot solver is not ranked on path tracking
- pyroki / tracking/panda-figure8-v0: single-shot solver is not ranked on path tracking
- pyroki / collision/g1-self-v0: solver does not declare collision support

