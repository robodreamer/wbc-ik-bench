# wbc-ik-bench report `run-20261231T170504Z`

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
      "setup_time_s": 0.0007730849999916245,
      "jit_compile_time_s": null
    },
    "embodik": {
      "version": "0.26.0",
      "commit": null,
      "qp_solver": "embodik-native",
      "category": "qp_wbc",
      "available": true,
      "unavailable_reason": null,
      "setup_time_s": 2.060990001999926,
      "jit_compile_time_s": null
    },
    "mink": {
      "version": "1.5.0",
      "commit": null,
      "qp_solver": "daqp",
      "category": "qp_wbc",
      "available": true,
      "unavailable_reason": null,
      "setup_time_s": 0.052509439999994356,
      "jit_compile_time_s": null
    },
    "pink": {
      "version": "4.4.0",
      "commit": null,
      "qp_solver": "quadprog",
      "category": "qp_wbc",
      "available": true,
      "unavailable_reason": null,
      "setup_time_s": 0.0030956079999668873,
      "jit_compile_time_s": null
    },
    "placo": {
      "version": "0.13.0",
      "commit": null,
      "qp_solver": "qpmad",
      "category": "qp_wbc",
      "available": true,
      "unavailable_reason": null,
      "setup_time_s": 0.7810850149999169,
      "jit_compile_time_s": null
    },
    "pyroki": {
      "version": "0.0.0",
      "commit": null,
      "qp_solver": "jaxls-dense_cholesky",
      "category": "single_shot_ik",
      "available": true,
      "unavailable_reason": null,
      "setup_time_s": 0.36630770600004325,
      "jit_compile_time_s": 4.239654695000127
    }
  },
  "tolerances": {
    "position_m": 0.001,
    "orientation_rad": 0.01
  },
  "settings_column": "recommended",
  "suite": "mvp",
  "timestamp_utc": "2026-12-31T17:08:26Z",
  "bench_git_commit": "e1165dc6981fd2819e9673396bc3a5dad9edc816"
}
```

Headline metrics follow PROTOCOL.md. Appendix tables keep the rest.
Unsupported solver/task pairs are N/A and are listed separately.

## Headline

| solver | task | headline | p50 time ms | violations |
|---|---|---|---|---|
| dls | limits/panda-v0 | success 1.00 | 0.08 | 0 |
| dls | reach/g1-left-arm-cold-v0 | success 1.00 | 0.29 | 0 |
| dls | reach/g1-left-arm-warm-v0 | success 1.00 | 0.30 | 0 |
| dls | reach/panda-cold-v0 | error p95 83.45 mm | 0.08 | 0 |
| dls | reach/panda-warm-v0 | success 1.00 | 0.08 | 0 |
| dls | tracking/panda-circle-v0 | mean 3.22 mm; p95 25.15 mm; max 74.89 mm | 0.08 | 0 |
| dls | tracking/panda-figure8-v0 | mean 0.44 mm; p95 1.43 mm; max 1.47 mm | 0.08 | 0 |
| dls | tracking/panda-line-v0 | mean 1.80 mm; p95 3.19 mm; max 54.42 mm | 0.08 | 0 |
| dls | wholebody/g1-bimanual-v0 | success 1.00 | 0.22 | 0 |
| dls | wholebody/g1-conflict-v0 | success 1.00 | 0.22 | 0 |
| dls | wholebody/g1-hold-posture-v0 | success 1.00 | 0.22 | 0 |
| embodik | collision/g1-self-v0 | error p95 12.26 mm | 93.06 | 0 |
| embodik | limits/panda-v0 | error p95 102.43 mm | 0.17 | 0 |
| embodik | reach/g1-left-arm-cold-v0 | error p95 80.10 mm | 0.90 | 0 |
| embodik | reach/g1-left-arm-warm-v0 | error p95 2.85 mm | 0.89 | 0 |
| embodik | reach/panda-cold-v0 | error p95 393.26 mm | 0.47 | 0 |
| embodik | reach/panda-warm-v0 | error p95 12.07 mm | 0.18 | 0 |
| embodik | tracking/panda-circle-v0 | mean 65.00 mm; p95 84.40 mm; max 84.72 mm | 0.17 | 0 |
| embodik | tracking/panda-figure8-v0 | mean 22.23 mm; p95 62.77 mm; max 64.44 mm | 0.17 | 0 |
| embodik | tracking/panda-line-v0 | mean 34.05 mm; p95 53.32 mm; max 59.45 mm | 0.15 | 0 |
| embodik | wholebody/g1-bimanual-v0 | success 1.00 | 1.04 | 0 |
| embodik | wholebody/g1-conflict-v0 | error p95 49.34 mm | 1.61 | 0 |
| embodik | wholebody/g1-hold-posture-v0 | success 1.00 | 1.05 | 0 |
| mink | collision/g1-self-v0 | error p95 0.01 mm | 0.19 | 0 |
| mink | limits/panda-v0 | success 1.00 | 0.13 | 0 |
| mink | reach/g1-left-arm-cold-v0 | success 1.00 | 0.17 | 0 |
| mink | reach/g1-left-arm-warm-v0 | success 1.00 | 0.15 | 0 |
| mink | reach/panda-cold-v0 | error p95 38.67 mm | 0.12 | 0 |
| mink | reach/panda-warm-v0 | success 1.00 | 0.12 | 0 |
| mink | tracking/panda-circle-v0 | mean 0.82 mm; p95 0.50 mm; max 49.10 mm | 0.11 | 0 |
| mink | tracking/panda-figure8-v0 | mean 0.08 mm; p95 0.29 mm; max 0.31 mm | 0.11 | 0 |
| mink | tracking/panda-line-v0 | mean 0.38 mm; p95 0.30 mm; max 28.39 mm | 0.11 | 0 |
| mink | wholebody/g1-bimanual-v0 | success 1.00 | 0.18 | 0 |
| mink | wholebody/g1-conflict-v0 | success 1.00 | 0.19 | 0 |
| mink | wholebody/g1-hold-posture-v0 | success 1.00 | 0.18 | 0 |
| pink | collision/g1-self-v0 | error p95 0.00 mm | 0.29 | 0 |
| pink | limits/panda-v0 | success 1.00 | 0.15 | 0 |
| pink | reach/g1-left-arm-cold-v0 | success 1.00 | 0.31 | 0 |
| pink | reach/g1-left-arm-warm-v0 | success 1.00 | 0.29 | 0 |
| pink | reach/panda-cold-v0 | error p95 38.65 mm | 0.13 | 0 |
| pink | reach/panda-warm-v0 | success 1.00 | 0.14 | 1 |
| pink | tracking/panda-circle-v0 | mean 2.39 mm; p95 15.35 mm; max 71.49 mm | 0.13 | 0 |
| pink | tracking/panda-figure8-v0 | mean 0.01 mm; p95 0.03 mm; max 0.04 mm | 0.13 | 0 |
| pink | tracking/panda-line-v0 | mean 1.51 mm; p95 5.27 mm; max 51.56 mm | 0.14 | 0 |
| pink | wholebody/g1-bimanual-v0 | success 1.00 | 0.29 | 0 |
| pink | wholebody/g1-conflict-v0 | error p95 32.59 mm | 0.33 | 1 |
| pink | wholebody/g1-hold-posture-v0 | success 1.00 | 0.30 | 0 |
| placo | collision/g1-self-v0 | error p95 0.74 mm | 405.17 | 0 |
| placo | limits/panda-v0 | error p95 20.04 mm | 0.02 | 0 |
| placo | reach/g1-left-arm-cold-v0 | success 1.00 | 0.04 | 0 |
| placo | reach/g1-left-arm-warm-v0 | success 1.00 | 0.04 | 0 |
| placo | reach/panda-cold-v0 | error p95 173.52 mm | 0.04 | 0 |
| placo | reach/panda-warm-v0 | error p95 10.97 mm | 0.02 | 0 |
| placo | tracking/panda-circle-v0 | mean 19.40 mm; p95 23.56 mm; max 71.51 mm | 0.02 | 0 |
| placo | tracking/panda-figure8-v0 | mean 5.05 mm; p95 15.82 mm; max 16.69 mm | 0.02 | 0 |
| placo | tracking/panda-line-v0 | mean 11.28 mm; p95 16.69 mm; max 51.55 mm | 0.02 | 0 |
| placo | wholebody/g1-bimanual-v0 | success 1.00 | 0.06 | 0 |
| placo | wholebody/g1-conflict-v0 | error p95 62.16 mm | 0.06 | 0 |
| placo | wholebody/g1-hold-posture-v0 | success 1.00 | 0.06 | 0 |
| pyroki | collision/g1-self-v0 | error p95 619.27 mm | 4239.69 | 1 |
| pyroki | limits/panda-v0 | error p95 0.00 mm | 2185.10 | 1 |
| pyroki | reach/g1-left-arm-cold-v0 | error p95 273.28 mm | 3387.51 | 1 |
| pyroki | reach/g1-left-arm-warm-v0 | error p95 263.55 mm | 2584.35 | 1 |
| pyroki | reach/panda-cold-v0 | error p95 14.14 mm | 3522.94 | 1 |
| pyroki | reach/panda-warm-v0 | error p95 26.02 mm | 2103.05 | 1 |
| pyroki | wholebody/g1-bimanual-v0 | error p95 658.10 mm | 7985.36 | 1 |
| pyroki | wholebody/g1-conflict-v0 | error p95 645.97 mm | 8045.36 | 1 |
| pyroki | wholebody/g1-hold-posture-v0 | error p95 658.10 mm | 7587.80 | 1 |

## Appendix

## qp_wbc

| solver | task | success | pos p95 mm | pos median mm | ori p95 rad | time p95 ms | time p50 ms | joint viol |
|---|---|---|---|---|---|---|---|---|
| dls | limits/panda-v0 | 1.00 | 0.94 | 0.94 | 0.0001 | 0.10 | 0.08 | 0.0000 |
| dls | reach/g1-left-arm-cold-v0 | 1.00 | 0.39 | 0.39 | 0.0009 | 0.35 | 0.29 | 0.0000 |
| dls | reach/g1-left-arm-warm-v0 | 1.00 | 0.19 | 0.19 | 0.0000 | 0.30 | 0.30 | 0.0000 |
| dls | reach/panda-cold-v0 | 0.00 | 83.45 | 83.45 | 0.1547 | 0.10 | 0.08 | 0.0000 |
| dls | reach/panda-warm-v0 | 1.00 | 0.91 | 0.91 | 0.0002 | 0.09 | 0.08 | 0.0000 |
| dls | tracking/panda-circle-v0 | 1.00 | 0.00 | 0.00 | 0.0000 | 0.10 | 0.08 | 0.0000 |
| dls | tracking/panda-figure8-v0 | 1.00 | 0.00 | 0.00 | 0.0000 | 0.12 | 0.08 | 0.0000 |
| dls | tracking/panda-line-v0 | 1.00 | 0.00 | 0.00 | 0.0000 | 0.10 | 0.08 | 0.0000 |
| dls | wholebody/g1-bimanual-v0 | 1.00 | 0.00 | 0.00 | 0.0000 | 0.26 | 0.22 | 0.0000 |
| dls | wholebody/g1-conflict-v0 | 1.00 | 0.00 | 0.00 | 0.0000 | 0.26 | 0.22 | 0.0000 |
| dls | wholebody/g1-hold-posture-v0 | 1.00 | 0.00 | 0.00 | 0.0000 | 0.24 | 0.22 | 0.0000 |
| embodik | collision/g1-self-v0 | 0.00 | 12.26 | 12.26 | 0.0324 | 116.37 | 93.06 | 0.0000 |
| embodik | limits/panda-v0 | 0.00 | 102.43 | 102.43 | 0.2337 | 0.35 | 0.17 | 0.0000 |
| embodik | reach/g1-left-arm-cold-v0 | 0.00 | 80.10 | 80.10 | 0.4110 | 0.95 | 0.90 | 0.0000 |
| embodik | reach/g1-left-arm-warm-v0 | 0.00 | 2.85 | 2.85 | 0.0001 | 0.92 | 0.89 | 0.0000 |
| embodik | reach/panda-cold-v0 | 0.00 | 393.26 | 393.26 | 0.5219 | 0.75 | 0.47 | 0.0000 |
| embodik | reach/panda-warm-v0 | 0.00 | 12.07 | 12.07 | 0.0019 | 0.22 | 0.18 | 0.0000 |
| embodik | tracking/panda-circle-v0 | 0.00 | 33.35 | 33.35 | 0.0008 | 0.19 | 0.17 | 0.0000 |
| embodik | tracking/panda-figure8-v0 | 0.00 | 1.57 | 1.57 | 0.0001 | 0.19 | 0.17 | 0.0000 |
| embodik | tracking/panda-line-v0 | 0.00 | 34.93 | 34.93 | 0.0005 | 0.17 | 0.15 | 0.0000 |
| embodik | wholebody/g1-bimanual-v0 | 1.00 | 0.00 | 0.00 | 0.0000 | 1.07 | 1.04 | 0.0000 |
| embodik | wholebody/g1-conflict-v0 | 0.00 | 49.34 | 49.34 | 0.0009 | 1.67 | 1.61 | 0.0000 |
| embodik | wholebody/g1-hold-posture-v0 | 1.00 | 0.00 | 0.00 | 0.0000 | 1.07 | 1.05 | 0.0000 |
| mink | collision/g1-self-v0 | 0.00 | 0.01 | 0.01 | 0.0000 | 0.22 | 0.19 | 0.0000 |
| mink | limits/panda-v0 | 1.00 | 0.90 | 0.90 | 0.0002 | 0.17 | 0.13 | 0.0000 |
| mink | reach/g1-left-arm-cold-v0 | 1.00 | 0.00 | 0.00 | 0.0000 | 0.17 | 0.17 | 0.0000 |
| mink | reach/g1-left-arm-warm-v0 | 1.00 | 0.00 | 0.00 | 0.0000 | 0.15 | 0.15 | 0.0000 |
| mink | reach/panda-cold-v0 | 0.00 | 38.67 | 38.67 | 0.0105 | 0.14 | 0.12 | 0.0000 |
| mink | reach/panda-warm-v0 | 1.00 | 0.52 | 0.52 | 0.0002 | 0.13 | 0.12 | 0.0000 |
| mink | tracking/panda-circle-v0 | 1.00 | 0.50 | 0.50 | 0.0001 | 0.13 | 0.11 | 0.0000 |
| mink | tracking/panda-figure8-v0 | 1.00 | 0.01 | 0.01 | 0.0000 | 0.13 | 0.11 | 0.0000 |
| mink | tracking/panda-line-v0 | 1.00 | 0.30 | 0.30 | 0.0000 | 0.12 | 0.11 | 0.0000 |
| mink | wholebody/g1-bimanual-v0 | 1.00 | 0.00 | 0.00 | 0.0000 | 0.21 | 0.18 | 0.0000 |
| mink | wholebody/g1-conflict-v0 | 1.00 | 0.67 | 0.67 | 0.0000 | 0.23 | 0.19 | 0.0000 |
| mink | wholebody/g1-hold-posture-v0 | 1.00 | 0.00 | 0.00 | 0.0000 | 0.21 | 0.18 | 0.0000 |
| pink | collision/g1-self-v0 | 0.00 | 0.00 | 0.00 | 0.0000 | 0.44 | 0.29 | 0.0000 |
| pink | limits/panda-v0 | 1.00 | 0.05 | 0.05 | 0.0001 | 0.21 | 0.15 | 0.0000 |
| pink | reach/g1-left-arm-cold-v0 | 1.00 | 0.00 | 0.00 | 0.0000 | 0.31 | 0.31 | 0.0000 |
| pink | reach/g1-left-arm-warm-v0 | 1.00 | 0.00 | 0.00 | 0.0000 | 0.29 | 0.29 | 0.0000 |
| pink | reach/panda-cold-v0 | 0.00 | 38.65 | 38.65 | 0.0105 | 0.15 | 0.13 | 0.0000 |
| pink | reach/panda-warm-v0 | 1.00 | 0.02 | 0.02 | 0.0002 | 0.16 | 0.14 | 0.0000 |
| pink | tracking/panda-circle-v0 | 1.00 | 0.01 | 0.01 | 0.0000 | 0.15 | 0.13 | 0.0000 |
| pink | tracking/panda-figure8-v0 | 1.00 | 0.00 | 0.00 | 0.0000 | 0.28 | 0.13 | 0.0000 |
| pink | tracking/panda-line-v0 | 1.00 | 0.00 | 0.00 | 0.0000 | 0.27 | 0.14 | 0.0000 |
| pink | wholebody/g1-bimanual-v0 | 1.00 | 0.00 | 0.00 | 0.0000 | 0.34 | 0.29 | 0.0000 |
| pink | wholebody/g1-conflict-v0 | 0.00 | 32.59 | 32.59 | 0.1025 | 0.37 | 0.33 | 0.0000 |
| pink | wholebody/g1-hold-posture-v0 | 1.00 | 0.00 | 0.00 | 0.0000 | 0.34 | 0.30 | 0.0000 |
| placo | collision/g1-self-v0 | 0.00 | 0.74 | 0.74 | 0.0005 | 432.78 | 405.17 | 0.0000 |
| placo | limits/panda-v0 | 0.00 | 20.04 | 20.04 | 0.0074 | 0.02 | 0.02 | 0.0000 |
| placo | reach/g1-left-arm-cold-v0 | 1.00 | 0.00 | 0.00 | 0.0000 | 0.05 | 0.04 | 0.0000 |
| placo | reach/g1-left-arm-warm-v0 | 1.00 | 0.00 | 0.00 | 0.0000 | 0.04 | 0.04 | 0.0000 |
| placo | reach/panda-cold-v0 | 0.00 | 173.52 | 173.52 | 0.0427 | 0.06 | 0.04 | 0.0000 |
| placo | reach/panda-warm-v0 | 0.00 | 10.97 | 10.97 | 0.0018 | 0.04 | 0.02 | 0.0000 |
| placo | tracking/panda-circle-v0 | 0.00 | 23.56 | 23.56 | 0.0035 | 0.03 | 0.02 | 0.0000 |
| placo | tracking/panda-figure8-v0 | 1.00 | 0.89 | 0.89 | 0.0001 | 0.02 | 0.02 | 0.0000 |
| placo | tracking/panda-line-v0 | 0.00 | 16.69 | 16.69 | 0.0025 | 0.02 | 0.02 | 0.0000 |
| placo | wholebody/g1-bimanual-v0 | 1.00 | 0.00 | 0.00 | 0.0000 | 0.07 | 0.06 | 0.0000 |
| placo | wholebody/g1-conflict-v0 | 0.00 | 62.16 | 62.16 | 0.0037 | 0.07 | 0.06 | 0.0000 |
| placo | wholebody/g1-hold-posture-v0 | 1.00 | 0.00 | 0.00 | 0.0000 | 0.08 | 0.06 | 0.0000 |

## single_shot_ik

| solver | task | success | pos p95 mm | pos median mm | ori p95 rad | time p95 ms | time p50 ms | joint viol |
|---|---|---|---|---|---|---|---|---|
| pyroki | collision/g1-self-v0 | 0.00 | 619.27 | 619.27 | 0.8656 | 4239.69 | 4239.69 | 0.0000 |
| pyroki | limits/panda-v0 | 0.00 | 0.00 | 0.00 | 0.0000 | 2185.10 | 2185.10 | 0.0000 |
| pyroki | reach/g1-left-arm-cold-v0 | 0.00 | 273.28 | 273.28 | 0.1754 | 3387.51 | 3387.51 | 0.0000 |
| pyroki | reach/g1-left-arm-warm-v0 | 0.00 | 263.55 | 263.55 | 0.1763 | 2584.35 | 2584.35 | 0.0000 |
| pyroki | reach/panda-cold-v0 | 0.00 | 14.14 | 14.14 | 0.0436 | 3522.94 | 3522.94 | 0.0000 |
| pyroki | reach/panda-warm-v0 | 0.00 | 26.02 | 26.02 | 0.0710 | 2103.05 | 2103.05 | 0.0000 |
| pyroki | wholebody/g1-bimanual-v0 | 0.00 | 658.10 | 658.10 | 0.6258 | 7985.36 | 7985.36 | 0.0000 |
| pyroki | wholebody/g1-conflict-v0 | 0.00 | 645.97 | 645.97 | 0.6086 | 8045.36 | 8045.36 | 0.0000 |
| pyroki | wholebody/g1-hold-posture-v0 | 0.00 | 658.10 | 658.10 | 0.6258 | 7587.80 | 7587.80 | 0.0000 |

## T2 Pareto

Top-task error versus lower-task error. See `pareto/t2_pareto.json`.

## N/A (unsupported, not failures)

- dls / collision/g1-self-v0: solver does not declare collision support
- pyroki / tracking/panda-circle-v0: single-shot solver is not ranked on path tracking
- pyroki / tracking/panda-line-v0: single-shot solver is not ranked on path tracking
- pyroki / tracking/panda-figure8-v0: single-shot solver is not ranked on path tracking

