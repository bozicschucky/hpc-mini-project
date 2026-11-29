"""Timing, memory and metadata helpers.

Each measurement warms up once, takes ``repeat`` samples and reports the
median; the cyclic GC is disabled while timing so a collection cannot land
inside one sample and skew the comparison.
"""

from __future__ import annotations

import csv
import gc
import json
import os
import platform
import statistics
import sys
import time
import tracemalloc

from . import hwcounters


def _summary(samples):
    return {
        "median_s": statistics.median(samples),
        "min_s": min(samples),
        "stdev_s": statistics.stdev(samples) if len(samples) > 1 else 0.0,
        "samples": len(samples),
    }


def time_region(fn, *args, repeat=5, **kwargs):
    """Time ``fn(*args, **kwargs)`` and return median/min/stdev in seconds."""
    fn(*args, **kwargs)  # warm-up
    samples = []
    gc.collect()
    gc.disable()
    try:
        for _ in range(repeat):
            start = time.perf_counter_ns()
            fn(*args, **kwargs)
            samples.append((time.perf_counter_ns() - start) / 1e9)
    finally:
        gc.enable()
    return _summary(samples)


def time_with_setup(setup, op, repeat=5):
    """Time ``op(setup())`` with the subject rebuilt before every sample."""
    op(setup())  # warm-up
    samples = []
    gc.collect()
    gc.disable()
    try:
        for _ in range(repeat):
            subject = setup()
            start = time.perf_counter_ns()
            op(subject)
            samples.append((time.perf_counter_ns() - start) / 1e9)
    finally:
        gc.enable()
    return _summary(samples)


def memory_profile(build_fn):
    """Return ``(retained_bytes, peak_bytes)`` for one build under tracemalloc."""
    gc.collect()
    tracemalloc.start()
    try:
        result = build_fn()
        retained, peak = tracemalloc.get_traced_memory()
    finally:
        tracemalloc.stop()
    del result
    return retained, peak


def count_region(fn, *args, **kwargs):
    """Hardware counters for one run (``None`` when unavailable)."""
    return hwcounters.count(fn, *args, **kwargs)


def metadata():
    return {
        "timestamp": time.strftime("%Y-%m-%dT%H:%M:%S%z"),
        "python": sys.version.split()[0],
        "platform": platform.platform(),
        "cpu": _cpu_model(),
        "cpu_count": os.cpu_count(),
        "pinned_cpu": pin_to_one_cpu(),
        "hardware_counters": hwcounters.available(),
    }


def pin_to_one_cpu():
    """Keep the benchmark on one core so frequency changes hit every variant."""
    try:
        first = sorted(os.sched_getaffinity(0))[0]
        os.sched_setaffinity(0, {first})
        return first
    except (AttributeError, OSError):
        return None


def _cpu_model():
    try:
        with open("/proc/cpuinfo", encoding="utf-8") as handle:
            for line in handle:
                if line.startswith("model name"):
                    return line.split(":", 1)[1].strip()
    except OSError:
        pass
    return platform.processor() or "unknown"


def write_json(path, payload):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as handle:
        json.dump(payload, handle, indent=2)


def write_csv(path, rows):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    fields = list(dict.fromkeys(key for row in rows for key in row))
    with open(path, "w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=fields)
        writer.writeheader()
        writer.writerows(rows)


def read_json(path):
    with open(path, encoding="utf-8") as handle:
        return json.load(handle)
