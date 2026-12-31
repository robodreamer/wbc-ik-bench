"""Regenerate leaderboard tables from raw result logs."""

from __future__ import annotations

import json
from collections import defaultdict
from pathlib import Path

import numpy as np

from wbc_ik_bench.paths import REPORTS_DIR


def _percentile(values: list[float], q: float) -> float:
    if not values:
        return float("nan")
    return float(np.percentile(np.asarray(values, dtype=float), q))


def write_report(results_dir: str | Path, out_path: str | Path | None = None) -> Path:
    results_dir = Path(results_dir)
    manifest = json.loads((results_dir / "manifest.json").read_text())
    rows = []
    with (results_dir / "rows.jsonl").open() as handle:
        for line in handle:
            if line.strip():
                rows.append(json.loads(line))
    skips = []
    skips_path = results_dir / "skips.json"
    if skips_path.is_file():
        skips = json.loads(skips_path.read_text())

    # Final step of each problem/repeat is the scored outcome.
    finals: dict[tuple, dict] = {}
    times: dict[tuple, list[float]] = defaultdict(list)
    for row in rows:
        key = (row["library"], row["task"], row["problem_id"], row["repeat"], row["category"])
        times[key].append(float(row["solve_time_s"]))
        prev = finals.get(key)
        if prev is None or row["step"] >= prev["step"]:
            finals[key] = row

    grouped: dict[tuple, list[dict]] = defaultdict(list)
    grouped_times: dict[tuple, list[float]] = defaultdict(list)
    for key, row in finals.items():
        group = (row["category"], row["library"], row["task"])
        grouped[group].append(row)
        grouped_times[group].extend(times[key])

    lines = [
        f"# wbc-ik-bench report `{manifest['run_id']}`",
        "",
        "Manifest",
        "",
        "```json",
        json.dumps(
            {
                "hardware": manifest["hardware"],
                "libraries": manifest["libraries"],
                "tolerances": manifest["tolerances"],
                "settings_column": manifest["settings_column"],
                "suite": manifest.get("suite"),
                "timestamp_utc": manifest["timestamp_utc"],
                "bench_git_commit": manifest["bench_git_commit"],
            },
            indent=2,
        ),
        "```",
        "",
        "Headline metrics follow PROTOCOL.md. Appendix tables keep the rest.",
        "Unsupported solver/task pairs are N/A and are listed separately.",
        "",
        "## Headline",
        "",
        "| solver | task | headline | p50 time ms | violations |",
        "|---|---|---|---|---|",
    ]
    for (cat, library, task), items in sorted(grouped.items()):
        success = sum(1 for item in items if item["success"]) / max(len(items), 1)
        pos = [max(item["pos_err_m"].values()) * 1000.0 for item in items]
        t = grouped_times[(cat, library, task)]
        viol = sum(
            1
            for item in items
            if item["joint_limit_violation"] > 0 or item["velocity_limit_violation"] > 0
        )
        if task.startswith("tracking/"):
            path_err = [
                max(row["pos_err_m"].values()) * 1000.0
                for row in rows
                if row["library"] == library and row["task"] == task
            ]
            headline = (
                f"mean {float(np.mean(path_err)):.2f} mm; "
                f"p95 {_percentile(path_err, 95):.2f} mm; "
                f"max {max(path_err):.2f} mm"
            )
        elif success == 0:
            headline = f"error p95 {_percentile(pos, 95):.2f} mm"
        else:
            headline = f"success {success:.2f}"
        lines.append(
            f"| {library} | {task} | {headline} | {_percentile(t, 50) * 1000.0:.2f} | {viol} |"
        )
    lines.extend(
        [
            "",
            "## Appendix",
            "",
        ]
    )

    categories = sorted({key[0] for key in grouped})
    for category in categories:
        lines.append(f"## {category}")
        lines.append("")
        lines.append(
            "| solver | task | success | pos p95 mm | pos median mm | "
            "ori p95 rad | time p95 ms | time p50 ms | joint viol |"
        )
        lines.append("|---|---|---|---|---|---|---|---|---|")
        for (cat, library, task), items in sorted(grouped.items()):
            if cat != category:
                continue
            success = sum(1 for item in items if item["success"]) / max(len(items), 1)
            pos = [max(item["pos_err_m"].values()) * 1000.0 for item in items]
            ori = [max(item["ori_err_rad"].values()) for item in items]
            viol = max(item["joint_limit_violation"] for item in items)
            t = grouped_times[(cat, library, task)]
            lines.append(
                f"| {library} | {task} | {success:.2f} | {_percentile(pos, 95):.2f} | "
                f"{_percentile(pos, 50):.2f} | {_percentile(ori, 95):.4f} | "
                f"{_percentile(t, 95) * 1000.0:.2f} | {_percentile(t, 50) * 1000.0:.2f} | "
                f"{viol:.4f} |"
            )
        lines.append("")

    pareto = results_dir / "pareto" / "t2_pareto.json"
    if pareto.is_file():
        lines.append("## T2 Pareto")
        lines.append("")
        lines.append("Top-task error versus lower-task error. See `pareto/t2_pareto.json`.")
        lines.append("")

    if skips:
        lines.append("## N/A (unsupported, not failures)")
        lines.append("")
        for skip in skips:
            lines.append(f"- {skip['solver']} / {skip['task']}: {skip['reason']}")
        lines.append("")

    out = Path(out_path) if out_path else REPORTS_DIR / f"{manifest['run_id']}.md"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text("\n".join(lines) + "\n")
    return out
