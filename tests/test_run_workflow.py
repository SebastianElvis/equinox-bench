"""Run records must appear as complete files at the checkpoint boundary."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from tla_agent_bench.run.workflow import write_run_payload


def test_run_payload_replaces_the_record_and_removes_the_temporary_file(
    tmp_path: Path,
) -> None:
    run = tmp_path / "task-agent-seed1"
    run.mkdir()
    (run / "run.json").write_text('{"state": "old"}\n', encoding="utf-8")

    write_run_payload({"state": "new"}, run)

    assert json.loads((run / "run.json").read_text(encoding="utf-8")) == {
        "state": "new"
    }
    assert list(tmp_path.glob(".*.run-*.tmp")) == []


def test_failed_run_payload_write_keeps_the_old_record(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    run = tmp_path / "task-agent-seed1"
    run.mkdir()
    record = run / "run.json"
    old = '{"state": "old"}\n'
    record.write_text(old, encoding="utf-8")
    original = Path.write_text

    def fail_temporary_write(path: Path, text: str, **kwargs) -> int:
        if path.suffix == ".tmp":
            raise OSError("simulated interrupted write")
        return original(path, text, **kwargs)

    monkeypatch.setattr(Path, "write_text", fail_temporary_write)

    with pytest.raises(OSError, match="interrupted write"):
        write_run_payload({"state": "new"}, run)

    assert record.read_text(encoding="utf-8") == old
    assert list(tmp_path.glob(".*.run-*.tmp")) == []
