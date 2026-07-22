from __future__ import annotations

import hashlib
import json
from pathlib import Path

import yaml


ROOT = Path(__file__).resolve().parents[1]
EXPECTED = {
    "byzantine-paxos-consistency-proof": {
        "source": "upstream/specifications/byzpaxos/BPConProof.tla",
        "source_sha256": (
            "daa731dcadf12a892415131881d82d5b23e56c53097e90b986a24b1408a2e3c6"
        ),
        "config_sha256": (
            "8a3af0fba0f0ed0d96827717e0edacf7ad9bedc23b9f7aebf82f3c2bb5434e9a"
        ),
    },
    "disk-paxos-hdisk-synod": {
        "source": "upstream/specifications/diskpaxos/MC_HDiskSynod.tla",
        "source_sha256": (
            "f70a04902aaa20b175daddeead891e2f687128b8fe43b30cee3049bbb46af041"
        ),
        "config_sha256": (
            "76994aae4c323b971b05cc6604f92213f7bf6f147cf40074c1b03fecf5d1005c"
        ),
    },
}


def _sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def test_exact_paxos_probes_timeout_and_fail_closed() -> None:
    for task_id, expected in EXPECTED.items():
        task = ROOT / "breadth-tasks" / task_id
        report = json.loads(
            (task / "exact-source-probe.json").read_text(encoding="utf-8")
        )
        result = report["tasks"][0]
        status = yaml.safe_load(
            (task / "semantic-binding-status.yaml").read_text(encoding="utf-8")
        )

        assert report["execution"]["audited_exact_config_semantics"] is True
        assert report["execution"]["timeout_seconds_per_direction"] == 120
        assert result["task_id"] == task_id
        assert result["classification"] == "timeout"
        assert result["semantic_equivalence_assessed"] is False
        assert result["semantic_pass"] is None
        assert result["config_sha256"] == expected["config_sha256"]
        assert _sha256(task / expected["source"]) == expected["source_sha256"]
        assert {
            direction["verdict"] for direction in result["directions"].values()
        } == {"timeout"}
        assert all(
            direction["duration_seconds"] >= 120
            and direction["diagnostic"]["sany_exit_code"] == 0
            for direction in result["directions"].values()
        )
        assert status["status"] == "exact_config_timeout"
        assert status["promoted"] is False
        assert status["semantic_contract_present"] is False
        assert not (task / "semantic-contract.yaml").exists()
        assert not (task / "semantic-small.cfg").exists()
        frozen_input = ROOT / report["selection"]["frozen_input"]
        assert frozen_input.is_file()
        assert _sha256(frozen_input) == report["selection"]["frozen_input_sha256"]
