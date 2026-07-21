from __future__ import annotations

import importlib.util
import json
import subprocess
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "scripts/run_declared_surface_gold_probe.py"
REPORTS = {
    "multipaxos": ROOT / "registry/declared-surface-broad-multipaxos-unbound-v1.json",
    "paxos": ROOT / "registry/declared-surface-broad-paxos-unbound-v1.json",
    "cache": ROOT / "registry/declared-surface-broad-cache-unbound-v1.json",
    "etcd": ROOT / "registry/declared-surface-broad-etcd-unbound-v1.json",
}
EXPECTED_TASKS = {
    "multipaxos": "practical-smr-multipaxos",
    "paxos": "paxos-model-checker",
    "cache": "write-through-cache-refinement",
    "etcd": "etcd-raft-model-checking",
}
EXPECTED_OVERRIDES = {
    "multipaxos": {"Reads", "Replicas", "Writes"},
    "paxos": {"None"},
    "cache": {"Adr", "NoVal", "Proc", "QLen", "Val"},
    "etcd": {
        "AppendEntriesRequest",
        "AppendEntriesResponse",
        "Candidate",
        "ConfigEntry",
        "Follower",
        "InitServer",
        "Leader",
        "Nil",
        "RequestVoteRequest",
        "RequestVoteResponse",
        "Server",
        "ValueEntry",
        "s1",
        "s2",
        "s3",
        "s4",
        "s5",
    },
}


def probe_module():
    spec = importlib.util.spec_from_file_location("declared_surface_broad_consensus_cache", SCRIPT)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def load_reports() -> dict[str, dict]:
    return {
        name: json.loads(path.read_text(encoding="utf-8"))
        for name, path in REPORTS.items()
    }


def test_reports_freeze_exact_broad_selection_and_adapter_gaps() -> None:
    module = probe_module()
    reports = load_reports()
    for name, report in reports.items():
        module.validate_report(report)
        assert report["diagnostic_only"] is True
        assert report["official_pass"] is None
        assert report["summary"] == {
            "tasks": 1,
            "by_classification": {"infrastructure_error": 1},
        }
        assert report["execution"]["all_parser_supported_surfaces"] is True
        assert (
            report["selection"]["surface_selection_policy"]
            == "explicit_all_parser_supported_no_contract_surfaces_v1"
        )
        task = report["tasks"][0]
        assert task["task_id"] == EXPECTED_TASKS[name]
        assert task["selection_rank"] == 1
        assert task["classification"] == "infrastructure_error"
        assert task["official_pass"] is None
        assert task["semantic_pass"] is None
        assert task["semantic_equivalence_assessed"] is None
        assert task["directions"] == {}
        assert task["surface_audit_evidence"]["parser"] == {
            "issues": [],
            "supported": True,
        }
        assert task["surface_audit_evidence"]["semantic_contract_present"] is False
        assert task["init_next_operator_evidence"]["passed"] is True

        error = json.loads(task["error"])
        prefix = "undeclared root-level finite operator override: "
        assert error["valid"] is False
        assert error["error"].startswith(prefix)
        assert set(error["error"].removeprefix(prefix).split(", ")) == EXPECTED_OVERRIDES[name]

    assert "MaxBallot <- ConstMaxBallot" in reports["multipaxos"]["tasks"][0]["scope"]["constants_only"]
    paxos_scope = reports["paxos"]["tasks"][0]["scope"]["constants_only"]
    assert "None     =  None" in paxos_scope
    assert "Ballot   <- MCBallot" in paxos_scope
    assert "Ballot <-[Voting] MCBallot" in paxos_scope
    cache_scope = reports["cache"]["tasks"][0]["scope"]["constants_only"]
    for substitution in ("Send  <- MCSend", "Reply <- MCReply", "InitMemInt <- MCInitMemInt"):
        assert substitution in cache_scope
    etcd_scope = reports["etcd"]["tasks"][0]["scope"]["constants_only"]
    for substitution in ("Timeout         <- MCTimeout", "InitServerVars  <- etcdInitServerVars"):
        assert substitution in etcd_scope


def test_reports_pass_frozen_check() -> None:
    for report in REPORTS.values():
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
