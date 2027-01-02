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


def _wilson(k: int, n: int, z: float = 1.96) -> tuple[float, float]:
    if n <= 0:
        return (float("nan"), float("nan"))
    phat = k / n
    denom = 1.0 + z * z / n
    center = (phat + z * z / (2.0 * n)) / denom
    margin = z * np.sqrt(phat * (1.0 - phat) / n + z * z / (4.0 * n * n)) / denom
    low = max(0.0, float(center - margin))
    high = min(1.0, float(center + margin))
    return (low, high)


def _problem_success(items: list[dict], field: str = "success") -> bool:
    if not items:
        return False
    if items[0].get("mode") == "tracking":
        values = [item.get(field, item.get("success")) for item in items]
        if any(value is None for value in values):
            return False
        return all(bool(value) for value in values)
    final = max(items, key=lambda item: int(item["step"]))
    value = final.get(field, final.get("success"))
    return bool(value)


def _step_errors_mm(items: list[dict]) -> list[float]:
    errors = []
    for item in items:
        pos = item.get("pos_err_m") or {}
        if pos:
            errors.append(max(float(v) for v in pos.values()) * 1000.0)
    return errors


def _priority_errors_mm(items: list[dict], top: list[str], lower: list[str]) -> tuple[float, float]:
    final = max(items, key=lambda item: int(item["step"]))
    pos = final.get("pos_err_m") or {}
    top_err = max((float(pos[key]) for key in top if key in pos), default=float("nan"))
    lower_err = max((float(pos[key]) for key in lower if key in pos), default=float("nan"))
    return top_err * 1000.0, lower_err * 1000.0


def _category_of(task_id: str) -> str:
    return task_id.split("/", 1)[0]


def write_v1_report(
    results_dir: Path, manifest: dict, rows: list[dict], skips: list[dict]
) -> list[str]:
    suite_name = str(manifest.get("suite") or "")
    """Success tables for a v1 suite. Appendix problems are reported, not ranked."""
    grouped: dict[tuple, list[dict]] = defaultdict(list)
    for row in rows:
        key = (
            row["library"],
            row["task"],
            row["problem_id"],
            row.get("problem_split", "scored"),
        )
        grouped[key].append(row)

    lines = [
        f"# wbc-ik-bench v1 report `{manifest['run_id']}`",
        "",
        "Success is k/n with a 95% Wilson interval. Appendix problems are excluded",
        "from k/n. One-shot PyRoki and the differential solvers are separate",
        "leaderboards because their budgets differ: PyRoki gets one solve and no",
        "per-step velocity check, and differential solvers get the step budget.",
        "Mean rank is appendix-only. It is not a headline metric.",
        "",
        "PyRoki rows in this report are machine-sensitive measurements from this",
        "VM. They are not the P16 reference rows.",
        "",
        "Whole-body pose success and balance success are separate columns.",
        "A solver that cannot express the CoM-in-support constraint is N/A for",
        "balance. Whole-body pose success uses the final step. Strict pass still",
        "requires 1 mm / 0.01 rad at every logged step. Per-step tracking error",
        "is the median and p95 of the worst scored-frame position error.",
        "",
        "Generator changes relative to r1 are listed in PROTOCOL.md. r2 narrowed",
        "Panda sampling to +/-0.35 rad around home and used 0.008 m to 0.030 m",
        "tracking paths. r3 restores full-range Panda sampling, puts limits",
        "witnesses within 0.25 rad of a joint limit, and seeds tracking sizes",
        "between 0.1 m and 0.3 m with duration set by the 0.5x velocity limit.",
        "Carry appendix rejects store their waypoints. Conflict headline metrics",
        "are continuous top-task and lower-task errors. Pass/fail is secondary.",
        "Solvers run recommended settings; weights are not tuned per task.",
        "",
    ]

    def emit_board(title: str, libraries: set[str]) -> None:
        lines.append(f"## {title}")
        lines.append("")
        lines.append(
            "| solver | task | pose | pose 95% Wilson | balance | "
            "strict pass | step err median mm | step err p95 mm |"
        )
        lines.append("|---|---|---|---|---|---|---|---|")
        per_cat: dict[tuple, list[int]] = defaultdict(lambda: [0, 0])
        per_cat_balance: dict[tuple, list[int]] = defaultdict(lambda: [0, 0])
        task_rates: dict[str, list[tuple[str, float]]] = defaultdict(list)
        stats: dict[tuple, list[int]] = defaultdict(lambda: [0, 0])
        balance_stats: dict[tuple, list[int]] = defaultdict(lambda: [0, 0])
        strict_stats: dict[tuple, list[int]] = defaultdict(lambda: [0, 0])
        step_stats: dict[tuple, list[float]] = defaultdict(list)
        conflict_stats: dict[tuple, list[tuple[float, float]]] = defaultdict(list)
        for (library, task, problem_id, split), items in grouped.items():
            if split != "scored" or library not in libraries:
                continue
            stats[(library, task)][1] += 1
            if task.startswith("wholebody/g1-"):
                # Static whole-body pose is scored on the final step. Strict
                # pass still requires every logged step.
                final = max(items, key=lambda item: int(item["step"]))
                pose_ok = bool(final.get("pose_success", final.get("success")))
            else:
                pose_ok = _problem_success(items, "pose_success")
            if pose_ok:
                stats[(library, task)][0] += 1
            strict_stats[(library, task)][1] += 1
            if _problem_success(items, "success"):
                strict_stats[(library, task)][0] += 1
            balances = [item.get("balance_success") for item in items]
            if balances and all(value is not None for value in balances):
                balance_stats[(library, task)][1] += 1
                if _problem_success(items, "balance_success"):
                    balance_stats[(library, task)][0] += 1
            step_stats[(library, task)].extend(_step_errors_mm(items))
            if "conflict" in task:
                try:
                    spec = get_task(task)
                    priority = spec.extra.get("priority") or {}
                    conflict_stats[(library, task)].append(
                        _priority_errors_mm(
                            items,
                            list(priority.get("top") or []),
                            list(priority.get("lower") or []),
                        )
                    )
                except KeyError:
                    pass
        for (library, task), (k, n) in sorted(stats.items()):
            lo, hi = _wilson(k, n)
            if (library, task) in balance_stats:
                bk, bn = balance_stats[(library, task)]
                balance_txt = f"{bk}/{bn}"
            else:
                balance_txt = "N/A"
            sk, sn = strict_stats[(library, task)]
            step_err = step_stats[(library, task)]
            lines.append(
                f"| {library} | {task} | {k}/{n} | [{lo:.3f}, {hi:.3f}] | "
                f"{balance_txt} | {sk}/{sn} | {_percentile(step_err, 50):.2f} | "
                f"{_percentile(step_err, 95):.2f} |"
            )
            task_rates[task].append((library, k / n if n else 0.0))
            cat = "morphology" if suite_name == "morphology-v1" else _category_of(task)
            per_cat[(library, cat)][0] += k
            per_cat[(library, cat)][1] += n
            if (library, task) in balance_stats:
                bk, bn = balance_stats[(library, task)]
                per_cat_balance[(library, cat)][0] += bk
                per_cat_balance[(library, cat)][1] += bn
        lines.append("")
        if conflict_stats:
            lines.append(f"### {title}: conflict priority fidelity")
            lines.append("")
            lines.append(
                "Top-task error versus lower-task error on the final step. "
                "Conflict pose success uses the top frames only."
            )
            lines.append("")
            lines.append(
                "| solver | task | top median mm | top p95 mm | "
                "lower median mm | lower p95 mm | pass/fail |"
            )
            lines.append("|---|---|---|---|---|---|---|")
            for (library, task), pairs in sorted(conflict_stats.items()):
                top_vals = [pair[0] for pair in pairs]
                lower_vals = [pair[1] for pair in pairs]
                k, n = stats.get((library, task), [0, 0])
                lines.append(
                    f"| {library} | {task} | {_percentile(top_vals, 50):.2f} | "
                    f"{_percentile(top_vals, 95):.2f} | {_percentile(lower_vals, 50):.2f} | "
                    f"{_percentile(lower_vals, 95):.2f} | {k}/{n} |"
                )
            lines.append("")
            lines.append(
                "Conflict headline metrics are the continuous top-task and "
                "lower-task errors. Pass/fail is secondary."
            )
            lines.append("")
        lines.append(f"### {title}: category totals")
        lines.append("")
        lines.append("| solver | category | pose | pose 95% Wilson | balance |")
        lines.append("|---|---|---|---|---|")
        for (library, cat), (k, n) in sorted(per_cat.items()):
            lo, hi = _wilson(k, n)
            if (library, cat) in per_cat_balance:
                bk, bn = per_cat_balance[(library, cat)]
                balance_txt = f"{bk}/{bn}"
            else:
                balance_txt = "N/A" if cat == "wholebody" and suite_name == "mvp-v1" else "—"
            lines.append(
                f"| {library} | {cat} | {k}/{n} | [{lo:.3f}, {hi:.3f}] | {balance_txt} |"
            )
        saturated: dict[str, int] = defaultdict(int)
        cells: dict[str, int] = defaultdict(int)
        for (library, task), (k, n) in stats.items():
            cat = "morphology" if suite_name == "morphology-v1" else _category_of(task)
            cells[cat] += 1
            if n > 0 and k == n:
                saturated[cat] += 1
        lines.append("")
        lines.append(f"### {title}: saturated cells")
        lines.append("")
        lines.append(
            "A saturated cell is a solver-task pair with pose success k = n. "
            "The count is the number of saturated solver-task cells in the category."
        )
        lines.append("")
        lines.append("| category | saturated cells | solver-task cells |")
        lines.append("|---|---|---|")
        for cat in sorted(cells):
            lines.append(f"| {cat} | {saturated[cat]} | {cells[cat]} |")
        lines.append("")
        lines.append(f"### {title}: appendix mean rank")
        lines.append("")
        lines.append(
            "Appendix-only. Mean rank averages per-task success ranks "
            "and is not used for the headline."
        )
        lines.append("")
        ranks: dict[str, list[float]] = defaultdict(list)
        for task, entries in task_rates.items():
            ordered = sorted(entries, key=lambda item: (-item[1], item[0]))
            for rank, (library, _rate) in enumerate(ordered, start=1):
                ranks[library].append(float(rank))
        lines.append("| solver | mean rank |")
        lines.append("|---|---|")
        for library, values in sorted(ranks.items()):
            lines.append(f"| {library} | {float(np.mean(values)):.2f} |")
        lines.append("")

    emit_board("One-shot leaderboard", {"pyroki"})
    emit_board(
        "Differential leaderboard",
        {"dls", "embodik", "mink", "pink", "placo"},
    )

    lines.append("## Appendix problems")
    lines.append("")
    appendix_stats: dict[tuple, list[int]] = defaultdict(lambda: [0, 0])
    for (library, task, problem_id, split), items in grouped.items():
        if split != "appendix":
            continue
        appendix_stats[(library, task)][1] += 1
        if _problem_success(items):
            appendix_stats[(library, task)][0] += 1
    if not appendix_stats:
        lines.append("No appendix problems were run.")
    else:
        lines.append("| solver | task | appendix success |")
        lines.append("|---|---|---|")
        for (library, task), (k, n) in sorted(appendix_stats.items()):
            lines.append(f"| {library} | {task} | {k}/{n} |")
    lines.append("")
    if skips:
        lines.append("## N/A")
        lines.append("")
        for skip in skips:
            lines.append(f"- {skip['solver']} / {skip['task']}: {skip['reason']}")
        lines.append("")
    return lines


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

    suite_name = str(manifest.get("suite") or "")
    if suite_name.endswith("-v1"):
        lines = write_v1_report(results_dir, manifest, rows, skips)
        out = Path(out_path) if out_path else REPORTS_DIR / f"{manifest['run_id']}.md"
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text("\n".join(lines) + "\n")
        return out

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
