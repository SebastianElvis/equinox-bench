from __future__ import annotations

import hashlib
import importlib.util
import subprocess
from pathlib import Path

import yaml

from tla_agent_bench.breadth import BreadthFileRole, BreadthTask
from tla_agent_bench.breadth_eval import _required_api_diagnostic


ROOT = Path(__file__).resolve().parents[1]
TASK_ID = "armonik-task-processing-1"
PACKAGE = ROOT / "breadth-tasks" / TASK_ID
SCRIPT = ROOT / "scripts" / "build_observable_interface_audit.py"
INTERFACE = PACKAGE / "observable-interface.yaml"
COMMIT = "167ed97711558100a6ba23ef94a7d213f2c2ad14"


def load_generator():
    spec = importlib.util.spec_from_file_location("observable_interface", SCRIPT)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_armonik_interface_is_exact_deterministic_prompt_evidence() -> None:
    module = load_generator()
    path, content = module.build_task_local_interface(TASK_ID)

    assert path == f"breadth-tasks/{TASK_ID}/observable-interface.yaml"
    assert INTERFACE.read_bytes() == content
    subprocess.run(
        [
            str(ROOT / ".venv" / "bin" / "python"),
            str(SCRIPT),
            "--task-id",
            TASK_ID,
            "--check",
        ],
        cwd=ROOT,
        check=True,
    )

    interface = yaml.safe_load(content)
    assert interface["schema_version"] == "0.2"
    assert interface["generation"] == "fail_closed_prompt_surface_v1"
    assert interface["interface"]["constants"] == ["Task"]
    assert interface["interface"]["variables"] == ["taskState"]
    assert interface["interface"]["actions"] == []
    assert interface["interface"]["operators"] == [
        "AssignTasks(T)",
        "AssignedTask",
        "DiscardTasks(T)",
        "EventualDeallocation",
        "EventualFinalization",
        "EventualProcessing",
        "EventualQuiescence",
        "Fairness",
        "FinalizeTasks(T)",
        "FinalizedTask",
        "Init",
        "Next",
        "PermanentFinalization",
        "ProcessTasks(T)",
        "ProcessedTask",
        "RegisterTasks(T)",
        "RegisteredTask",
        "ReleaseTasks(T)",
        "Spec",
        "StageTasks(T)",
        "StagedTask",
        "TASK_ASSIGNED",
        "TASK_FINALIZED",
        "TASK_PROCESSED",
        "TASK_REGISTERED",
        "TASK_STAGED",
        "TASK_UNKNOWN",
        "TP1Assumptions",
        "Terminating",
        "TypeOk",
        "UnknownTask",
        "vars",
    ]


def test_armonik_interface_pins_every_symbol_to_immutable_source() -> None:
    interface = yaml.safe_load(INTERFACE.read_text(encoding="utf-8"))
    signatures = {
        item["signature"]: item for item in interface["symbol_evidence"]
    }
    assert set(signatures) == set(interface["interface"]["operators"])
    assert signatures["TP1Assumptions"]["line"] == 15
    assert signatures["RegisterTasks(T)"]["line"] == 57
    assert signatures["TASK_UNKNOWN"]["line"] == 21
    assert signatures["UnknownTask"]["line"] == 54
    for item in interface["symbol_evidence"]:
        path = ROOT / item["path"]
        assert hashlib.sha256(path.read_bytes()).hexdigest() == item["sha256"]
        assert item["immutable_url"] == (
            "https://github.com/aneoconsulting/ArmoniK.Spec/blob/"
            f"{COMMIT}/{item['upstream_path']}"
        )

    for item in interface["evidence_files"]:
        if item["role"] == "observable_interface_section":
            continue
        assert hashlib.sha256((ROOT / item["path"]).read_bytes()).hexdigest() == (
            item["sha256"]
        )


def test_armonik_required_api_diagnostic_passes() -> None:
    manifest = yaml.safe_load(
        (PACKAGE / "breadth-task.yaml").read_text(encoding="utf-8")
    )
    task = BreadthTask.model_validate(manifest)
    modules = [
        (PACKAGE / item.local_path, item.upstream_path)
        for item in task.local_files
        if item.role
        in {
            BreadthFileRole.ROOT,
            BreadthFileRole.DEPENDENCY,
            BreadthFileRole.EXTERNAL_DEPENDENCY,
        }
        and item.local_path.endswith(".tla")
    ]

    result = _required_api_diagnostic(task, PACKAGE, modules)

    assert result["passed"] is True
    assert result["missing"] == {
        "constants": [],
        "variables": [],
        "actions": [],
        "operators": [],
    }
    assert result["required_counts"] == {
        "constants": 1,
        "variables": 1,
        "actions": 0,
        "operators": 32,
    }
