#!/usr/bin/env python3
"""Extract exact labelled Kame orphan-chain traces from its unchanged scope."""

from __future__ import annotations

import argparse
import hashlib
import importlib.util
import json
import re
import sys
import tempfile
from collections import Counter
from pathlib import Path
from typing import Any

import yaml


ROOT = Path(__file__).resolve().parents[3]
TASK_ID = "kame-separate-counts-orphan-chain"
PACKAGE = ROOT / "dataset" / "tasks" / TASK_ID
SOURCE = PACKAGE / "upstream/kamepoolalloc/tests/tlaplus/OrphanChain_pathB.tla"
CONFIG = PACKAGE / "analysis/semantic-validation/config.cfg"
UPSTREAM_CONFIG = PACKAGE / "upstream/kamepoolalloc/tests/tlaplus/OrphanChain_pathB_mc.cfg"
CONTRACT = PACKAGE / "analysis/semantic-validation/contract.yaml"
DOSSIER = PACKAGE / "finite-evaluation-dossier.yaml"
IDENTITY = PACKAGE / "analysis/semantic-validation/identity.yaml"
POSITIVE = PACKAGE / "projected-trace-basis.json"
NEGATIVE = PACKAGE / "negative-trace-basis.json"
ACTION_AUDIT = PACKAGE / "action-reachability.json"
EXPECTED_ACTIONS = {
    "Adopt": 1,
    "Alloc": 1,
    "Free": 1,
    "HeadAdvance": 0,
    "OwnerExitEmpty": 1,
    "OwnerExitNonEmpty": 1,
    "Release": 1,
    "SweepRelink": 1,
}


def load_script(name: str):
    path = ROOT / "scripts" / name
    spec = importlib.util.spec_from_file_location(name.removesuffix(".py"), path)
    if spec is None or spec.loader is None:
        raise ValueError(f"cannot load generator: {name}")
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


def sha256(content: bytes) -> str:
    return hashlib.sha256(content).hexdigest()


def evidence(path: Path) -> dict[str, str]:
    return {"path": path.relative_to(ROOT).as_posix(), "sha256": sha256(path.read_bytes())}


def require(condition: bool, message: str) -> None:
    if not condition:
        raise ValueError(message)


def validate_inputs() -> dict[str, Any]:
    promoter = load_script("promote_kame_orphan_chain_exact_identity.py")
    require(IDENTITY.read_bytes() == promoter.frozen_bytes(), "task-local identity differs")
    require(DOSSIER.read_bytes() == promoter.dossier_bytes(), "finite dossier differs")
    report = json.loads(IDENTITY.read_text(encoding="utf-8"))
    task = report["tasks"][0]
    require(task["source_sha256"] == sha256(SOURCE.read_bytes()), "source hash differs")
    require(task["config_sha256"] == sha256(UPSTREAM_CONFIG.read_bytes()), "upstream config hash differs")
    dossier = yaml.safe_load(DOSSIER.read_text(encoding="utf-8"))
    require(
        dossier["finite_scope"]["config_text_sha256"] == sha256(CONFIG.read_bytes()),
        "finite constants config hash differs",
    )
    require(task["variables"] == [
        "bad_release", "filled", "gen", "head", "nxt", "owned", "pushes", "released"
    ], "identity variable surface differs")
    return task


def source_actions() -> list[dict[str, Any]]:
    text = SOURCE.read_text(encoding="utf-8")
    definitions = {
        name: len([part for part in args.split(",") if part.strip()])
        for name, args in re.findall(r"(?m)^([A-Za-z][A-Za-z0-9_]*)\(([^)]*)\)\s*==", text)
    }
    definitions.update({name: 0 for name in re.findall(r"(?m)^([A-Za-z][A-Za-z0-9_]*)\s*==", text)})
    match = re.search(r"(?ms)^Next\s*==(?P<body>.*?)^Spec\s*==", text)
    require(match is not None, "source Next body is absent")
    body = match.group("body")
    names = {
        name
        for name in EXPECTED_ACTIONS
        if re.search(rf"\b{re.escape(name)}(?:\s*\(|\b)", body)
    }
    require(names == set(EXPECTED_ACTIONS), "source Next disjunct inventory differs")
    require(
        {name: definitions.get(name) for name in names} == EXPECTED_ACTIONS,
        "source action signatures differ",
    )
    lines = text.splitlines()
    return [
        {
            "name": name,
            "arity": EXPECTED_ACTIONS[name],
            "line": next(
                index for index, line in enumerate(lines, start=1)
                if re.match(rf"^{re.escape(name)}(?:\(|\s*==)", line)
            ),
        }
        for name in sorted(names)
    ]


def build() -> tuple[bytes, bytes, bytes]:
    identity_task = validate_inputs()
    actions = source_actions()
    generic = load_script("extract_projected_trace_basis.py")
    selector = load_script("select_action_covering_projected_traces.py")
    negative_generator = load_script("derive_negative_projected_traces.py")
    generic.committed = lambda path: path.read_bytes()
    with tempfile.TemporaryDirectory(prefix=".kame-orphan-chain-traces-", dir=ROOT) as raw:
        temporary = Path(raw) / "positive.json"
        payload = generic.extract(
            TASK_ID,
            output=temporary,
            trace_count=20,
            max_depth=14,
            max_states=5000,
            timeout_seconds=120,
        )
        payload = selector.select(payload)
        payload["provenance"]["task_specific_generator"] = evidence(Path(__file__).resolve())
        payload["provenance"]["exact_source_identity"] = evidence(IDENTITY)
        graph = payload["projected_graph"]
        require(
            payload["exhaustion"] == {
                "states_generated": 7300,
                "distinct_raw_states": 1944,
                "search_depth": 14,
                "states_left_on_queue": 0,
            },
            "exact direct graph counts differ",
        )
        require(len(graph["states"]) == 1944, "exact graph state count differs")
        require(len(graph["edges"]) == 7299, "exact graph edge count differs")
        require(set(graph["actions"]) == set(EXPECTED_ACTIONS), "exact graph action labels differ")
        require(len(payload["positive_traces"]) == 20, "positive trace count differs")

        edge_counts = Counter(item["action"] for item in graph["edges"])
        action_records = []
        for item in actions:
            trace_ids = [
                trace["trace_id"]
                for trace in payload["positive_traces"]
                if any(step["action"] == item["name"] for step in trace["steps"])
            ]
            require(edge_counts[item["name"]] > 0, f"required action is unreachable: {item['name']}")
            require(trace_ids, f"required action lacks a positive witness: {item['name']}")
            action_records.append({
                **item,
                "projected_edge_count": edge_counts[item["name"]],
                "reachable_in_exact_graph": True,
                "positive_trace_ids": trace_ids,
            })

        positive_bytes = (json.dumps(payload, indent=2, sort_keys=True) + "\n").encode()
        temporary.write_bytes(positive_bytes)
        negative = negative_generator.derive(temporary)
        negative["provenance"]["positive_trace_basis"] = {
            "path": POSITIVE.relative_to(ROOT).as_posix(),
            "sha256": sha256(positive_bytes),
        }
        negative_bytes = (json.dumps(negative, indent=2, sort_keys=True) + "\n").encode()

    identity_direction = identity_task["directions"]["oracle_behavior_in_candidate"]
    action_audit = {
        "schema_version": "1.0",
        "artifact_kind": "exact_source_action_reachability",
        "task_id": TASK_ID,
        "diagnostic_only": True,
        "official_pass": None,
        "coverage": {
            "source_disjunct_count": len(actions),
            "reachable_disjunct_count": len(actions),
            "unreachable_disjunct_count": 0,
            "reachable_actions": sorted(edge_counts),
            "unreachable_actions": [],
            "every_required_action_reachable": True,
            "every_reachable_action_has_positive_trace": True,
        },
        "source_actions": action_records,
        "identity_reconciliation": {
            "direct_next_states_generated": payload["exhaustion"]["states_generated"],
            "identity_states_generated_per_direction": identity_direction["states_generated"],
            "generated_state_delta": identity_direction["states_generated"] - payload["exhaustion"]["states_generated"],
            "distinct_state_graph_identical": identity_direction["distinct_states"] == payload["exhaustion"]["distinct_raw_states"],
            "exact_scope_identical": True,
            "identity_distinct_states": identity_direction["distinct_states"],
            "identity_search_depth": identity_direction["depth"],
            "reason": "The identity wrapper adds one observable stuttering successor attempt per distinct state.",
        },
        "provenance": {
            "generator": evidence(Path(__file__).resolve()),
            "source": evidence(SOURCE),
            "exact_config": evidence(CONFIG),
            "semantic_contract": evidence(CONTRACT),
            "exact_source_identity": evidence(IDENTITY),
            "finite_evaluation_dossier": evidence(DOSSIER),
            "projected_trace_basis": {
                "path": POSITIVE.relative_to(ROOT).as_posix(),
                "sha256": sha256(positive_bytes),
            },
        },
    }
    require(action_audit["identity_reconciliation"]["generated_state_delta"] == 1944,
            "identity/direct generated-state reconciliation differs")
    action_bytes = (json.dumps(action_audit, indent=2, sort_keys=True) + "\n").encode()
    return positive_bytes, negative_bytes, action_bytes


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    positive, negative, actions = build()
    outputs = ((POSITIVE, positive), (NEGATIVE, negative), (ACTION_AUDIT, actions))
    if args.check:
        for path, content in outputs:
            if not path.is_file() or path.read_bytes() != content:
                raise SystemExit(f"stale Kame evidence: {path.relative_to(ROOT)}")
        return 0
    for path, content in outputs:
        path.write_bytes(content)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
