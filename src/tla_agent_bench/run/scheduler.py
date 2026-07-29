"""Run one function over many items concurrently, in input order.

`concurrent.futures.ThreadPoolExecutor` does the scheduling. This module adds
only the two things the evaluation system needs on top of it: results in input order,
and a stop that does not drain the queue.
"""

from __future__ import annotations

from concurrent.futures import ThreadPoolExecutor
from typing import Callable, Sequence, TypeVar

ItemT = TypeVar("ItemT")
ResultT = TypeVar("ResultT")


def map_ordered(
    items: Sequence[ItemT],
    worker: Callable[[ItemT], ResultT],
    *,
    jobs: int | None = None,
) -> list[ResultT]:
    """Apply `worker` to every item and return results in input order.

    `ThreadPoolExecutor.map` already keeps input order, so a concurrent pass
    and a serial pass over the same items produce the same record and the
    aggregators downstream stay deterministic. `jobs=None` uses the pool's
    own default worker count.

    An exception that escapes `worker`, and an interrupt from the operator,
    cancel every item that has not started. One item here can be a paid agent
    run, so draining the queue after a stop would spend real budget on work
    that nobody will read.
    """

    if jobs is not None and jobs < 1:
        raise ValueError("jobs must be at least one")
    if jobs == 1 or len(items) <= 1:
        return [worker(item) for item in items]
    pool = ThreadPoolExecutor(max_workers=jobs)
    try:
        return list(pool.map(worker, items))
    except BaseException:
        pool.shutdown(wait=False, cancel_futures=True)
        raise
    finally:
        pool.shutdown(wait=True)
