# Optimization techniques for HPC data structures
https://foyzulhassan.github.io/files/MSR23_HPC.pdf

Everything here is reproducible from the commands below, and every number
in the report comes from `mini_project/results/results.json`.

```
mini_project/               the prototype and its benchmark harness
  hpcds/ordered_maps.py     CLRS ch.13 red-black tree in three memory layouts
  hpcds/dp.py               CLRS ch.14 rod cutting and LCS, four flavours
  hpcds/bench.py            timing, memory and metadata harness
  hpcds/hwcounters.py       Linux perf_event_open counters (ctypes)
  hpcds/experiments.py      the three experiments
  hpcds/plots.py            figures for the slides and the report
  tests/                    unit tests (differential + CLRS answers + RB invariants)
  results/                  results.json, results.csv, figures/, run_log.txt
```

## Run it

```bash
cd mini_project
../.venv/bin/python -m unittest discover -s tests -t .   # 8 tests
../.venv/bin/python run_benchmarks.py                    # ~90 s, writes results/
```

Both builders use only the Python standard library. The venv is used for
matplotlib (figures) and pypdfium2 (checking the printed PDFs).

## What the prototype shows

Three experiments on an Intel i7-10750H / CPython 3.12.14, median of 5 runs,
garbage collector disabled while timing, process pinned to CPU 0. The workload
at n = 32,000 is 32,000 lookups (half hits, half misses) and 16,000 deletions.

| Measurement (32,000 keys) | Object nodes | Array nodes | Sorted array | Hash set |
| --- | ---: | ---: | ---: | ---: |
| Lookup time (ms) | 22.18 | 49.47 | 10.06 | 2.35 |
| Build time (ms) | 42.19 | 101.14 | 70.53 | 3.82 |
| Delete time (ms) | 19.89 | 48.98 | 30.73 | 1.51 |
| Memory (bytes/key) | 72.0 | 21.2 | 8.7 | 65.5 |
| Instructions per lookup | 6,760 | 17,193 | 2,608 | 599 |
| Misses per thousand instructions | 0.42 | 0.31 | 2.39 | 0.63 |

| Dynamic programming | Result |
| --- | --- |
| Rod cutting, n = 18, naive vs memoized | 31.791 ms -> 0.023 ms (1,377x), 262,144 -> 172 visits |
| LCS, n = 2,048, full table vs two rows | 56.12 MiB -> 99.0 KiB (581x) peak memory |

Reading: the layout change predicted by the study (contiguous vs pointer nodes)
cuts memory 3.40x as expected and lowers the cache-miss rate, but in CPython it
costs 2.23x more time because each buffered integer read also costs instructions.
The contiguous *sorted* array wins lookups by 2.21x even though it has the
highest miss rate, because it executes 2.59x fewer instructions per lookup.
Removing redundant work wins by orders of magnitude.
