from __future__ import annotations

import importlib.util
import json
from pathlib import Path

import pytest


ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "scripts/run_declared_surface_gold_probe.py"


def probe_module():
    spec = importlib.util.spec_from_file_location(
        "declared_surface_probe_multi_exclusions",
        SCRIPT,
    )
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def _report(path: Path, *task_ids: str) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        json.dumps(
            {"tasks": [{"task_id": task_id} for task_id in task_ids]},
            sort_keys=True,
        ),
        encoding="utf-8",
    )
    return path


def _stub_probe_result() -> dict:
    return {
        "task_id": "next-task",
        "source_bytes": 100,
        "classification": "pass",
        "official_pass": None,
    }


def _prepare_build(
    module,
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    audit = tmp_path / "registry/contract-scaffolding-audit.yaml"
    audit.parent.mkdir(parents=True, exist_ok=True)
    audit.write_text("tasks: []\n", encoding="utf-8")
    monkeypatch.setattr(module, "ROOT", tmp_path)
    monkeypatch.setattr(module, "AUDIT", audit)
    monkeypatch.setattr(
        module,
        "select_probes",
        lambda **_: ([{"task_id": "next-task", "source_bytes": 100}], []),
    )
    monkeypatch.setattr(module, "run_one", lambda *_, **__: _stub_probe_result())


def test_multi_report_metadata_preserves_order_and_unions_ids(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    module = probe_module()
    _prepare_build(module, monkeypatch, tmp_path)
    first = _report(tmp_path / "registry/v1.json", "b", "a")
    second = _report(tmp_path / "registry/v2.json", "c", "b")

    report = module.build_report(
        image="unused",
        timeout_seconds=1,
        exclude_reports=[first, second],
        probe_version="declared-surface-smallest10-v4",
        probe_count=1,
    )
    selection = report["selection"]

    assert selection["exclude_report"] is None
    assert selection["exclude_report_sha256"] is None
    assert selection["exclude_reports"] == [
        {
            "path": "registry/v1.json",
            "sha256": module.sha256(first.read_bytes()),
        },
        {
            "path": "registry/v2.json",
            "sha256": module.sha256(second.read_bytes()),
        },
    ]
    assert selection["excluded_task_ids"] == ["a", "b", "c"]


def test_legacy_single_report_build_shape_remains_unchanged(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    module = probe_module()
    _prepare_build(module, monkeypatch, tmp_path)
    first = _report(tmp_path / "registry/v1.json", "a", "b")

    report = module.build_report(
        image="unused",
        timeout_seconds=1,
        exclude_report=first,
        probe_version="legacy-compatible",
        probe_count=1,
    )
    selection = report["selection"]

    assert selection["exclude_report"] == "registry/v1.json"
    assert selection["exclude_report_sha256"] == module.sha256(
        first.read_bytes()
    )
    assert selection["excluded_task_ids"] == ["a", "b"]
    assert "exclude_reports" not in selection


def test_duplicate_reports_and_frozen_input_combination_fail_closed(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    module = probe_module()
    _prepare_build(module, monkeypatch, tmp_path)
    first = _report(tmp_path / "registry/v1.json", "a")
    frozen = _report(tmp_path / "registry/frozen.json", "next-task")

    with pytest.raises(ValueError, match="duplicate exclude report"):
        module.build_report(
            image="unused",
            timeout_seconds=1,
            exclude_reports=[first, first],
        )
    with pytest.raises(ValueError, match="mutually exclusive"):
        module.build_report(
            image="unused",
            timeout_seconds=1,
            exclude_reports=[first],
            frozen_input=frozen,
        )
    with pytest.raises(ValueError, match="cannot be used together"):
        module.build_report(
            image="unused",
            timeout_seconds=1,
            exclude_report=first,
            exclude_reports=[first],
        )
    with pytest.raises(ValueError, match="must not be empty"):
        module.build_report(
            image="unused",
            timeout_seconds=1,
            exclude_reports=[],
        )


def test_multi_report_validation_detects_hash_path_and_id_drift(
    tmp_path: Path,
) -> None:
    module = probe_module()
    first = _report(tmp_path / "registry/v1.json", "a")
    second = _report(tmp_path / "registry/v2.json", "b")
    metadata, excluded = module._exclude_report_metadata(
        [first, second],
        root=tmp_path,
    )
    selection = {
        "exclude_report": None,
        "exclude_report_sha256": None,
        "exclude_reports": metadata,
        "excluded_task_ids": sorted(excluded),
        "frozen_input": None,
    }

    module._validate_selection_exclusions(selection, root=tmp_path)
    first.write_text(json.dumps({"tasks": [{"task_id": "changed"}]}))
    with pytest.raises(ValueError, match="metadata drift"):
        module._validate_selection_exclusions(selection, root=tmp_path)

    first = _report(first, "a")
    metadata, excluded = module._exclude_report_metadata(
        [first, second],
        root=tmp_path,
    )
    duplicate_paths = {
        **selection,
        "exclude_reports": [metadata[0], metadata[0]],
        "excluded_task_ids": sorted(excluded),
    }
    with pytest.raises(ValueError, match="duplicate exclude report"):
        module._validate_selection_exclusions(
            duplicate_paths,
            root=tmp_path,
        )

    wrong_ids = {
        **selection,
        "exclude_reports": metadata,
        "excluded_task_ids": ["a"],
    }
    with pytest.raises(ValueError, match="excluded_task_ids"):
        module._validate_selection_exclusions(wrong_ids, root=tmp_path)


def test_legacy_v1_v2_v3_reports_still_validate() -> None:
    module = probe_module()
    reports = [
        ROOT / "registry/declared-surface-gold-probe-smallest10.json",
        ROOT / "registry/declared-surface-gold-probe-smallest10-v2.json",
        ROOT / "registry/declared-surface-gold-probe-smallest10-v3.json",
    ]

    for path in reports:
        module.validate_report(json.loads(path.read_text(encoding="utf-8")))
