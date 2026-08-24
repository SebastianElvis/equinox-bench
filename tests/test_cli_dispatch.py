"""The CLI must pass each declared positional to the function that runs it.

Both commands below took the wrong attribute and raised `AttributeError`
before the command could report a real result. `evaluate-task-behavior` runs
inside the evaluator container, where that traceback produced no stdout and
every batch run recorded an orchestration error instead.
"""

from __future__ import annotations

from pathlib import Path

import pytest

from tla_dataset_curator import build_probe
from tla_dataset_curator.cli import main


def _record(monkeypatch: pytest.MonkeyPatch, name: str) -> list[tuple[Path, ...]]:
    calls: list[tuple[Path, ...]] = []

    def capture(*args: object, **_: object) -> dict[str, object]:
        calls.append(tuple(item for item in args if isinstance(item, Path)))
        return {"diagnostic_passed": True, "behavior_pass": True}

    monkeypatch.setattr(build_probe, name, capture)
    monkeypatch.setattr(build_probe, "pinned_toolchain", lambda *_, **__: None)
    return calls


def test_diagnose_task_candidate_passes_the_candidate(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    calls = _record(monkeypatch, "diagnose_task_candidate")

    main(["diagnose-candidate", "hidden-eval-data/manifest.yaml", "candidate"])

    assert calls == [(Path("hidden-eval-data/manifest.yaml"), Path("candidate"))]


def test_evaluate_task_behavior_passes_the_wrapper(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    calls = _record(monkeypatch, "evaluate_task_behavior")

    main(
        [
            "check-behavior",
            "hidden-eval-data/manifest.yaml",
            "Wrapper.tla",
            "contract.yaml",
            "check.cfg",
        ]
    )

    assert calls == [
        (Path("hidden-eval-data/manifest.yaml"), Path("Wrapper.tla"), Path("contract.yaml"), Path("check.cfg"))
    ]
