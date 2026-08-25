from __future__ import annotations

from pathlib import Path
from typing import Any

import pytest

from tla_dataset_curator import build_probe
from tla_dataset_curator.cli import main


def test_diagnose_candidate_dispatches_each_path(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    seen: dict[str, Any] = {}

    def fake_diagnose(manifest: Path, candidate: Path, toolchain: Any, **_: Any):
        seen["manifest"] = manifest
        seen["candidate"] = candidate
        return {"diagnostic_passed": True}

    monkeypatch.setattr(build_probe, "diagnose_task_candidate", fake_diagnose)
    monkeypatch.setattr(build_probe, "pinned_toolchain", lambda jar: object())

    exit_code = main(
        ["diagnose-candidate", "hidden-eval-data/manifest.yaml", "candidate"]
    )

    assert exit_code == 0
    assert seen == {
        "manifest": Path("hidden-eval-data/manifest.yaml"),
        "candidate": Path("candidate"),
    }


def test_check_behavior_dispatches_each_path(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    seen: dict[str, Any] = {}

    def fake_evaluate(
        manifest: Path,
        wrapper: Path,
        contract: Path,
        config: Path,
        toolchain: Any,
        **_: Any,
    ):
        seen.update(
            manifest=manifest,
            wrapper=wrapper,
            contract=contract,
            config=config,
        )
        return {"behavior_pass": True}

    monkeypatch.setattr(build_probe, "evaluate_task_behavior", fake_evaluate)
    monkeypatch.setattr(build_probe, "pinned_toolchain", lambda jar: object())

    exit_code = main(
        [
            "check-behavior",
            "hidden-eval-data/manifest.yaml",
            "Wrapper.tla",
            "contract.yaml",
            "check.cfg",
        ]
    )

    assert exit_code == 0
    assert seen == {
        "manifest": Path("hidden-eval-data/manifest.yaml"),
        "wrapper": Path("Wrapper.tla"),
        "contract": Path("contract.yaml"),
        "config": Path("check.cfg"),
    }
