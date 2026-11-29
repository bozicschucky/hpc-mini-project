"""Figures for the slides, generated from ``results/results.json``."""

from __future__ import annotations

import os

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

# Category counts from the MSR'23 HPC study (186 performance fixes).
STUDY_TAXONOMY = {
    "Algorithm / data structure": 73,
    "Micro-architecture / locality": 58,
    "Inefficient parallelization": 15,
    "Memory management": 13,
    "Missing parallelism": 12,
    "Concurrency control": 7,
    "Logical error": 3,
    "I/O": 2,
    "Process communication": 2,
    "Compiler regression": 1,
}

LABELS = {
    "rb_object": "RB tree, object nodes",
    "rb_array": "RB tree, array nodes",
    "sorted_array": "sorted array + bisect",
    "hash_set": "hash set",
    "naive": "naive recursion",
    "memo_dict": "memo (dict)",
    "tabulated": "tabulated",
    "rolling_rows": "rolling rows",
}

STYLE = {"figsize": (7.5, 4.4), "dpi": 200}


def _fig():
    plt.rcParams.update({"font.size": 11, "axes.grid": True, "grid.alpha": 0.3})
    fig, ax = plt.subplots(figsize=STYLE["figsize"], dpi=STYLE["dpi"])
    return fig, ax


def _save(fig, out_dir, name):
    os.makedirs(out_dir, exist_ok=True)
    path = os.path.join(out_dir, name)
    fig.tight_layout()
    fig.savefig(path)
    plt.close(fig)
    return path


def _rows(rows, experiment, **match):
    return [
        row
        for row in rows
        if row["experiment"] == experiment and all(row.get(k) == v for k, v in match.items())
    ]


def plot_ordered_map_time(rows, out_dir):
    fig, ax = _fig()
    for impl in ("rb_object", "rb_array", "sorted_array", "hash_set"):
        series = sorted(_rows(rows, "ordered_map", impl=impl), key=lambda row: row["n"])
        if series:
            ax.plot(
                [row["n"] for row in series],
                [1e3 * row["probe_median_s"] for row in series],
                "o-",
                label=LABELS[impl],
            )
    ax.set_xscale("log", base=2)
    ax.set_yscale("log")
    ax.set_xlabel("keys stored (n)")
    ax.set_ylabel("query batch time (ms)")
    ax.set_title("Point lookups: n hits + n misses, node layout vs container")
    ax.legend(fontsize=9)
    return _save(fig, out_dir, "fig1_ordered_map_lookup.png")


def plot_ordered_map_memory(rows, out_dir):
    n = max(row["n"] for row in _rows(rows, "ordered_map"))
    series = [row for row in _rows(rows, "ordered_map") if row["n"] == n]
    fig, ax = _fig()
    ax.bar(
        [LABELS[row["impl"]] for row in series],
        [row["retained_bytes"] / row["n"] for row in series],
        color=["#c44e52", "#4c72b0", "#55a868", "#8172b2"],
    )
    ax.set_ylabel("bytes per stored key")
    ax.set_title(f"Memory per key after inserting {n:,} keys")
    ax.tick_params(axis="x", labelsize=9)
    return _save(fig, out_dir, "fig2_ordered_map_memory.png")


def plot_rod_cutting(rows, out_dir):
    fig, ax = _fig()
    for impl in ("naive", "memo_dict", "tabulated"):
        series = sorted(_rows(rows, "dp_rod", impl=impl, regime="small"), key=lambda row: row["n"])
        ax.plot(
            [row["n"] for row in series],
            [1e3 * row["time_median_s"] for row in series],
            "o-",
            label=LABELS[impl],
        )
    ax.set_yscale("log")
    ax.set_xlabel("rod length n")
    ax.set_ylabel("time (ms)")
    ax.set_title("Rod cutting: exponential recurrence vs cached versions")
    ax.legend()
    return _save(fig, out_dir, "fig3_rod_cutting.png")


def plot_lcs_memory(rows, out_dir):
    fig, ax = _fig()
    for impl in ("tabulated", "rolling_rows"):
        series = sorted(_rows(rows, "lcs_memory", impl=impl), key=lambda row: row["n"])
        ax.plot(
            [row["n"] for row in series],
            [row["peak_bytes"] / 2**20 for row in series],
            "o-",
            label=LABELS[impl],
        )
    ax.set_xscale("log", base=2)
    ax.set_yscale("log")
    ax.set_xlabel("string length n")
    ax.set_ylabel("peak memory (MiB)")
    ax.set_title("LCS: full O(n^2) table vs two rolling rows")
    ax.legend()
    return _save(fig, out_dir, "fig4_lcs_memory.png")


def plot_study_taxonomy(out_dir):
    items = sorted(STUDY_TAXONOMY.items(), key=lambda item: item[1])
    fig, ax = _fig()
    ax.barh([item[0] for item in items], [item[1] for item in items], color="#4c72b0")
    for index, (_, count) in enumerate(items):
        ax.text(count + 0.6, index, f"{count} ({100 * count / 186:.0f}%)", va="center", fontsize=9)
    ax.set_xlabel("performance fixes (of 186)")
    ax.set_title("Root causes in the MSR'23 HPC study")
    ax.tick_params(axis="y", labelsize=9)
    ax.set_xlim(0, 92)
    return _save(fig, out_dir, "fig5_study_taxonomy.png")


def make_all(results, out_dir):
    rows = results["rows"]
    return [
        plot_ordered_map_time(rows, out_dir),
        plot_ordered_map_memory(rows, out_dir),
        plot_rod_cutting(rows, out_dir),
        plot_lcs_memory(rows, out_dir),
        plot_study_taxonomy(out_dir),
    ]
