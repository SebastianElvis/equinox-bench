from __future__ import annotations

import hashlib
import importlib.util
import json
from pathlib import Path

import pytest
import yaml


ROOT = Path(__file__).resolve().parents[1]
PACKAGE = ROOT / "breadth-tasks/kame-separate-counts-orphan-chain"
FROZEN = ROOT / "registry/declared-surface-kame-separate-counts-orphan-chain-exact-config-v1.json"


def load_script(name: str):
    path = ROOT / "scripts" / name
    spec = importlib.util.spec_from_file_location(name.removesuffix(".py"), path)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def load_json(name: str) -> dict:
    return json.loads((PACKAGE / name).read_text(encoding="utf-8"))


def test_exact_identity_is_frozen_and_dossier_is_task_local() -> None:
    promoter = load_script("promote_kame_orphan_chain_exact_identity.py")
    assert (PACKAGE / "exact-source-identity.json").read_bytes() == FROZEN.read_bytes()
    assert (PACKAGE / "exact-source-identity.json").read_bytes() == promoter.frozen_bytes()
    assert (PACKAGE / "finite-evaluation-dossier.yaml").read_bytes() == promoter.dossier_bytes()
    dossier = yaml.safe_load((PACKAGE / "finite-evaluation-dossier.yaml").read_text(encoding="utf-8"))
    assert dossier["evidence"]["gold_report"] == {
        "path": "breadth-tasks/kame-separate-counts-orphan-chain/exact-source-identity.json",
        "sha256": promoter.FROZEN_SHA256,
        "probe_version": "declared-surface-kame-separate-counts-orphan-chain-exact-config-v1",
    }
    assert dossier["claims"]["official_benchmark_pass"] is None


def test_exact_labelled_graph_is_exhausted_and_action_complete() -> None:
    basis = load_json("projected-trace-basis.json")
    graph = basis["projected_graph"]
    assert basis["exhaustion"] == {
        "distinct_raw_states": 1944,
        "search_depth": 14,
        "states_generated": 7300,
        "states_left_on_queue": 0,
    }
    assert len(graph["states"]) == 1944
    assert len(graph["edges"]) == 7299
    assert graph["actions"] == [
        "Adopt", "Alloc", "Free", "HeadAdvance", "OwnerExitEmpty",
        "OwnerExitNonEmpty", "Release", "SweepRelink",
    ]
    state_ids = {item["state_id"] for item in graph["states"]}
    assert len(state_ids) == 1944
    assert set(graph["initial_state_ids"]).issubset(state_ids)
    assert all(
        edge["from_state_id"] in state_ids
        and edge["to_state_id"] in state_ids
        and edge["action"] in graph["actions"]
        for edge in graph["edges"]
    )
    assert basis["claims"] == {
        "machine_extracted_from_exhausted_oracle_graph": True,
        "machine_selected_action_coverage": True,
        "official_benchmark_pass": None,
        "unbounded_completeness": False,
    }


def test_required_actions_are_reachable_and_have_positive_witnesses() -> None:
    audit = load_json("action-reachability.json")
    assert audit["coverage"] == {
        "every_reachable_action_has_positive_trace": True,
        "every_required_action_reachable": True,
        "reachable_actions": [
            "Adopt", "Alloc", "Free", "HeadAdvance", "OwnerExitEmpty",
            "OwnerExitNonEmpty", "Release", "SweepRelink",
        ],
        "reachable_disjunct_count": 8,
        "source_disjunct_count": 8,
        "unreachable_actions": [],
        "unreachable_disjunct_count": 0,
    }
    assert {item["name"]: item["projected_edge_count"] for item in audit["source_actions"]} == {
        "Adopt": 534,
        "Alloc": 765,
        "Free": 1695,
        "HeadAdvance": 666,
        "OwnerExitEmpty": 765,
        "OwnerExitNonEmpty": 480,
        "Release": 1368,
        "SweepRelink": 1026,
    }
    assert all(item["reachable_in_exact_graph"] and item["positive_trace_ids"]
               for item in audit["source_actions"])
    assert audit["identity_reconciliation"]["generated_state_delta"] == 1944
    assert audit["identity_reconciliation"]["distinct_state_graph_identical"] is True


def test_positive_and_negative_traces_match_exact_edges() -> None:
    positive = load_json("projected-trace-basis.json")
    negative = load_json("negative-trace-basis.json")
    graph = positive["projected_graph"]
    states = {item["state_id"]: item["values"] for item in graph["states"]}
    initials = set(graph["initial_state_ids"])
    edges = {(item["from_state_id"], item["action"], item["to_state_id"])
             for item in graph["edges"]}
    assert len(positive["positive_traces"]) == 20
    assert len(negative["negative_traces"]) == 20
    assert positive["positive_trace_coverage"]["actions"] == graph["actions"]
    assert negative["coverage"]["actions"] == graph["actions"]
    for trace in positive["positive_traces"]:
        previous = trace["initial_state_id"]
        assert previous in initials
        for step in trace["steps"]:
            assert step["from_state_id"] == previous
            assert (previous, step["action"], step["to_state_id"]) in edges
            assert step["post"] == states[step["to_state_id"]]
            previous = step["to_state_id"]
    for trace in negative["negative_traces"]:
        invalid = trace["expected_rejection"]["step_index"]
        previous = trace["initial_state_id"]
        for index, step in enumerate(trace["steps"]):
            edge = (previous, step["action"], step["to_state_id"])
            assert step["from_state_id"] == previous
            assert step["post"] == states[step["to_state_id"]]
            assert (edge in edges) == (index < invalid)
            previous = step["to_state_id"]


def test_all_file_hash_provenance_is_current() -> None:
    for name in ("projected-trace-basis.json", "negative-trace-basis.json", "action-reachability.json"):
        payload = load_json(name)
        values = []
        for value in payload["provenance"].values():
            values.extend(value if isinstance(value, list) else [value])
        for item in values:
            if not isinstance(item, dict) or "path" not in item:
                continue
            path = ROOT / item["path"]
            assert path.is_file()
            assert hashlib.sha256(path.read_bytes()).hexdigest() == item["sha256"]


def test_promoter_fails_closed_on_frozen_report_drift(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch,
) -> None:
    promoter = load_script("promote_kame_orphan_chain_exact_identity.py")
    corrupt = tmp_path / "identity.json"
    corrupt.write_bytes(FROZEN.read_bytes() + b"\n")
    monkeypatch.setattr(promoter, "FROZEN", corrupt)
    with pytest.raises(ValueError, match="frozen exact report hash differs"):
        promoter.frozen_bytes()


def test_extractor_fails_closed_on_source_action_drift(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch,
) -> None:
    extractor = load_script("extract_kame_orphan_chain_trace_evidence.py")
    corrupt = tmp_path / "OrphanChain_pathB.tla"
    corrupt.write_text(
        extractor.SOURCE.read_text(encoding="utf-8").replace(r"\/ HeadAdvance", r"\/ UnknownAdvance"),
        encoding="utf-8",
    )
    monkeypatch.setattr(extractor, "SOURCE", corrupt)
    with pytest.raises(ValueError, match="source Next disjunct inventory differs"):
        extractor.source_actions()
