from __future__ import annotations

import importlib.util
import json
import subprocess
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "scripts/run_declared_surface_gold_probe.py"
REPORTS = [
    ROOT / "registry/declared-surface-gold-probe-smallest10.json",
    *[
        ROOT / f"registry/declared-surface-gold-probe-smallest10-v{i}.json"
        for i in range(2, 6)
    ],
]
V6 = ROOT / "registry/declared-surface-gold-probe-smallest7-v6.json"
EXPECTED = [
    "dfinity-ii-migration",
    "azure-bufferpool-singleflight-recovery",
    "pingcap-distributed-transaction",
    "dfinity-ledger-archive",
    "authenticated-byzantine-broadcast",
    "bookkeeper-ledger-recovery",
    "dfinity-ckbtc",
]


def probe_module():
    spec = importlib.util.spec_from_file_location("declared_surface_probe_v6", SCRIPT)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_v6_is_the_exact_final_eligible_partial_batch() -> None:
    module = probe_module()
    report = json.loads(V6.read_text(encoding="utf-8"))
    metadata, previous_ids = module._exclude_report_metadata(REPORTS)

    assert report["selection"]["count"] == 7
    assert [item["task_id"] for item in report["tasks"]] == EXPECTED
    assert [item["task_id"] for item in module.frozen_probe_inputs(V6)] == EXPECTED
    assert len(previous_ids) == 50
    assert report["selection"]["exclude_reports"] == metadata
    assert report["selection"]["excluded_task_ids"] == sorted(previous_ids)
    assert [(item["source_bytes"], item["task_id"]) for item in report["tasks"]] == (
        sorted((item["source_bytes"], item["task_id"]) for item in report["tasks"])
    )


def test_v6_classifications_and_evidence_are_frozen() -> None:
    report = json.loads(V6.read_text(encoding="utf-8"))
    tasks = {item["task_id"]: item for item in report["tasks"]}

    assert report["summary"] == {
        "tasks": 7,
        "by_classification": {
            "infrastructure_error": 5,
            "pass": 1,
            "timeout": 1,
        },
    }
    assert report["official_pass"] is None
    assert all(item["official_pass"] is None for item in tasks.values())
    assert tasks["azure-bufferpool-singleflight-recovery"]["classification"] == (
        "pass"
    )
    for direction in tasks["azure-bufferpool-singleflight-recovery"][
        "directions"
    ].values():
        assert direction["verdict"] == "pass"
        assert direction["states_generated"] == 41048
        assert direction["distinct_states"] == 11518
        assert direction["depth"] == 16

    timeout = tasks["dfinity-ii-migration"]
    assert timeout["classification"] == "timeout"
    assert all(
        direction["verdict"] == "timeout"
        and direction["duration_seconds"] >= 60
        for direction in timeout["directions"].values()
    )

    expected_override_text = {
        "pingcap-distributed-transaction": "c1, c2, c3, k1, k2",
        "bookkeeper-ledger-recovery": (
            "AddEntryRequestMessage, AddEntryResponseMessage, "
            "FenceRequestMessage, FenceResponseMessage, "
            "ReadRequestMessage, ReadResponseMessage"
        ),
        "dfinity-ckbtc": (
            "INGEST_BTC_STATE_PROCESS_ID, USER_CK_BTC_TRANSFER_PROCESS_ID"
        ),
    }
    for task_id, names in expected_override_text.items():
        assert tasks[task_id]["classification"] == "infrastructure_error"
        assert tasks[task_id]["directions"] == {}
        assert f"undeclared root-level finite operator override: {names}" in (
            tasks[task_id]["error"]
        )

    for task_id in [
        "dfinity-ledger-archive",
        "authenticated-byzantine-broadcast",
    ]:
        assert tasks[task_id]["classification"] == "infrastructure_error"
        assert "Functions.tla" in tasks[task_id]["directions"][
            "oracle_behavior_in_candidate"
        ]["diagnostic"]["sany_stderr_tail"]


def test_all_v1_through_v6_reports_validate() -> None:
    module = probe_module()
    for report_path in [*REPORTS, V6]:
        report = json.loads(report_path.read_text(encoding="utf-8"))
        module.validate_report(report)
        subprocess.run(
            [
                str(ROOT / ".venv/bin/python"),
                str(SCRIPT),
                "--output",
                str(report_path),
                "--check",
            ],
            cwd=ROOT,
            check=True,
            capture_output=True,
            text=True,
        )
