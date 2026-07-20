from __future__ import annotations

import hashlib
import re
from pathlib import Path

import yaml

from tla_agent_bench.breadth_semantic import (
    ObservableSemanticContract,
    extract_constant_config,
)
from tla_agent_bench.io import load_model


ROOT = Path(__file__).resolve().parents[1]
AUDIT = ROOT / "registry/contract-scaffolding-audit.yaml"
REPORT = ROOT / "registry/declared-surface-gold-probe-smallest10.json"
MODULE_HEADER = re.compile(
    rb"(?m)^[=-]+\s+MODULE\s+([A-Za-z][A-Za-z0-9_]*)\s+[=-]+\s*$"
)

CASES = {
    "ewd426-self-stabilizing-token-ring": {
        "module": "TokenRing",
        "source": "upstream/specifications/ewd426/TokenRing.tla",
        "constants": ["M", "N"],
        "variables": ["c"],
        "scope": "CONSTANTS\n    N = 6\n    M = 6",
        "source_sha256": (
            "e13841dfa43b3bd65a35d53c0c7c02bf8de42bb6864bd202ba30b724b33a056f"
        ),
        "candidate_sha256": (
            "b28cfabe8fc9d39f9dd933bce4901de584ffdcabd4b5cdcbbe46fc7eddfdd1cf"
        ),
        "counts": (295_488, 46_656, 1),
    },
    "synchronous-termination-abstraction": {
        "module": "SyncTerminationDetection",
        "source": "upstream/specifications/ewd840/SyncTerminationDetection.tla",
        "constants": ["N"],
        "variables": ["active", "terminationDetected"],
        "scope": "CONSTANTS\n    N = 7",
        "source_sha256": (
            "3626ab87e7431a7c07cf0f92b442fdf38363e6d7a9928f2391476c54a1e4fb2e"
        ),
        "candidate_sha256": (
            "1296e48918e536273bf098646b8d89a1f24d5759f43a8a0e1d234ce7cc00b07d"
        ),
        "counts": (3_851, 129, 1),
    },
    "spanning-tree-all-topologies": {
        "module": "SpanTreeTest",
        "source": "upstream/specifications/SpanningTree/SpanTreeTest.tla",
        "constants": ["MaxCardinality", "Nodes", "Root"],
        "variables": ["Edges", "dist", "mom"],
        "scope": (
            "CONSTANTS\n"
            "  Nodes = {n1, n2, n3, n4}\n"
            "  MaxCardinality = 5\n"
            "  Root = n1"
        ),
        "source_sha256": (
            "474ae020a81dc380a89b829366db79698eaaca6afb9cafb6579748d2838c6e5c"
        ),
        "candidate_sha256": (
            "f26fd64a9dc6d304814af9e5b89478482fb55d1f9e83463685ce024605e8895d"
        ),
        "counts": (25_768, 3_984, 4),
    },
}


def _records() -> tuple[dict[str, dict], dict[str, dict]]:
    audit = yaml.safe_load(AUDIT.read_text(encoding="utf-8"))
    report = yaml.safe_load(REPORT.read_text(encoding="utf-8"))
    return (
        {item["task_id"]: item for item in audit["tasks"]},
        {item["task_id"]: item for item in report["tasks"]},
    )


def test_promoted_contracts_cover_complete_audited_source_declarations() -> None:
    audit, report = _records()

    for task_id, expected in CASES.items():
        package = ROOT / "breadth-tasks" / task_id
        contract = load_model(
            package / "semantic-contract.yaml", ObservableSemanticContract
        )
        audited = audit[task_id]
        probed = report[task_id]

        assert contract.oracle_module == expected["module"]
        assert contract.candidate_module == "Solution"
        assert contract.constants == expected["constants"]
        assert contract.variables == expected["variables"]
        assert contract.init_operator == "Init"
        assert contract.next_operator == "Next"
        assert contract.allow_stuttering is True
        assert audited["declared_surface"]["constants"] == expected["constants"]
        assert audited["declared_surface"]["variables"] == expected["variables"]
        assert probed["constants"] == expected["constants"]
        assert probed["variables"] == expected["variables"]


def test_promoted_scopes_are_exact_imported_constant_extractions() -> None:
    _, report = _records()

    for task_id, expected in CASES.items():
        package = ROOT / "breadth-tasks" / task_id
        sidecar = (package / "semantic-small.cfg").read_text(encoding="utf-8")
        extracted = extract_constant_config(sidecar)
        probed = report[task_id]

        assert extracted == expected["scope"]
        assert extracted == probed["scope"]["constants_only"]
        assert hashlib.sha256(extracted.encode()).hexdigest() == (
            probed["scope"]["constants_only_sha256"]
        )


def test_promoted_gold_candidates_are_reversible_header_only_renames() -> None:
    _, report = _records()

    for task_id, expected in CASES.items():
        package = ROOT / "breadth-tasks" / task_id
        source = (package / expected["source"]).read_bytes()
        matches = list(MODULE_HEADER.finditer(source))

        assert len(matches) == 1
        match = matches[0]
        assert match.group(1).decode("ascii") == expected["module"]
        candidate = (
            source[: match.start(1)] + b"Solution" + source[match.end(1) :]
        )
        restored = (
            candidate[: match.start(1)]
            + expected["module"].encode("ascii")
            + candidate[match.start(1) + len(b"Solution") :]
        )

        assert restored == source
        assert hashlib.sha256(source).hexdigest() == expected["source_sha256"]
        assert hashlib.sha256(candidate).hexdigest() == (
            expected["candidate_sha256"]
        )
        assert report[task_id]["header_rename"]["reversible_header_only"] is True


def test_promoted_probe_evidence_is_bidirectional_and_diagnostic_only() -> None:
    _, report = _records()

    for task_id, expected in CASES.items():
        probed = report[task_id]
        generated, distinct, depth = expected["counts"]

        assert probed["classification"] == "pass"
        assert probed["semantic_equivalence_assessed"] is True
        assert probed["semantic_pass"] is True
        assert probed["official_pass"] is None
        for direction in probed["directions"].values():
            assert direction["verdict"] == "pass"
            assert direction["states_generated"] == generated
            assert direction["distinct_states"] == distinct
            assert direction["depth"] == depth
