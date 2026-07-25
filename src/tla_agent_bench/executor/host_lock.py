from __future__ import annotations

import fcntl
import os
from contextlib import contextmanager
from pathlib import Path
from typing import Iterator


HOST_PROBE_LOCK_ENV = "TLABENCH_GOLD_PROBE_LOCK"
DEFAULT_HOST_PROBE_LOCK = Path("/tmp/tla-agent-bench-gold-probe.lock")


@contextmanager
def exclusive_host_probe_lock(path: Path | None = None) -> Iterator[Path]:
    """Serialize resource-sensitive semantic evaluations on one host."""

    lock_path = path or Path(
        os.environ.get(HOST_PROBE_LOCK_ENV, str(DEFAULT_HOST_PROBE_LOCK))
    )
    lock_path.parent.mkdir(parents=True, exist_ok=True)
    with lock_path.open("a+", encoding="utf-8") as handle:
        fcntl.flock(handle.fileno(), fcntl.LOCK_EX)
        try:
            yield lock_path
        finally:
            fcntl.flock(handle.fileno(), fcntl.LOCK_UN)
