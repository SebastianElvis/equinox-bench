from __future__ import annotations

import hashlib
import json
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
AUDIT = ROOT / "dataset/tasks/cactus-double-buffer/liveness-fairness-audit.json"


def test_cactus_liveness_needs_both_source_fairness_assumptions() -> None:
    payload = json.loads(AUDIT.read_text(encoding="utf-8"))
    cases = {item["case_id"]: item for item in payload["cases"]}

    assert payload["task_id"] == "cactus-double-buffer"
    assert payload["diagnostic_only"] is True
    assert payload["official_pass"] is None
    assert payload["policy"] == {
        "candidate_identity": "reversible_header_only_exact_source",
        "fairness_variants_only": True,
        "finite_scope_changed": False,
        "source_defined_property_only": True,
        "transition_relation_changed": False,
    }
    assert payload["summary"] == {
        "all_expected_verdicts_observed": True,
        "case_count": 4,
        "passed_count": 4,
    }
    assert cases["fair"]["verdict"] == "pass"
    for case_id in ("no-fairness", "reader-only", "writer-only"):
        assert cases[case_id]["verdict"] == "temporal_counterexample"
        assert cases[case_id]["counterexample_kind"] == "lasso"
        assert cases[case_id]["passed"] is True


def test_cactus_liveness_provenance_is_current_and_pinned() -> None:
    payload = json.loads(AUDIT.read_text(encoding="utf-8"))
    provenance = payload["provenance"]
    for name, reference in provenance.items():
        if name == "toolchain":
            continue
        path = ROOT / reference["path"]
        assert hashlib.sha256(path.read_bytes()).hexdigest() == reference["sha256"]
    assert provenance["toolchain"]["tla_tools_sha256"] == (
        "936a262061c914694dfd669a543be24573c45d5aa0ff20a8b96b23d01e050e88"
    )
