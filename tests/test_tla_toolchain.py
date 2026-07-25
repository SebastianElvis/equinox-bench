from pathlib import Path

import pytest

from tla_agent_bench.models import ProcessResult
from tla_agent_bench.tla.toolchain import (
    DISTINCT_RE,
    GENERATED_RE,
    TlaToolchain,
    _last_count,
)


def test_tlc_state_parser_uses_final_summary_not_progress_sample() -> None:
    output = """
Progress(17): 1000 states generated, 200 distinct states found
Progress(18): 2000 states generated, 300 distinct states found
7258576 states generated, 1358763 distinct states found, 0 states left on queue.
"""
    assert _last_count(GENERATED_RE, output) == 7_258_576
    assert _last_count(DISTINCT_RE, output) == 1_358_763


def test_tlc_state_parser_allows_missing_counts() -> None:
    assert _last_count(GENERATED_RE, "SANY output only") is None
    assert _last_count(DISTINCT_RE, "SANY output only") is None


def test_toolchain_adds_requested_java_heap(tmp_path: Path) -> None:
    jar = tmp_path / "tla2tools.jar"
    jar.write_bytes(b"test")
    toolchain = TlaToolchain(jar, max_heap_mb=16 * 1024)

    assert toolchain.max_heap_mb == 16 * 1024


def test_toolchain_rejects_tiny_java_heap(tmp_path: Path) -> None:
    jar = tmp_path / "tla2tools.jar"
    jar.write_bytes(b"test")

    with pytest.raises(ValueError, match="at least 256"):
        TlaToolchain(jar, max_heap_mb=128)


def test_tlc_adds_deadlock_flag_only_when_check_is_disabled(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    jar = tmp_path / "tla2tools.jar"
    jar.write_bytes(b"test")
    toolchain = TlaToolchain(jar)
    calls: list[list[str]] = []

    def fake_run(args: list[str], cwd: Path, timeout: int) -> ProcessResult:
        calls.append(args)
        return ProcessResult(command=args, exit_code=0, duration_seconds=0.0)

    monkeypatch.setattr(toolchain, "_run", fake_run)

    toolchain.tlc("Protocol.tla", tmp_path, "Protocol.cfg", 10)
    toolchain.tlc(
        "Protocol.tla",
        tmp_path,
        "Protocol.cfg",
        10,
        check_deadlocks=False,
    )

    assert "-deadlock" not in calls[0]
    assert "-deadlock" in calls[1]
