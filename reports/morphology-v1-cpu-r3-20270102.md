# wbc-ik-bench v1 report `run-20270102T182428Z`

Success is k/n with a 95% Wilson interval. Appendix problems are excluded
from k/n. One-shot PyRoki and the differential solvers are separate
leaderboards because their budgets differ: PyRoki gets one solve and no
per-step velocity check, and differential solvers get the step budget.
Mean rank is appendix-only. It is not a headline metric.

PyRoki rows in this report are machine-sensitive measurements from this
VM. They are not the P16 reference rows.

The headline is strict all-step pass: 1 mm / 0.01 rad at every logged
step. Final-step pass is a separate column. Balance success is separate
from pose. A solver that cannot express the CoM-in-support constraint
is N/A for balance. Per-step tracking error is the median and p95 of
the worst scored-frame position error.

Generator changes relative to r1 are listed in PROTOCOL.md. r2 narrowed
Panda sampling to +/-0.35 rad around home and used 0.008 m to 0.030 m
tracking paths. r3 restores full-range Panda sampling, puts limits
witnesses within 0.25 rad of a joint limit, and seeds tracking sizes
between 0.1 m and 0.3 m with duration set by the 0.5x velocity limit.
Carry appendix rejects store their waypoints. Conflict headline metrics
are continuous top-task and lower-task errors. Pass/fail is secondary.
Solvers run recommended settings; weights are not tuned per task.

## One-shot leaderboard

| solver | task | strict pass | strict 95% Wilson | final-step pass | balance | step err median mm | step err p95 mm |
|---|---|---|---|---|---|---|---|
| pyroki | bimanual/fr3-carry-v1 | 10/10 | [0.722, 1.000] | 10/10 | N/A | 0.00 | 0.00 |
| pyroki | bimanual/rizon-carry-v1 | 10/10 | [0.722, 1.000] | 10/10 | N/A | 0.00 | 0.00 |
| pyroki | reach/fr3-duo-cold-v1 | 15/20 | [0.531, 0.888] | 15/20 | N/A | 0.00 | 28.48 |
| pyroki | reach/fr3-duo-warm-v1 | 18/20 | [0.699, 0.972] | 18/20 | N/A | 0.00 | 2.21 |
| pyroki | reach/rizon-bimanual-cold-v1 | 13/20 | [0.433, 0.819] | 13/20 | N/A | 0.00 | 96.91 |
| pyroki | reach/rizon-bimanual-warm-v1 | 19/20 | [0.764, 0.991] | 19/20 | N/A | 0.00 | 0.23 |
| pyroki | reach/yam-cold-v1 | 17/20 | [0.640, 0.948] | 17/20 | N/A | 0.00 | 55.10 |
| pyroki | reach/yam-warm-v1 | 18/20 | [0.699, 0.972] | 18/20 | N/A | 0.00 | 12.60 |
| pyroki | wholebody/rby1a-cold-v1 | 19/20 | [0.764, 0.991] | 19/20 | N/A | 0.00 | 57.67 |
| pyroki | wholebody/rby1a-warm-v1 | 18/20 | [0.699, 0.972] | 18/20 | N/A | 0.00 | 171.13 |
| pyroki | wholebody/rby1m-cold-v1 | 14/20 | [0.481, 0.855] | 14/20 | N/A | 0.01 | 519.33 |
| pyroki | wholebody/rby1m-warm-v1 | 15/20 | [0.531, 0.888] | 15/20 | N/A | 0.00 | 588.71 |

### One-shot leaderboard: category totals

| solver | category | strict pass | strict 95% Wilson | balance |
|---|---|---|---|---|
| pyroki | morphology | 186/220 | [0.792, 0.887] | — |

### One-shot leaderboard: saturated cells

A saturated cell is a solver-task pair with strict pass k = n. The count is the number of saturated solver-task cells in the category.

| category | saturated cells | solver-task cells |
|---|---|---|
| morphology | 2 | 12 |

### One-shot leaderboard: appendix mean rank

Appendix-only. Mean rank averages per-task success ranks and is not used for the headline.

| solver | mean rank |
|---|---|
| pyroki | 1.00 |

## Differential leaderboard

| solver | task | strict pass | strict 95% Wilson | final-step pass | balance | step err median mm | step err p95 mm |
|---|---|---|---|---|---|---|---|
| dls | bimanual/fr3-carry-v1 | 5/10 | [0.237, 0.763] | 5/10 | N/A | 0.82 | 2.31 |
| dls | bimanual/rizon-carry-v1 | 2/10 | [0.057, 0.510] | 7/10 | N/A | 1.03 | 2.65 |
| dls | reach/fr3-duo-cold-v1 | 8/20 | [0.219, 0.613] | 8/20 | N/A | 2.26 | 879.99 |
| dls | reach/fr3-duo-warm-v1 | 14/20 | [0.481, 0.855] | 14/20 | N/A | 75.52 | 985.75 |
| dls | reach/rizon-bimanual-cold-v1 | 5/20 | [0.112, 0.469] | 5/20 | N/A | 201.05 | 1243.01 |
| dls | reach/rizon-bimanual-warm-v1 | 11/20 | [0.342, 0.742] | 11/20 | N/A | 373.37 | 1210.26 |
| dls | reach/yam-cold-v1 | 15/20 | [0.531, 0.888] | 15/20 | N/A | 1.01 | 416.39 |
| dls | reach/yam-warm-v1 | 16/20 | [0.584, 0.919] | 16/20 | N/A | 2.54 | 294.40 |
| dls | wholebody/rby1a-cold-v1 | 0/20 | [0.000, 0.161] | 0/20 | N/A | 0.00 | 1172.24 |
| dls | wholebody/rby1a-warm-v1 | 0/20 | [0.000, 0.161] | 0/20 | N/A | 0.00 | 1015.12 |
| dls | wholebody/rby1m-cold-v1 | 0/20 | [0.000, 0.161] | 0/20 | N/A | 0.00 | 1081.03 |
| dls | wholebody/rby1m-warm-v1 | 1/20 | [0.009, 0.236] | 1/20 | N/A | 0.00 | 953.26 |
| embodik | bimanual/fr3-carry-v1 | 3/10 | [0.108, 0.603] | 4/10 | N/A | 1.30 | 10.02 |
| embodik | bimanual/rizon-carry-v1 | 2/10 | [0.057, 0.510] | 4/10 | N/A | 1.87 | 13.02 |
| embodik | reach/fr3-duo-cold-v1 | 8/20 | [0.219, 0.613] | 8/20 | N/A | 436.90 | 890.63 |
| embodik | reach/fr3-duo-warm-v1 | 13/20 | [0.433, 0.819] | 13/20 | N/A | 283.28 | 956.96 |
| embodik | reach/rizon-bimanual-cold-v1 | 5/20 | [0.112, 0.469] | 5/20 | N/A | 643.83 | 1224.82 |
| embodik | reach/rizon-bimanual-warm-v1 | 10/20 | [0.299, 0.701] | 10/20 | N/A | 347.11 | 1124.99 |
| embodik | reach/yam-cold-v1 | 14/20 | [0.481, 0.855] | 14/20 | N/A | 152.55 | 402.97 |
| embodik | reach/yam-warm-v1 | 17/20 | [0.640, 0.948] | 17/20 | N/A | 14.95 | 287.56 |
| embodik | wholebody/rby1a-cold-v1 | 8/20 | [0.219, 0.613] | 8/20 | N/A | 668.98 | 1276.57 |
| embodik | wholebody/rby1a-warm-v1 | 11/20 | [0.342, 0.742] | 11/20 | N/A | 618.10 | 1425.68 |
| embodik | wholebody/rby1m-cold-v1 | 5/20 | [0.112, 0.469] | 5/20 | N/A | 685.95 | 1272.07 |
| embodik | wholebody/rby1m-warm-v1 | 7/20 | [0.181, 0.567] | 7/20 | N/A | 707.18 | 1397.68 |
| mink | bimanual/fr3-carry-v1 | 10/10 | [0.722, 1.000] | 10/10 | N/A | 0.15 | 0.60 |
| mink | bimanual/rizon-carry-v1 | 10/10 | [0.722, 1.000] | 10/10 | N/A | 0.21 | 0.50 |
| mink | reach/fr3-duo-cold-v1 | 5/20 | [0.112, 0.469] | 5/20 | N/A | 25.77 | 922.24 |
| mink | reach/fr3-duo-warm-v1 | 4/20 | [0.081, 0.416] | 4/20 | N/A | 4.00 | 875.71 |
| mink | reach/rizon-bimanual-cold-v1 | 8/20 | [0.219, 0.613] | 8/20 | N/A | 247.32 | 1183.92 |
| mink | reach/rizon-bimanual-warm-v1 | 8/20 | [0.219, 0.613] | 8/20 | N/A | 90.62 | 1129.80 |
| mink | reach/yam-cold-v1 | 2/20 | [0.028, 0.301] | 2/20 | N/A | 5.36 | 334.41 |
| mink | reach/yam-warm-v1 | 5/20 | [0.112, 0.469] | 5/20 | N/A | 3.48 | 358.62 |
| mink | wholebody/rby1a-cold-v1 | 0/20 | [0.000, 0.161] | 0/20 | N/A | 1179.23 | 2071.54 |
| mink | wholebody/rby1a-warm-v1 | 0/20 | [0.000, 0.161] | 0/20 | N/A | 1247.59 | 1925.94 |
| mink | wholebody/rby1m-cold-v1 | 0/20 | [0.000, 0.161] | 0/20 | N/A | 1239.70 | 1991.89 |
| mink | wholebody/rby1m-warm-v1 | 0/20 | [0.000, 0.161] | 0/20 | N/A | 1175.89 | 1808.85 |
| pink | bimanual/fr3-carry-v1 | 10/10 | [0.722, 1.000] | 10/10 | N/A | 0.01 | 0.01 |
| pink | bimanual/rizon-carry-v1 | 10/10 | [0.722, 1.000] | 10/10 | N/A | 0.01 | 0.03 |
| pink | reach/fr3-duo-cold-v1 | 18/20 | [0.699, 0.972] | 18/20 | N/A | 254.64 | 996.80 |
| pink | reach/fr3-duo-warm-v1 | 18/20 | [0.699, 0.972] | 18/20 | N/A | 211.49 | 1033.45 |
| pink | reach/rizon-bimanual-cold-v1 | 14/20 | [0.481, 0.855] | 14/20 | N/A | 415.95 | 1214.54 |
| pink | reach/rizon-bimanual-warm-v1 | 17/20 | [0.640, 0.948] | 17/20 | N/A | 330.03 | 1196.55 |
| pink | reach/yam-cold-v1 | 16/20 | [0.584, 0.919] | 16/20 | N/A | 227.03 | 484.99 |
| pink | reach/yam-warm-v1 | 18/20 | [0.699, 0.972] | 18/20 | N/A | 14.89 | 362.79 |
| pink | wholebody/rby1a-cold-v1 | 20/20 | [0.839, 1.000] | 20/20 | N/A | 373.67 | 1206.37 |
| pink | wholebody/rby1a-warm-v1 | 19/20 | [0.764, 0.991] | 19/20 | N/A | 303.09 | 1181.13 |
| pink | wholebody/rby1m-cold-v1 | 14/20 | [0.481, 0.855] | 14/20 | N/A | 295.06 | 1239.55 |
| pink | wholebody/rby1m-warm-v1 | 18/20 | [0.699, 0.972] | 18/20 | N/A | 272.91 | 1267.12 |
| placo | bimanual/fr3-carry-v1 | 10/10 | [0.722, 1.000] | 10/10 | N/A | 0.01 | 0.01 |
| placo | bimanual/rizon-carry-v1 | 10/10 | [0.722, 1.000] | 10/10 | N/A | 0.01 | 0.03 |
| placo | reach/fr3-duo-cold-v1 | 18/20 | [0.699, 0.972] | 18/20 | N/A | 249.23 | 983.21 |
| placo | reach/fr3-duo-warm-v1 | 18/20 | [0.699, 0.972] | 18/20 | N/A | 215.39 | 1032.60 |
| placo | reach/rizon-bimanual-cold-v1 | 14/20 | [0.481, 0.855] | 14/20 | N/A | 408.37 | 1208.69 |
| placo | reach/rizon-bimanual-warm-v1 | 17/20 | [0.640, 0.948] | 17/20 | N/A | 332.20 | 1188.26 |
| placo | reach/yam-cold-v1 | 16/20 | [0.584, 0.919] | 16/20 | N/A | 226.05 | 484.99 |
| placo | reach/yam-warm-v1 | 18/20 | [0.699, 0.972] | 18/20 | N/A | 14.89 | 367.86 |
| placo | wholebody/rby1a-cold-v1 | 20/20 | [0.839, 1.000] | 20/20 | N/A | 370.87 | 1212.80 |
| placo | wholebody/rby1a-warm-v1 | 18/20 | [0.699, 0.972] | 18/20 | N/A | 310.83 | 1169.70 |
| placo | wholebody/rby1m-cold-v1 | 14/20 | [0.481, 0.855] | 14/20 | N/A | 292.44 | 1232.54 |
| placo | wholebody/rby1m-warm-v1 | 17/20 | [0.640, 0.948] | 17/20 | N/A | 268.09 | 1258.22 |

### Differential leaderboard: category totals

| solver | category | strict pass | strict 95% Wilson | balance |
|---|---|---|---|---|
| dls | morphology | 77/220 | [0.290, 0.415] | — |
| embodik | morphology | 103/220 | [0.403, 0.534] | — |
| mink | morphology | 52/220 | [0.185, 0.297] | — |
| pink | morphology | 192/220 | [0.822, 0.910] | — |
| placo | morphology | 190/220 | [0.812, 0.903] | — |

### Differential leaderboard: saturated cells

A saturated cell is a solver-task pair with strict pass k = n. The count is the number of saturated solver-task cells in the category.

| category | saturated cells | solver-task cells |
|---|---|---|
| morphology | 8 | 60 |

### Differential leaderboard: appendix mean rank

Appendix-only. Mean rank averages per-task success ranks and is not used for the headline.

| solver | mean rank |
|---|---|
| dls | 3.67 |
| embodik | 3.83 |
| mink | 4.17 |
| pink | 1.17 |
| placo | 2.17 |

## Appendix problems

| solver | task | appendix success |
|---|---|---|
| dls | bimanual/fr3-carry-v1 | 0/3 |
| dls | bimanual/rizon-carry-v1 | 0/3 |
| embodik | bimanual/fr3-carry-v1 | 0/3 |
| embodik | bimanual/rizon-carry-v1 | 0/3 |
| mink | bimanual/fr3-carry-v1 | 0/3 |
| mink | bimanual/rizon-carry-v1 | 0/3 |
| pink | bimanual/fr3-carry-v1 | 2/3 |
| pink | bimanual/rizon-carry-v1 | 0/3 |
| placo | bimanual/fr3-carry-v1 | 2/3 |
| placo | bimanual/rizon-carry-v1 | 0/3 |
| pyroki | bimanual/fr3-carry-v1 | 1/3 |
| pyroki | bimanual/rizon-carry-v1 | 1/3 |

