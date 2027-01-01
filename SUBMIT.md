# Submit results

The MVP leaderboard is a static report regenerated from raw logs.

To submit a run:

1. Run `wbc-ik-bench run --suite mvp` on a machine that matches the protocol thread pins.
2. Keep `results/<run_id>/manifest.json`, `summary.json`, `rows.jsonl.gz`, and `skips.json`. Do not commit an uncompressed `rows.jsonl`.
3. Open a pull request that adds that results directory and the regenerated report.
4. The manifest must record library versions, hardware, thread settings, CPU governor, seeds, tolerances, and budgets.

Do not edit headline numbers by hand. `wbc-ik-bench report results/<run_id>` regenerates the tables.
