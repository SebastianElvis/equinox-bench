"""Dispatch tests for the `tlabench` command line.

The other CLI tests only build a parser and read the parsed namespace. These
tests call `main` so that a wrong argument name in the dispatch chain fails
here instead of at run time.
"""

from __future__ import annotations

from pathlib import Path
from typing import Any

import pytest

from tla_agent_bench import cli


def test_diagnose_task_candidate_forwards_the_candidate_path(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    seen: dict[str, Any] = {}

    def fake_diagnose(manifest: Path, candidate: Path, toolchain: Any, **kwargs: Any):
        seen["manifest"] = manifest
        seen["candidate"] = candidate
        return {"diagnostic_passed": True}

    monkeypatch.setattr(cli, "diagnose_task_candidate", fake_diagnose)
    monkeypatch.setattr(cli, "pinned_toolchain", lambda jar: object())

    assert cli.main(["diagnose-task-candidate", "hidden-eval-data/manifest.yaml", "cand"]) == 0
    assert seen["manifest"] == Path("hidden-eval-data/manifest.yaml")
    assert seen["candidate"] == Path("cand")


def test_evaluate_task_behavior_forwards_the_wrapper_path(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    seen: dict[str, Any] = {}

    def fake_evaluate(
        manifest: Path,
        wrapper: Path,
        contract: Path,
        config: Path,
        toolchain: Any,
        **kwargs: Any,
    ):
        seen["manifest"] = manifest
        seen["wrapper"] = wrapper
        seen["contract"] = contract
        seen["config"] = config
        return {"behavior_pass": True}

    monkeypatch.setattr(cli, "evaluate_task_behavior", fake_evaluate)
    monkeypatch.setattr(cli, "pinned_toolchain", lambda jar: object())

    exit_code = cli.main(
        ["evaluate-task-behavior", "hidden-eval-data/manifest.yaml", "wrap", "contract.yaml", "small.cfg"]
    )
    assert exit_code == 0
    assert seen["manifest"] == Path("hidden-eval-data/manifest.yaml")
    assert seen["wrapper"] == Path("wrap")
    assert seen["contract"] == Path("contract.yaml")
    assert seen["config"] == Path("small.cfg")
