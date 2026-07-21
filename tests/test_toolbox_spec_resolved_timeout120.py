from __future__ import annotations

import hashlib
import importlib.util
import json
import re
import subprocess
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "scripts/run_declared_surface_gold_probe.py"
REPORT_60 = ROOT / "registry/declared-surface-toolbox-spec-resolved-two-v1.json"
REPORT_120 = (
    ROOT / "registry/declared-surface-toolbox-spec-resolved-timeout120-v1.json"
)
EXPECTED_HASHES = {
    REPORT_60: "857fe1e13e79186aba272f7d9a08dd8e138ad68742932c31c7a246b7d1dbb52f",
    REPORT_120: "f1277ec801df60134e06d6ddd02cbbe8de89841235deeb1ef0c12299e6d37c2c",
}
EXPECTED_BINDINGS = {
    "pingcap-resolved-ts": {
        "source_sha256": (
            "dba4e20d92e6d6d50de2d5cf8a85bb2d08770cd3b0119a06c271b9629360547c"
        ),
        "config_sha256": (
            "3ef88ab834321c4ba7bdce610b0e2a62f30229e3f83a792cb25f29b845afb700"
        ),
        "init": ["RTInit"],
        "next": ["RTNext"],
        "min_distinct_120": 6_100_000,
        "min_queued_120": 4_200_000,
    },
    "dijkstra-mutex-four-processors": {
        "source_sha256": (
            "ed5b3aaaf9ffacc4f2821d646472f35e73faf5fed2148a31c468787a558046c4"
        ),
        "config_sha256": (
            "79ddb5aa21a423288c73c129cbb8a4b74e6582f462e959a9a2927a0a43adb788"
        ),
        "init": ["Init"],
        "next": ["Next"],
        "min_distinct_120": 3_470_000,
        "min_queued_120": 760_000,
    },
}


def probe_module():
    spec = importlib.util.spec_from_file_location("toolbox_timeout120", SCRIPT)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_reports_freeze_exact_toolbox_bindings_and_timeout_chain() -> None:
    module = probe_module()
    report_60 = json.loads(REPORT_60.read_text(encoding="utf-8"))
    report_120 = json.loads(REPORT_120.read_text(encoding="utf-8"))
    module.validate_report(report_60)
    module.validate_report(report_120)

    for path, expected in EXPECTED_HASHES.items():
        assert hashlib.sha256(path.read_bytes()).hexdigest() == expected
    assert report_60["summary"] == {
        "tasks": 2,
        "by_classification": {"timeout": 2},
    }
    assert report_120["summary"] == report_60["summary"]
    assert report_60["execution"]["timeout_seconds_per_direction"] == 60
    assert report_60["execution"]["audited_timeout_retry"] is False
    assert report_120["execution"]["timeout_seconds_per_direction"] == 120
    assert report_120["execution"]["audited_timeout_retry"] is True
    assert report_120["execution"]["timeout_retry_policy"] == (
        "frozen_sany_clean_timeout_only_max_120_seconds_v1"
    )
    assert report_120["selection"]["frozen_input"] == (
        "registry/declared-surface-toolbox-spec-resolved-two-v1.json"
    )
    assert report_120["selection"]["frozen_input_sha256"] == (
        EXPECTED_HASHES[REPORT_60]
    )

    for report in (report_60, report_120):
        assert [task["task_id"] for task in report["tasks"]] == list(
            EXPECTED_BINDINGS
        )
        for task in report["tasks"]:
            expected = EXPECTED_BINDINGS[task["task_id"]]
            assert task["source_sha256"] == expected["source_sha256"]
            assert task["config_sha256"] == expected["config_sha256"]
            assert task["oracle_init_operator_path"] == expected["init"]
            assert task["oracle_next_operator_path"] == expected["next"]
            assert task["classification"] == "timeout"
            assert task["semantic_pass"] is None
            assert task["official_pass"] is None
            for direction in task["directions"].values():
                assert direction["verdict"] == "timeout"
                assert direction["diagnostic"]["sany_exit_code"] == 0

    for task in report_120["tasks"]:
        expected = EXPECTED_BINDINGS[task["task_id"]]
        for direction in task["directions"].values():
            assert 120 <= direction["duration_seconds"] < 121
            progress = re.findall(
                r"Progress\(\d+\).*?([\d,]+) states generated.*?"
                r"([\d,]+) distinct states found.*?([\d,]+) states left",
                direction["diagnostic"]["tlc_stdout_tail"],
            )
            assert progress
            _, distinct, queued = (
                int(value.replace(",", "")) for value in progress[-1]
            )
            assert distinct > expected["min_distinct_120"]
            assert queued > expected["min_queued_120"]


def test_reports_pass_frozen_check() -> None:
    for report in (REPORT_60, REPORT_120):
        subprocess.run(
            [
                str(ROOT / ".venv/bin/python"),
                str(SCRIPT),
                "--output",
                str(report),
                "--check",
            ],
            cwd=ROOT,
            check=True,
            capture_output=True,
            text=True,
        )

