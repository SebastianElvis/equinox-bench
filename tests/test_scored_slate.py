from __future__ import annotations

import importlib.util
from collections import Counter
from pathlib import Path
from types import ModuleType

import yaml


ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "scripts/build_scored_slate.py"
SLATE = ROOT / "registry/scored-slate.yaml"


def _builder() -> ModuleType:
    spec = importlib.util.spec_from_file_location("build_scored_slate", SCRIPT)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_scored_slate_is_exact_deterministic_builder_output() -> None:
    builder = _builder()
    expected = builder.render_slate(builder.build_slate(ROOT))

    assert SLATE.read_text(encoding="utf-8") == expected
    assert builder.main(["--check"]) == 0


def test_scored_slate_freezes_exact_counts_and_reserves() -> None:
    builder = _builder()
    slate = yaml.safe_load(SLATE.read_text(encoding="utf-8"))
    records = slate["tasks"]
    task_ids = [record["task_id"] for record in records]

    assert len(records) == 150
    assert task_ids == sorted(task_ids)
    assert len(task_ids) == len(set(task_ids))
    assert slate["reserve_task_ids"] == list(builder.RESERVE_IDS)
    assert slate["retired_replaced_task_ids"] == list(
        builder.RETIRED_REPLACED_IDS
    )
    assert slate["replacements"] == builder.REPLACEMENTS
    excluded = set(builder.RESERVE_IDS) | set(builder.RETIRED_REPLACED_IDS)
    assert not set(task_ids).intersection(excluded)
    assert set(builder.REPLACEMENTS.values()).issubset(task_ids)
    assert slate["counts"]["committed_packages"] == 201
    assert slate["counts"]["reserve_tasks"] == 4
    assert slate["counts"]["retired_replaced_tasks"] == 47
    assert slate["counts"]["provisional_license_tasks"] == 0
    assert Counter(record["domain"] for record in records) == {
        "distributed": 86,
        "concurrent": 64,
    }
    assert Counter(record["category"] for record in records) == {
        category: count
        for category, count in slate["counts"]["by_category"].items()
        if count
    }
    assert slate["allocation_policy"]["domain_targets"] == (
        builder.TARGET_DOMAINS
    )
    assert slate["allocation_policy"]["domain_delta"] == {
        "distributed": -4,
        "concurrent": 4,
    }
    assert any(slate["allocation_policy"]["category_delta"].values())


def test_scored_slate_allows_a_recorded_allocation_deviation() -> None:
    builder = _builder()
    slate = yaml.safe_load(SLATE.read_text(encoding="utf-8"))
    distributed = next(
        record for record in slate["tasks"] if record["domain"] == "distributed"
    )
    distributed["domain"] = "concurrent"
    distributed["category"] = "concurrent_data_structures"

    builder.validate_slate(slate)


def test_hard_pilot_is_reproducible_but_not_labeled_semantically_ready() -> None:
    builder = _builder()
    slate = yaml.safe_load(SLATE.read_text(encoding="utf-8"))
    pilot = slate["hard_pilot"]
    pilot_ids = [record["task_id"] for record in pilot["tasks"]]

    assert len(pilot_ids) == builder.HARD_PILOT_SIZE
    assert set(builder.SOURCE_READY_ANCHORS).issubset(pilot_ids)
    assert "not a semantic readiness" in pilot["purpose"]
    assert "not a claim" in pilot["purpose"]
    assert all(record["source_tla_loc"] > 0 for record in pilot["tasks"])
    assert all(record["prompt_complexity_score"] > 0 for record in pilot["tasks"])
