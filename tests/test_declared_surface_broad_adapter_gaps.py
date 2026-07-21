from __future__ import annotations

import importlib.util
import json
import subprocess
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "scripts/run_declared_surface_gold_probe.py"
REPORTS = {
    "governance": ROOT / "registry/declared-surface-broad-governance-unbound-v1.json",
    "sns": ROOT / "registry/declared-surface-broad-fifth1-v1.json",
    "ccf": ROOT / "registry/declared-surface-broad-ccf-unbound-v1.json",
    "dijkstra": ROOT / "registry/declared-surface-broad-empty-constant-unbound-v1.json",
}
EXPECTED_TASKS = {
    "governance": "dfinity-governance-ledger",
    "sns": "dfinity-sns-governance-ledger",
    "ccf": "ccf-abstract-consensus",
    "dijkstra": "dijkstra-mutex-four-processors",
}
EXPECTED_GOVERNANCE_OVERRIDES = {
    "Account_Ids",
    "Change_Neuron_Fee_Process_Id_1",
    "Change_Neuron_Fee_Process_Id_2",
    "Change_Neuron_Fee_Process_Ids",
    "Claim_Neuron_Process_Id_1",
    "Claim_Neuron_Process_Id_2",
    "Claim_Neuron_Process_Id_3",
    "Claim_Neuron_Process_Ids",
    "Disburse_Neuron_Process_Id_1",
    "Disburse_Neuron_Process_Id_2",
    "Disburse_Neuron_Process_Id_3",
    "Disburse_Neuron_Process_Ids",
    "Disburse_To_Neuron_Process_Id_1",
    "Disburse_To_Neuron_Process_Id_2",
    "Disburse_To_Neuron_Process_Ids",
    "Governance_Account_Id_1",
    "Governance_Account_Id_2",
    "Governance_Account_Id_3",
    "Governance_Account_Ids",
    "INITIAL_MAX_BALANCE",
    "Increase_Neuron_Maturity_Process_Id_1",
    "Increase_Neuron_Maturity_Process_Id_2",
    "Increase_Neuron_Maturity_Process_Ids",
    "Ledger_Process_Id",
    "MAX_MATURITY",
    "MAX_NEURON_FEE",
    "MIN_STAKE",
    "Merge_Neurons_Process_Id_1",
    "Merge_Neurons_Process_Id_2",
    "Merge_Neurons_Process_Id_3",
    "Merge_Neurons_Process_Ids",
    "Minting_Account_Id",
    "NUMBER_OF_TRANSFERS_CAP",
    "OP_QUERY_BALANCE",
    "OP_TRANSFER",
    "Refresh_Neuron_Process_Id_1",
    "Refresh_Neuron_Process_Id_2",
    "Refresh_Neuron_Process_Id_3",
    "Refresh_Neuron_Process_Ids",
    "Spawn_Neuron_Process_Id_1",
    "Spawn_Neuron_Process_Id_2",
    "Spawn_Neuron_Process_Ids",
    "Split_Neuron_Process_Id_1",
    "Split_Neuron_Process_Id_2",
    "Split_Neuron_Process_Id_3",
    "Split_Neuron_Process_Ids",
    "TRANSACTION_FEE",
    "TRANSFER_FAIL",
    "TRANSFER_OK",
    "User_Account_Id_1",
    "User_Account_Id_2",
    "User_Account_Id_3",
    "User_Account_Ids",
    "account_f",
    "cached_stake_f",
    "fees_f",
    "maturity_f",
}


def probe_module():
    spec = importlib.util.spec_from_file_location("declared_surface_broad_adapter_gaps", SCRIPT)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def load_reports() -> dict[str, dict]:
    return {
        name: json.loads(path.read_text(encoding="utf-8"))
        for name, path in REPORTS.items()
    }


def test_reports_freeze_exact_broad_selection_and_failures() -> None:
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
        assert task["surface_audit_evidence"]["parser"] == {
            "issues": [],
            "supported": True,
        }
        assert task["surface_audit_evidence"]["semantic_contract_present"] is False
        assert task["init_next_operator_evidence"]["passed"] is True

    governance_error = json.loads(reports["governance"]["tasks"][0]["error"])["error"]
    prefix = "undeclared root-level finite operator override: "
    assert governance_error.startswith(prefix)
    assert set(governance_error.removeprefix(prefix).split(", ")) == EXPECTED_GOVERNANCE_OVERRIDES
    assert len(EXPECTED_GOVERNANCE_OVERRIDES) == 57

    sns = reports["sns"]["tasks"][0]
    assert set(sns["directions"]) == {
        "candidate_behavior_in_oracle",
        "oracle_behavior_in_candidate",
    }
    for direction in sns["directions"].values():
        assert direction["verdict"] is None
        tail = direction["diagnostic"]["sany_stdout_tail"]
        for symbol in (
            "Disburse_Neuron_Process_Ids",
            "OP_QUERY_BALANCE",
            "Minting_Account_Id",
        ):
            assert f"Substitution missing for symbol {symbol}" in tail

    ccf = reports["ccf"]["tasks"][0]
    assert "Seq <- MCSeq" in ccf["scope"]["constants_only"]
    for direction in ccf["directions"].values():
        assert direction["verdict"] is None
        tail = direction["diagnostic"]["sany_stdout_tail"]
        for symbol in ("Terms", "Servers", "StartTerm"):
            assert f"Substitution missing for symbol {symbol}" in tail

    dijkstra_error = json.loads(reports["dijkstra"]["tasks"][0]["error"])
    assert dijkstra_error == {
        "valid": False,
        "error": "undeclared root-level finite operator override: defaultInitValue",
    }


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
