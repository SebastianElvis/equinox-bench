from __future__ import annotations

import threading
import time

import pytest

from tla_agent_bench.run.scheduler import map_ordered


class _PeakCounter:
    """Record the largest number of units running at the same time."""

    def __init__(self) -> None:
        self.lock = threading.Lock()
        self.held = 0
        self.peak = 0

    def enter(self, units: int) -> None:
        with self.lock:
            self.held += units
            self.peak = max(self.peak, self.held)

    def leave(self, units: int) -> None:
        with self.lock:
            self.held -= units



def test_ordered_map_returns_results_in_input_order() -> None:
    # Later items finish first, so arrival order is the reverse of input
    # order. A concurrent batch must still record the input order.
    delays = [0.05, 0.04, 0.03, 0.02, 0.01]

    def work(delay: float) -> float:
        time.sleep(delay)
        return delay

    assert map_ordered(delays, work, jobs=5) == delays


def test_ordered_map_matches_the_serial_result() -> None:
    items = list(range(20))

    def work(item: int) -> int:
        return item * 2

    assert map_ordered(items, work, jobs=1) == map_ordered(items, work, jobs=6)


def test_ordered_map_bounds_concurrent_work() -> None:
    counter = _PeakCounter()

    def work(_: int) -> None:
        counter.enter(1)
        time.sleep(0.02)
        counter.leave(1)

    map_ordered(list(range(12)), work, jobs=3)

    assert counter.peak <= 3


def test_ordered_map_rejects_a_job_count_below_one() -> None:
    with pytest.raises(ValueError):
        map_ordered([1], lambda item: item, jobs=0)







