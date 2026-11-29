"""Three experiments: ordered maps (ch.13), dynamic programming (ch.14), LCS memory."""

from __future__ import annotations

import random

from . import bench, dp
from .ordered_maps import CONTAINERS

ORDERS = (1_000, 4_000, 16_000, 32_000)
ROD_SMALL = (4, 6, 8, 10, 12, 14, 16, 18)
ROD_LARGE = (250, 500, 1_000, 2_000, 4_000)
LCS_NAIVE = (6, 8, 10, 12, 14)
LCS_SIZES = (128, 256, 512, 1024)
LCS_MEMORY = (128, 512, 1024, 2048)

# The recursive top-down versions need one Python frame per subproblem, so the
# interpreter's stack limit (default 1000) caps them well below the iterative
# versions.  That limit is itself part of the finding, not a benchmark detail.
TOP_DOWN_LIMIT = 400


def build(cls, keys):
    container = cls()
    insert = container.insert
    for key in keys:
        insert(key)
    return container


def probe(container, queries):
    contains = container.contains
    for key in queries:
        contains(key)


def remove(container, keys):
    delete = container.delete
    for key in keys:
        delete(key)


def workload(n):
    """Build keys, a 50/50 hit/miss query mix, and the keys to delete."""
    rng = random.Random(n)
    keys = rng.sample(range(8 * n), n)
    queries = keys[: n // 2] + rng.sample(range(8 * n, 16 * n), n // 2)
    rng.shuffle(queries)
    return keys, queries, keys[: n // 2]


def experiment_ordered_maps(orders=ORDERS, repeat=5, counters=True):
    rows = []
    for n in orders:
        keys, queries, deletes = workload(n)
        for name, cls in CONTAINERS.items():
            row = {"experiment": "ordered_map", "impl": name, "n": n}
            row.update(_tagged("build", bench.time_region(build, cls, keys, repeat=repeat)))

            subject = build(cls, keys)
            row.update(_tagged("probe", bench.time_region(probe, subject, queries, repeat=repeat)))
            counted = bench.count_region(probe, subject, queries) if counters else None
            if counted:
                row["cache_misses"] = counted["cache_misses"]
                row["instructions"] = counted["instructions"]
                row["mpki"] = 1000.0 * counted["cache_misses"] / counted["instructions"]

            row.update(
                _tagged(
                    "delete",
                    bench.time_with_setup(
                        lambda: build(cls, keys),
                        lambda container: remove(container, deletes),
                        repeat=repeat,
                    ),
                )
            )
            row["retained_bytes"], row["peak_bytes"] = bench.memory_profile(
                lambda: build(cls, keys)
            )
            rows.append(row)
    return rows


def rod_prices(n):
    return [int(round(2.0 * length**0.8 + length % 3)) for length in range(1, n + 1)]


ROD_IMPLS = {
    "naive": dp.rod_cut_naive,
    "memo_dict": dp.rod_cut_memo,
    "tabulated": dp.rod_cut_tabulated,
}


def experiment_rod_cutting(small=ROD_SMALL, large=ROD_LARGE, repeat=3):
    rows = []
    for n in small:
        rows.extend(_rod_rows(n, repeat, "small", all_impls=True))
    for n in large:
        rows.extend(_rod_rows(n, repeat, "large", all_impls=False))
    return rows


def _rod_rows(n, repeat, regime, all_impls):
    prices = rod_prices(n)
    reference = dp.rod_cut_tabulated(prices, n)
    rows = []
    for name, fn in ROD_IMPLS.items():
        if not all_impls and name == "naive":
            continue  # 2**n visits: only small n is measurable
        if name == "memo_dict" and n > TOP_DOWN_LIMIT:
            continue  # recursion depth: see TOP_DOWN_LIMIT
        row = {"experiment": "dp_rod", "impl": name, "n": n, "regime": regime}
        row.update(_tagged("time", bench.time_region(fn, prices, n, repeat=repeat)))
        visits = [0]
        fn(prices, n, visits)  # one untimed call: visits must not count repetitions
        row["visits"] = visits[0]
        row["matches_reference"] = fn(prices, n) == reference
        row["retained_bytes"], row["peak_bytes"] = bench.memory_profile(
            lambda: fn(prices, n)
        )
        rows.append(row)
    return rows


LCS_IMPLS = {
    "naive": dp.lcs_naive,
    "memo_dict": dp.lcs_memo,
    "tabulated": dp.lcs_tabulated,
    "rolling_rows": dp.lcs_rolling,
}


def experiment_lcs(naive_sizes=LCS_NAIVE, sizes=LCS_SIZES, repeat=3):
    rows = []
    for n in naive_sizes + sizes:
        rng = random.Random(n)
        a = "".join(rng.choice("ACGT") for _ in range(n))
        b = "".join(rng.choice("ACGT") for _ in range(n))
        reference = dp.lcs_tabulated(a, b)
        for name, fn in LCS_IMPLS.items():
            if name == "naive" and n not in naive_sizes:
                continue
            if name == "memo_dict" and n > TOP_DOWN_LIMIT:
                continue  # recursion depth: see TOP_DOWN_LIMIT
            row = {
                "experiment": "dp_lcs",
                "impl": name,
                "n": n,
                "regime": "small" if n in naive_sizes else "large",
            }
            row.update(_tagged("time", bench.time_region(fn, a, b, repeat=repeat)))
            visits = [0]
            fn(a, b, visits)  # one untimed call: visits must not count repetitions
            row["visits"] = visits[0]
            row["matches_reference"] = fn(a, b) == reference
            rows.append(row)
    return rows


def experiment_lcs_memory(sizes=LCS_MEMORY, repeat=3):
    rows = []
    for n in sizes:
        rng = random.Random(7 * n)
        a = "".join(rng.choice("ACGT") for _ in range(n))
        b = "".join(rng.choice("ACGT") for _ in range(n))
        for name, fn in (("tabulated", dp.lcs_tabulated), ("rolling_rows", dp.lcs_rolling)):
            row = {"experiment": "lcs_memory", "impl": name, "n": n}
            row.update(_tagged("time", bench.time_region(fn, a, b, repeat=repeat)))
            row["retained_bytes"], row["peak_bytes"] = bench.memory_profile(
                lambda: fn(a, b)
            )
            rows.append(row)
    return rows


def all_experiments(repeat=5, counters=True):
    return (
        experiment_ordered_maps(repeat=repeat, counters=counters)
        + experiment_rod_cutting()
        + experiment_lcs()
        + experiment_lcs_memory()
    )


def _tagged(prefix, stats):
    return {
        f"{prefix}_median_s": stats["median_s"],
        f"{prefix}_min_s": stats["min_s"],
        f"{prefix}_stdev_s": stats["stdev_s"],
        f"{prefix}_samples": stats["samples"],
    }
