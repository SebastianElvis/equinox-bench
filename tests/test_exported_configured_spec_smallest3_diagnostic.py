from __future__ import annotations

import hashlib
import json
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
REPORT = ROOT / "registry/exported-configured-spec-smallest3-v1.json"
ATTESTATION = REPORT.with_suffix(".attestation.json")
DOC = ROOT / "docs/calibration/exported-configured-spec-smallest3-v1.md"


def test_smallest_three_report_is_frozen_as_obsolete_infrastructure_evidence() -> None:
    report = json.loads(REPORT.read_text(encoding="utf-8"))
    attestation = json.loads(ATTESTATION.read_text(encoding="utf-8"))

    assert attestation["report_sha256"] == hashlib.sha256(REPORT.read_bytes()).hexdigest()
    assert attestation["authoritative"] is False
    assert attestation["classification_use"] == (
        "diagnostic_only_do_not_promote_or_classify"
    )
    assert attestation["reason"] == (
        "historical_empty_observable_variable_adapter_failure"
    )
    assert attestation["observation"]["frozen_input_sha256_at_execution"] == (
        report["selection"]["frozen_input_sha256"]
    )

    assert report["diagnostic_only"] is True
    assert report["official_pass"] is None
    assert report["summary"] == {
        "by_classification": {"infrastructure_error": 3},
        "tasks": 3,
    }
    assert [task["task_id"] for task in report["tasks"]] == attestation["task_ids"]
    for task in report["tasks"]:
        assert task["classification"] == "infrastructure_error"
        assert task["directions"] == {}
        assert task["variables"] == []
        assert "List should have at least 1 item" in task["error"]


def test_document_forbids_semantic_or_promotion_use() -> None:
    text = DOC.read_text(encoding="utf-8")
    assert "non-authoritative infrastructure diagnostic" in text
    assert "must not\nbe used for promotion, semantic classification" in text
    assert "empty observable-variable vector" in text
