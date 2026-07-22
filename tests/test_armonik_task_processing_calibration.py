import importlib.util
import json
from pathlib import Path

import yaml

from tla_agent_bench.traces import TraceCorpus
from tla_agent_bench.breadth import BreadthFileRole, BreadthTask
from tla_agent_bench.breadth_eval import _required_api_diagnostic


ROOT = Path(__file__).resolve().parents[1]
PACKAGE = ROOT / "breadth-tasks/armonik-task-processing-1"


def load_script(path: str, name: str):
    location = ROOT / path
    spec = importlib.util.spec_from_file_location(name, location)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def load_json(name: str) -> dict:
    return json.loads((PACKAGE / name).read_text(encoding="utf-8"))


def test_armonik_trace_corpus_is_fresh_and_machine_validated() -> None:
    converter = load_script(
        "scripts/build_armonik_task_processing_trace_corpus.py", "armonik_converter_test"
    )
    assert (PACKAGE / "trace-corpus.yaml").read_bytes() == converter.rendered(include_audit=True)
    corpus = TraceCorpus.model_validate(
        yaml.safe_load((PACKAGE / "trace-corpus.yaml").read_text(encoding="utf-8"))
    )
    assert len(corpus.witnesses) == 40
    assert sum(item.kind == "positive" for item in corpus.witnesses) == 20
    assert sum(item.kind == "negative" for item in corpus.witnesses) == 20
    assert all(item.machine_validated and item.audit_result_digest for item in corpus.witnesses)
    assert {step.action for item in corpus.witnesses for step in item.steps} == {
        "AssignTasks", "DiscardTasks", "FinalizeTasks", "ProcessTasks", "RegisterTasks",
        "ReleaseTasks", "StageTasks", "Terminating",
    }


def test_armonik_observable_interface_matches_exact_prompt_and_source() -> None:
    generator = load_script(
        "scripts/build_observable_interface_audit.py", "armonik_interface_test"
    )
    path, content = generator.build_task_local_interface("armonik-task-processing-1")
    assert path == "breadth-tasks/armonik-task-processing-1/observable-interface.yaml"
    assert (ROOT / path).read_bytes() == content
    interface = yaml.safe_load(content)
    assert interface["generation"] == "fail_closed_prompt_surface_v1"
    assert interface["interface"]["constants"] == ["Task"]
    assert interface["interface"]["variables"] == ["taskState"]
    assert interface["interface"]["actions"] == []
    assert len(interface["interface"]["operators"]) == 32
    assert all(item["immutable_url"].startswith("https://github.com/")
               for item in interface["symbol_evidence"])

    task = BreadthTask.model_validate(
        yaml.safe_load((PACKAGE / "breadth-task.yaml").read_text(encoding="utf-8"))
    )
    modules = [
        (PACKAGE / item.local_path, item.upstream_path)
        for item in task.local_files
        if item.role in {BreadthFileRole.ROOT, BreadthFileRole.DEPENDENCY,
                         BreadthFileRole.EXTERNAL_DEPENDENCY}
        and item.local_path.endswith(".tla")
    ]
    assert _required_api_diagnostic(task, PACKAGE, modules)["passed"] is True


def test_armonik_replay_validates_all_expected_verdicts() -> None:
    audit = load_json("trace-replay-audit.json")
    assert audit["diagnostic_only"] is True
    assert audit["official_pass"] is None
    assert audit["summary"] == {
        "failed": [], "negative": 20, "positive": 20, "traces": 40, "validated": 40,
    }
    assert all(record["validated"] for record in audit["records"].values())
    assert all(record["trace_completed"] == (record["kind"] == "positive")
               for record in audit["records"].values())


def test_armonik_configured_property_audit_is_fresh() -> None:
    audit = load_script(
        "scripts/audit_armonik_task_processing_properties.py", "armonik_properties_test"
    )
    assert (PACKAGE / "candidate-property-robustness-audit.json").read_bytes() == audit.rendered()
    value = load_json("candidate-property-robustness-audit.json")
    configured = value["configured_candidate"]
    assert configured["source_candidate_result_match"] is True
    assert configured["source_candidate_projected_graph_match"] is True
    assert configured["safety_gate"] == "pass"
    assert configured["liveness_under_configured_fairness_gate"] == "pass"
    assert value["task_name_permutation_robustness"]["all_permutations_pass"] is True
    assert value["task_name_permutation_robustness"]["permutation_count"] == 6
    assert value["fairness_discrimination"]["gate"] == "pending"
    assert value["source_negative_controls"]["gate"] == "pending"


def test_armonik_calibration_dossier_is_fresh_and_not_accepted() -> None:
    builder = load_script(
        "scripts/build_armonik_task_processing_calibration_evidence.py", "armonik_dossier_test"
    )
    assert (PACKAGE / "calibration-evidence.yaml").read_bytes() == builder.rendered()
    dossier = yaml.safe_load((PACKAGE / "calibration-evidence.yaml").read_text(encoding="utf-8"))
    assert dossier["summary"]["required_check_count"] == 12
    assert dossier["summary"]["passed_check_count"] == 9
    assert dossier["summary"]["incomplete_checks"] == [
        "protocol_mutant_discrimination",
        "liveness_and_fairness_when_applicable",
        "constant_and_permutation_robustness",
    ]
    assert dossier["summary"]["calibration_accepted"] is False
    assert dossier["summary"]["eligible_for_accepted_calibration_decision"] is False
    assert dossier["summary"]["official_pass"] is None
    assert dossier["reviews"] == {"required": 2, "completed": 0, "state": "missing"}
