"""A small, reproducible prototype of data-structure optimisation for HPC code.

Modules
-------
``ordered_maps``  CLRS chapter 13 red-black trees in three memory layouts plus
                  two baseline containers (sorted array, hash set).
``dp``            CLRS chapter 14 dynamic-programming kernels in five flavours
                  (naive, dict memo, ``lru_cache``, tabulated, rolling rows).
``bench``         timing/memory/metadata harness.
``hwcounters``    Linux ``perf_event_open`` wrapper (cycles, instructions,
                  cache references and misses).
``experiments``   the three experiments reported in the presentation.
``plots``         figures for the slides (needs matplotlib).
"""

__all__ = ["ordered_maps", "dp", "bench", "hwcounters", "experiments", "plots"]
__version__ = "1.0.0"
