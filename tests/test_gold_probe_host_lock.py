from __future__ import annotations

import fcntl
import importlib.util
import multiprocessing
import time
from pathlib import Path
from types import ModuleType


ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "scripts" / "run_declared_surface_gold_probe.py"


def _module() -> ModuleType:
    spec = importlib.util.spec_from_file_location("gold_probe_host_lock", SCRIPT)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def _wait_for_lock(path: str, acquired: multiprocessing.synchronize.Event) -> None:
    module = _module()
    with module.exclusive_host_probe_lock(Path(path)):
        acquired.set()


def test_host_probe_lock_is_exclusive_and_kernel_released(tmp_path: Path) -> None:
    module = _module()
    lock_path = tmp_path / "semantic-probe.lock"
    context = multiprocessing.get_context("spawn")
    acquired = context.Event()

    with module.exclusive_host_probe_lock(lock_path):
        process = context.Process(
            target=_wait_for_lock,
            args=(str(lock_path), acquired),
        )
        process.start()
        time.sleep(0.25)
        assert not acquired.is_set()

    process.join(timeout=5)
    assert process.exitcode == 0
    assert acquired.is_set()

    # The lock file may remain as an inode, but no stale ownership survives.
    with lock_path.open("a+", encoding="utf-8") as handle:
        fcntl.flock(handle.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
        fcntl.flock(handle.fileno(), fcntl.LOCK_UN)


def test_host_probe_lock_path_can_be_overridden(
    tmp_path: Path, monkeypatch
) -> None:
    module = _module()
    lock_path = tmp_path / "custom.lock"
    monkeypatch.setenv(module.HOST_PROBE_LOCK_ENV, str(lock_path))
    with module.exclusive_host_probe_lock() as acquired_path:
        assert acquired_path == lock_path
        assert lock_path.is_file()
