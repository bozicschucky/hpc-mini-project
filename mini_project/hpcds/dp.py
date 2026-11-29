"""CLRS ch.14 kernels in three flavours: naive recursion, memo, tabulation.

``calls`` (an optional one-element list) counts subproblem visits, which is how
the benchmark quantifies the redundant work a cache removes.
"""

from __future__ import annotations

# CLRS 14.1 price table: index i holds the price of a length-(i+1) rod.
ROD_PRICES = [1, 5, 8, 9, 10, 17, 17, 20, 24, 30]


# -- rod cutting (CLRS 14.1) ------------------------------------------------
def rod_cut_naive(prices, n, calls=None):
    if calls is not None:
        calls[0] += 1
    if n == 0:
        return 0
    best = prices[0] + rod_cut_naive(prices, n - 1, calls)
    for i in range(2, n + 1):
        candidate = prices[i - 1] + rod_cut_naive(prices, n - i, calls)
        if candidate > best:
            best = candidate
    return best


def rod_cut_memo(prices, n, calls=None):
    stats = calls if calls is not None else [0]
    memo = {0: 0}

    def solve(k):
        stats[0] += 1
        if k in memo:
            return memo[k]
        best = prices[0] + solve(k - 1)
        for i in range(2, k + 1):
            candidate = prices[i - 1] + solve(k - i)
            if candidate > best:
                best = candidate
        memo[k] = best
        return best

    return solve(n)


def rod_cut_tabulated(prices, n, calls=None):
    revenue = [0] * (n + 1)
    for k in range(1, n + 1):
        best = prices[0] + revenue[k - 1]
        for i in range(2, k + 1):
            candidate = prices[i - 1] + revenue[k - i]
            if candidate > best:
                best = candidate
        revenue[k] = best
    if calls is not None:
        calls[0] += n
    return revenue[n]


# -- longest common subsequence (CLRS 14.4) ---------------------------------
def lcs_naive(a, b, calls=None):
    stats = calls if calls is not None else [0]

    def solve(i, j):
        stats[0] += 1
        if i == 0 or j == 0:
            return 0
        if a[i - 1] == b[j - 1]:
            return 1 + solve(i - 1, j - 1)
        return max(solve(i - 1, j), solve(i, j - 1))

    return solve(len(a), len(b))


def lcs_memo(a, b, calls=None):
    stats = calls if calls is not None else [0]
    memo = {}

    def solve(i, j):
        stats[0] += 1
        if i == 0 or j == 0:
            return 0
        cached = memo.get((i, j))
        if cached is None:
            if a[i - 1] == b[j - 1]:
                cached = 1 + solve(i - 1, j - 1)
            else:
                cached = max(solve(i - 1, j), solve(i, j - 1))
            memo[(i, j)] = cached
        return cached

    return solve(len(a), len(b))


def lcs_table(a, b):
    table = [[0] * (len(b) + 1) for _ in range(len(a) + 1)]
    for i in range(1, len(a) + 1):
        row, prev, ai = table[i], table[i - 1], a[i - 1]
        for j in range(1, len(b) + 1):
            if ai == b[j - 1]:
                row[j] = prev[j - 1] + 1
            else:
                row[j] = max(prev[j], row[j - 1])
    return table


def lcs_tabulated(a, b, calls=None):
    if calls is not None:
        calls[0] += len(a) * len(b)
    return lcs_table(a, b)[len(a)][len(b)]


def lcs_rolling(a, b, calls=None):
    """Two rows instead of the full table: O(min(m, n)) memory."""
    if len(b) > len(a):
        a, b = b, a
    if calls is not None:
        calls[0] += len(a) * len(b)
    prev, cur = [0] * (len(b) + 1), [0] * (len(b) + 1)
    for ai in a:
        for j in range(1, len(b) + 1):
            if ai == b[j - 1]:
                cur[j] = prev[j - 1] + 1
            else:
                cur[j] = max(prev[j], cur[j - 1])
        prev, cur = cur, prev
    return prev[len(b)]
