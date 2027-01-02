# wbc-ik-bench v1 report `run-20270102T015231Z`

Success is k/n with a 95% Wilson interval. Appendix problems are excluded
from k/n. One-shot PyRoki and the differential solvers are separate
leaderboards because their budgets differ: PyRoki gets one solve and no
per-step velocity check, and differential solvers get the step budget.
Mean rank is appendix-only. It is not a headline metric.

## One-shot leaderboard

| solver | task | success | 95% Wilson |
|---|---|---|---|
| pyroki | bimanual/fr3-carry-v1 | 10/10 | [0.722, 1.000] |
| pyroki | bimanual/rizon-carry-v1 | 10/10 | [0.722, 1.000] |
| pyroki | reach/fr3-duo-cold-v1 | 15/20 | [0.531, 0.888] |
| pyroki | reach/fr3-duo-warm-v1 | 18/20 | [0.699, 0.972] |
| pyroki | reach/rizon-bimanual-cold-v1 | 13/20 | [0.433, 0.819] |
| pyroki | reach/rizon-bimanual-warm-v1 | 19/20 | [0.764, 0.991] |
| pyroki | reach/yam-cold-v1 | 17/20 | [0.640, 0.948] |
| pyroki | reach/yam-warm-v1 | 18/20 | [0.699, 0.972] |
| pyroki | wholebody/rby1a-cold-v1 | 18/20 | [0.699, 0.972] |
| pyroki | wholebody/rby1a-warm-v1 | 17/20 | [0.640, 0.948] |
| pyroki | wholebody/rby1m-cold-v1 | 12/20 | [0.387, 0.781] |
| pyroki | wholebody/rby1m-warm-v1 | 15/20 | [0.531, 0.888] |

### One-shot leaderboard: category totals

| solver | category | success | 95% Wilson |
|---|---|---|---|
| pyroki | morphology | 182/220 | [0.772, 0.871] |

### One-shot leaderboard: appendix mean rank

Appendix-only. Mean rank averages per-task success ranks and is not used for the headline.

| solver | mean rank |
|---|---|
| pyroki | 1.00 |

## Differential leaderboard

| solver | task | success | 95% Wilson |
|---|---|---|---|
| dls | bimanual/fr3-carry-v1 | 4/10 | [0.168, 0.687] |
| dls | bimanual/rizon-carry-v1 | 2/10 | [0.057, 0.510] |
| dls | reach/fr3-duo-cold-v1 | 8/20 | [0.219, 0.613] |
| dls | reach/fr3-duo-warm-v1 | 14/20 | [0.481, 0.855] |
| dls | reach/rizon-bimanual-cold-v1 | 5/20 | [0.112, 0.469] |
| dls | reach/rizon-bimanual-warm-v1 | 11/20 | [0.342, 0.742] |
| dls | reach/yam-cold-v1 | 15/20 | [0.531, 0.888] |
| dls | reach/yam-warm-v1 | 16/20 | [0.584, 0.919] |
| dls | wholebody/rby1a-cold-v1 | 0/20 | [0.000, 0.161] |
| dls | wholebody/rby1a-warm-v1 | 0/20 | [0.000, 0.161] |
| dls | wholebody/rby1m-cold-v1 | 0/20 | [0.000, 0.161] |
| dls | wholebody/rby1m-warm-v1 | 1/20 | [0.009, 0.236] |
| embodik | bimanual/fr3-carry-v1 | 2/10 | [0.057, 0.510] |
| embodik | bimanual/rizon-carry-v1 | 2/10 | [0.057, 0.510] |
| embodik | reach/fr3-duo-cold-v1 | 8/20 | [0.219, 0.613] |
| embodik | reach/fr3-duo-warm-v1 | 13/20 | [0.433, 0.819] |
| embodik | reach/rizon-bimanual-cold-v1 | 5/20 | [0.112, 0.469] |
| embodik | reach/rizon-bimanual-warm-v1 | 10/20 | [0.299, 0.701] |
| embodik | reach/yam-cold-v1 | 14/20 | [0.481, 0.855] |
| embodik | reach/yam-warm-v1 | 17/20 | [0.640, 0.948] |
| embodik | wholebody/rby1a-cold-v1 | 8/20 | [0.219, 0.613] |
| embodik | wholebody/rby1a-warm-v1 | 11/20 | [0.342, 0.742] |
| embodik | wholebody/rby1m-cold-v1 | 5/20 | [0.112, 0.469] |
| embodik | wholebody/rby1m-warm-v1 | 7/20 | [0.181, 0.567] |
| mink | bimanual/fr3-carry-v1 | 8/10 | [0.490, 0.943] |
| mink | bimanual/rizon-carry-v1 | 7/10 | [0.397, 0.892] |
| mink | reach/fr3-duo-cold-v1 | 5/20 | [0.112, 0.469] |
| mink | reach/fr3-duo-warm-v1 | 4/20 | [0.081, 0.416] |
| mink | reach/rizon-bimanual-cold-v1 | 8/20 | [0.219, 0.613] |
| mink | reach/rizon-bimanual-warm-v1 | 8/20 | [0.219, 0.613] |
| mink | reach/yam-cold-v1 | 2/20 | [0.028, 0.301] |
| mink | reach/yam-warm-v1 | 5/20 | [0.112, 0.469] |
| mink | wholebody/rby1a-cold-v1 | 0/20 | [0.000, 0.161] |
| mink | wholebody/rby1a-warm-v1 | 0/20 | [0.000, 0.161] |
| mink | wholebody/rby1m-cold-v1 | 0/20 | [0.000, 0.161] |
| mink | wholebody/rby1m-warm-v1 | 0/20 | [0.000, 0.161] |
| pink | bimanual/fr3-carry-v1 | 10/10 | [0.722, 1.000] |
| pink | bimanual/rizon-carry-v1 | 9/10 | [0.596, 0.982] |
| pink | reach/fr3-duo-cold-v1 | 18/20 | [0.699, 0.972] |
| pink | reach/fr3-duo-warm-v1 | 18/20 | [0.699, 0.972] |
| pink | reach/rizon-bimanual-cold-v1 | 14/20 | [0.481, 0.855] |
| pink | reach/rizon-bimanual-warm-v1 | 17/20 | [0.640, 0.948] |
| pink | reach/yam-cold-v1 | 16/20 | [0.584, 0.919] |
| pink | reach/yam-warm-v1 | 18/20 | [0.699, 0.972] |
| pink | wholebody/rby1a-cold-v1 | 20/20 | [0.839, 1.000] |
| pink | wholebody/rby1a-warm-v1 | 19/20 | [0.764, 0.991] |
| pink | wholebody/rby1m-cold-v1 | 14/20 | [0.481, 0.855] |
| pink | wholebody/rby1m-warm-v1 | 18/20 | [0.699, 0.972] |
| placo | bimanual/fr3-carry-v1 | 10/10 | [0.722, 1.000] |
| placo | bimanual/rizon-carry-v1 | 9/10 | [0.596, 0.982] |
| placo | reach/fr3-duo-cold-v1 | 18/20 | [0.699, 0.972] |
| placo | reach/fr3-duo-warm-v1 | 18/20 | [0.699, 0.972] |
| placo | reach/rizon-bimanual-cold-v1 | 14/20 | [0.481, 0.855] |
| placo | reach/rizon-bimanual-warm-v1 | 17/20 | [0.640, 0.948] |
| placo | reach/yam-cold-v1 | 16/20 | [0.584, 0.919] |
| placo | reach/yam-warm-v1 | 18/20 | [0.699, 0.972] |
| placo | wholebody/rby1a-cold-v1 | 20/20 | [0.839, 1.000] |
| placo | wholebody/rby1a-warm-v1 | 18/20 | [0.699, 0.972] |
| placo | wholebody/rby1m-cold-v1 | 14/20 | [0.481, 0.855] |
| placo | wholebody/rby1m-warm-v1 | 17/20 | [0.640, 0.948] |

### Differential leaderboard: category totals

| solver | category | success | 95% Wilson |
|---|---|---|---|
| dls | morphology | 76/220 | [0.286, 0.410] |
| embodik | morphology | 102/220 | [0.399, 0.530] |
| mink | morphology | 47/220 | [0.165, 0.272] |
| pink | morphology | 191/220 | [0.817, 0.907] |
| placo | morphology | 189/220 | [0.807, 0.899] |

### Differential leaderboard: appendix mean rank

Appendix-only. Mean rank averages per-task success ranks and is not used for the headline.

| solver | mean rank |
|---|---|
| dls | 3.67 |
| embodik | 3.83 |
| mink | 4.50 |
| pink | 1.00 |
| placo | 2.00 |

## Appendix problems

| solver | task | appendix success |
|---|---|---|
| dls | bimanual/fr3-carry-v1 | 0/3 |
| dls | bimanual/rizon-carry-v1 | 0/3 |
| embodik | bimanual/fr3-carry-v1 | 0/3 |
| embodik | bimanual/rizon-carry-v1 | 0/3 |
| mink | bimanual/fr3-carry-v1 | 0/3 |
| mink | bimanual/rizon-carry-v1 | 1/3 |
| pink | bimanual/fr3-carry-v1 | 1/3 |
| pink | bimanual/rizon-carry-v1 | 2/3 |
| placo | bimanual/fr3-carry-v1 | 1/3 |
| placo | bimanual/rizon-carry-v1 | 2/3 |
| pyroki | bimanual/fr3-carry-v1 | 0/3 |
| pyroki | bimanual/rizon-carry-v1 | 2/3 |

