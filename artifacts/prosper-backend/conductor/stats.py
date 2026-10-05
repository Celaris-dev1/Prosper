"""Honest error bars for benchmark pass rates (ported from Genex report/stats.ts).

12 of 20 passing is 60%, but the true rate could be anywhere near 39-78%. A comparison between two
builders or two prompts is only a win when the intervals do not overlap.
"""
from __future__ import annotations

import math
from typing import Tuple

Z95 = 1.959963984540054


def wilson(passes: int, n: int, z: float = Z95) -> Tuple[float, float]:
    """Wilson score interval for `passes` of `n`, as fractions in [0, 1]."""
    if n <= 0 or not 0 <= passes <= n:
        raise ValueError(f"wilson: need 0 <= passes <= n and n > 0, got {passes}/{n}")
    p = passes / n
    z2 = z * z
    den = 1 + z2 / n
    centre = (p + z2 / (2 * n)) / den
    margin = (z / den) * math.sqrt(p * (1 - p) / n + z2 / (4 * n * n))
    return max(0.0, centre - margin), min(1.0, centre + margin)


def rule_of_three_upper(n: int) -> float:
    """Exact one-sided 95% upper bound on a failure rate after n clean runs."""
    if n <= 0:
        raise ValueError("n must be positive")
    return 1 - 0.05 ** (1 / n)


def rate(passes: int, n: int) -> str:
    """'60% (39-78%, n=20)'; 'no runs' for n == 0."""
    if n == 0:
        return "no runs"
    lo, hi = wilson(passes, n)
    return f"{100 * passes / n:.0f}% ({100 * lo:.0f}-{100 * hi:.0f}%, n={n})"


def clearly_better(a: Tuple[int, int], b: Tuple[int, int]) -> bool:
    """True when pass rate a=(passes, n) is above b with non-overlapping intervals."""
    if a[1] == 0 or b[1] == 0:
        return False
    return wilson(*a)[0] > wilson(*b)[1]
