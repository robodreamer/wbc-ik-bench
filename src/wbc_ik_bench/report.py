"""Regenerate leaderboard tables from raw result logs."""

from __future__ import annotations

import gzip
import json
from collections import defaultdict
from pathlib import Path

import numpy as np

from wbc_ik_bench.paths import REPORTS_DIR
from wbc_ik_bench.registry import get_task


def _percentile(values: list[float], q: float) -> float:
    if not values:
        return float("nan")
    return float(np.percentile(np.asarray(values, dtype=float), q))


def _warm_panda_note() -> str:
    try:
        task = get_task("reach/panda-warm-v0")
    except KeyError:
        return ""
    for problem in task.problems:
        if str(problem.get("problem_id")) != "warm_panda_001":
            continue
        best = problem.get("best_achievable") or {}
        q = best.get("q")
        if not q:
            return (
                "`warm_panda_001` has no stored best-achievable configuration."
            )
        err_mm = float(best.get("pos_err_m", float("nan"))) * 1000.0
        q_txt = ", ".join(f"{float(v):.4f}" for v in q)
        return (
            "`warm_panda_001` is reachable. The stored best-achievable pose "
            f"error is {err_mm:.4f} mm at q = [{q_txt}]. Local solvers stop "
            "in a trap near a joint limit, so every solver fails this row "
            "under the 1 mm / 0.01 rad judge."
        )
    return ""


def write_report(results_dir: str | Path, out_path: str | Path | None = None) -> Path:
    results_dir = Path(results_dir)
    manifest = json.loads((results_dir / "manifest.json").read_text())
    rows = []
    plain = results_dir / "rows.jsonl"
    gz_path = results_dir / "rows.jsonl.gz"
    handle = plain.open() if plain.is_file() else gzip.open(gz_path, "rt")
    with handle:
        for line in handle:
            if line.strip():
                rows.append(json.loads(line))
    skips = []
    skips_path = results_dir / "skips.json"
    if skips_path.is_file():
        skips = json.loads(skips_path.read_text())

    # Final step of each problem/repeat is the scored pose.
    # Violations use every step. Joint and velocity success tolerance is 1e-6.
    # Raw maxima are reported even when they are inside that tolerance.
    finals: dict[tuple, dict] = {}
    times: dict[tuple, list[float]] = defaultdict(list)
    traj: dict[tuple, list[dict]] = defaultdict(list)
    for row in rows:
        key = (row["library"], row["task"], row["problem_id"], row["repeat"], row["category"])
        times[key].append(float(row["solve_time_s"]))
        traj[key].append(row)
        prev = finals.get(key)
        if prev is None or row["step"] >= prev["step"]:
            finals[key] = row

    best_cache: dict[str, dict[str, float]] = {}

    def _best_error(task_id: str, problem_id: str) -> float | None:
        if task_id not in best_cache:
            try:
                task = get_task(task_id)
            except KeyError:
                best_cache[task_id] = {}
            else:
                found = {}
                for problem in task.problems:
                    best = problem.get("best_achievable") or {}
                    if "pos_err_m" in best:
                        found[str(problem.get("problem_id"))] = float(best["pos_err_m"])
                best_cache[task_id] = found
        return best_cache[task_id].get(problem_id)

    def _violations(items: list[dict]) -> tuple[int, float, float, float]:
        violating = 0
        max_joint = 0.0
        max_vel = 0.0
        max_pen = 0.0
        for item in items:
            joint = float(item["joint_limit_violation"])
            vel = float(item["velocity_limit_violation"])
            coll = item.get("min_collision_distance")
            pen = 0.0 if coll is None else max(0.0, -float(coll))
            max_joint = max(max_joint, joint)
            max_vel = max(max_vel, vel)
            max_pen = max(max_pen, pen)
            if joint > 1e-6 or vel > 1e-6 or pen > 1e-9:
                violating += 1
        return violating, max_joint, max_vel, max_pen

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
        "Solver output is scored raw. Joint and velocity success use 1e-6.",
        "Raw max joint and velocity violations are listed even inside tolerance.",
        "",
        "Every solver fails `warm_panda_001` on `reach/panda-warm-v0`. The target",
        "is reachable, and the stored best-achievable configuration is a local",
        "trap near a joint limit. See the note under the headline table.",
        "",
        "## Headline",
        "",
        "| solver | task | headline | p50 time ms | violating steps | "
        "max joint viol | max vel viol |",
        "|---|---|---|---|---|---|---|",
    ]
    for (cat, library, task), items in sorted(grouped.items()):
        success = sum(1 for item in items if item["success"]) / max(len(items), 1)
        pos = [max(item["pos_err_m"].values()) * 1000.0 for item in items]
        t = grouped_times[(cat, library, task)]
        traj_rows = []
        for item in items:
            key = (
                item["library"],
                item["task"],
                item["problem_id"],
                item["repeat"],
                item["category"],
            )
            traj_rows.extend(traj[key])
        viol_steps, max_joint, max_vel, _max_pen = _violations(traj_rows)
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
        elif task == "reach/panda-cold-v0" or task.startswith("limits/"):
            gaps = []
            for item in items:
                final = max(item["pos_err_m"].values())
                best = _best_error(task, str(item["problem_id"]))
                if best is None:
                    gaps.append(final * 1000.0)
                else:
                    gaps.append(max(0.0, final - best) * 1000.0)
            if task == "reach/panda-cold-v0":
                failed = sum(1 for item in items if not item["success"])
                basin = f"basin {failed}/{len(items)}"
                headline = (
                    f"success {success:.2f}; {basin}; "
                    f"dist-to-best p95 {_percentile(gaps, 95):.2f} mm; "
                    f"final err p95 {_percentile(pos, 95):.2f} mm"
                )
            else:
                headline = (
                    f"limits; dist-to-best p95 {_percentile(gaps, 95):.2f} mm; "
                    f"final err p95 {_percentile(pos, 95):.2f} mm"
                )
        elif success == 0:
            headline = f"error p95 {_percentile(pos, 95):.2f} mm"
        else:
            headline = f"success {success:.2f}"
        if library == "placo" and task == "collision/g1-self-v0":
            headline = (
                f"{headline}; solver-native collision geometry, not comparable"
            )
        if library == "pyroki" and any(
            item.get("robot") == "g1" for item in items
        ):
            headline = f"{headline}; G1 floating base optimized from q0"
        lines.append(
            f"| {library} | {task} | {headline} | {_percentile(t, 50) * 1000.0:.2f} | "
            f"{viol_steps} | {max_joint:.4g} | {max_vel:.4g} |"
        )
    warm_note = _warm_panda_note()
    if warm_note:
        lines.extend(["", warm_note, ""])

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
