"""Dispatch tests for the `tlacurator` build-probe commands.

The other CLI tests only build a parser and read the parsed namespace. These
tests call `main` so that a wrong argument name in the dispatch chain fails
here instead of at run time.
"""

from __future__ import annotations

from pathlib import Path
from typing import Any

import pytest

from tla_dataset_curator import build_probe
from tla_dataset_curator.cli import main


def test_diagnose_task_candidate_forwards_the_candidate_path(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    seen: dict[str, Any] = {}

    def fake_diagnose(manifest: Path, candidate: Path, toolchain: Any, **kwargs: Any):
        seen["manifest"] = manifest
        seen["candidate"] = candidate
        return {"diagnostic_passed": True}

    monkeypatch.setattr(build_probe, "diagnose_task_candidate", fake_diagnose)
    monkeypatch.setattr(build_probe, "pinned_toolchain", lambda jar: object())

    assert main(["diagnose-candidate", "hidden-eval-data/manifest.yaml", "cand"]) == 0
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

    monkeypatch.setattr(build_probe, "evaluate_task_behavior", fake_evaluate)
    monkeypatch.setattr(build_probe, "pinned_toolchain", lambda jar: object())

    exit_code = main(
        ["check-behavior", "hidden-eval-data/manifest.yaml", "wrap", "contract.yaml", "small.cfg"]
    )
    assert exit_code == 0
    assert seen["manifest"] == Path("hidden-eval-data/manifest.yaml")
    assert seen["wrapper"] == Path("wrap")
    assert seen["contract"] == Path("contract.yaml")
    assert seen["config"] == Path("small.cfg")
