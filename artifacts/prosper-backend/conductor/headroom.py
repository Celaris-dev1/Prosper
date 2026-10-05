"""Start a round only when what is left covers a whole round, with headroom.

One Genex night, five workers began rounds they could not finish; the build was cut mid-edit and the
half-written game was judged as a partial. The clock alone ("is any time left?") is not the gate.
"""
from __future__ import annotations

import os
import statistics
from typing import Optional, Sequence

HEADROOM = 1.25


def estimate(durations: Sequence[float]) -> Optional[float]:
    """Typical round cost in seconds: the median of the rounds seen so far, None before any."""
    d = [x for x in durations if x and x > 0]
    return statistics.median(d) if d else None


def too_late(left_s: float, durations: Sequence[float]) -> Optional[str]:
    """None when a round may start; otherwise the reason it should not."""
    est = estimate(durations)
    if os.getenv("PROSPER_HEADROOM", "1") == "0" or est is None or left_s >= est * HEADROOM:
        return None
    return (f"stopped early to finish cleanly: a round takes about {max(1, round(est / 60))} min "
            f"and {max(0, round(left_s / 60))} min are left")
