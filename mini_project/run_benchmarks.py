#!/usr/bin/env python3
"""Run the mini-project benchmark and write results/ (JSON, CSV, figures).

    python3 run_benchmarks.py                 # full run (~2 min)
    python3 run_benchmarks.py --no-counters   # skip perf_event counters
    python3 run_benchmarks.py --skip-plots    # no matplotlib needed
"""

from __future__ import annotations

import argparse
import os

from hpcds import bench, experiments

HERE = os.path.dirname(os.path.abspath(__file__))


def printable(rows):
    lines = ["experiment   impl            n        median time"]
    for row in rows:
        time_key = next((key for key in row if key.endswith("_median_s")), None)
        if time_key:
            lines.append(
                f"{row['experiment']:<12} {row['impl']:<15} {row['n']:>6}   {row[time_key]*1e3:9.3f} ms"
            )
    return "\n".join(lines)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--repeat", type=int, default=5)
    parser.add_argument("--out", default=os.path.join(HERE, "results"))
    parser.add_argument("--no-counters", action="store_true")
    parser.add_argument("--skip-plots", action="store_true")
    args = parser.parse_args()

    meta = bench.metadata()
    rows = experiments.all_experiments(repeat=args.repeat, counters=not args.no_counters)
    results = {"metadata": meta, "rows": rows}

    bench.write_json(os.path.join(args.out, "results.json"), results)
    bench.write_csv(os.path.join(args.out, "results.csv"), rows)
    print(printable(rows))
    print(f"\nmachine: {meta['cpu']} ({meta['cpu_count']} CPUs), Python {meta['python']}")
    print(f"hardware counters: {'on' if meta['hardware_counters'] else 'off'}")

    if not args.skip_plots:
        try:
            from hpcds import plots
        except ImportError:
            print("matplotlib not installed; figures skipped")
            return
        for path in plots.make_all(results, os.path.join(args.out, "figures")):
            print(f"figure: {path}")


if __name__ == "__main__":
    main()
