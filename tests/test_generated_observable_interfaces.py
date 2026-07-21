from __future__ import annotations

import hashlib
import subprocess
from pathlib import Path

import yaml

from tla_agent_bench.breadth import BreadthFileRole, BreadthTask
from tla_agent_bench.breadth_eval import _required_api_diagnostic


ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "scripts/build_observable_interface_audit.py"
AUDIT = ROOT / "registry/observable-interface-generation-audit-v1.yaml"


def test_all_automatic_interfaces_match_the_frozen_audit() -> None:
    subprocess.run(
        [
            str(ROOT / ".venv/bin/python"),
            str(SCRIPT),
            "--check",
            "--check-interfaces",
        ],
        cwd=ROOT,
        check=True,
        capture_output=True,
        text=True,
    )
    audit = yaml.safe_load(AUDIT.read_text(encoding="utf-8"))
    exact = [
        item for item in audit["tasks"] if item["classification"] == "automatic_exact"
    ]
    assert len(exact) == audit["summary"]["automatic_exact"]
    for record in exact:
        path = ROOT / record["output_path"]
        assert hashlib.sha256(path.read_bytes()).hexdigest() == record["output_sha256"]
        interface = yaml.safe_load(path.read_text(encoding="utf-8"))
        contract = yaml.safe_load(
            (ROOT / record["contract_path"]).read_text(encoding="utf-8")
        )
        assert interface["schema_version"] == "0.2"
        assert interface["generation"] == "fail_closed_prompt_surface_v1"
        required_constants = list(
            dict.fromkeys(
                [
                    *contract["constants"],
                    *contract.get("exported_constant_substitutions", {}),
                ]
            )
        )
        assert interface["interface"]["constants"] == required_constants
        assert interface["interface"]["variables"] == contract["variables"]
        assert interface["interface"]["actions"] == record["actions"]
        assert interface["interface"]["operators"] == record["operators"]
        assert all(
            item["immutable_url"].startswith("https://github.com/")
            for item in interface["symbol_evidence"]
        )
        assert all(
            len(item["sha256"]) == 64 for item in interface["evidence_files"]
        )


def test_unresolved_tasks_have_no_generator_owned_output() -> None:
    audit = yaml.safe_load(AUDIT.read_text(encoding="utf-8"))
    unresolved = [
        item for item in audit["tasks"] if item["classification"] == "unresolved"
    ]
    assert len(unresolved) == audit["summary"]["unresolved"]
    assert all(not (ROOT / item["output_path"]).exists() for item in unresolved)


def test_all_automatic_interfaces_match_their_upstream_module_sets() -> None:
    audit = yaml.safe_load(AUDIT.read_text(encoding="utf-8"))
    exact = [
        item for item in audit["tasks"] if item["classification"] == "automatic_exact"
    ]
    for record in exact:
        package = (ROOT / record["contract_path"]).parent
        task = BreadthTask.model_validate(
            yaml.safe_load((package / "breadth-task.yaml").read_text(encoding="utf-8"))
        )
        modules = [
            (package / item.local_path, item.upstream_path)
            for item in task.local_files
            if item.role
            in {
                BreadthFileRole.ROOT,
                BreadthFileRole.DEPENDENCY,
                BreadthFileRole.EXTERNAL_DEPENDENCY,
            }
            and item.local_path.endswith(".tla")
        ]

        result = _required_api_diagnostic(task, package, modules)

        assert result["passed"] is True, (task.task_id, result)
